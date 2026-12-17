from __future__ import annotations

from datetime import timedelta
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.core.security import utc_now
from app.models.assessment import (
    AttemptStatus,
    Question,
    QuizAttempt,
    StudentAnswer,
)
from app.models.gamification import (
    Flashcard,
    FlashcardDeck,
    FlashcardMasteryStatus,
    FlashcardRating,
    RecommendationPriority,
    RecommendationStatus,
    RecommendationType,
    StudentFlashcardProgress,
    StudentRecommendation,
)
from app.models.student import StudentProfile
from app.repositories.assessment_repository import ensure_utc
from app.repositories.gamification_repository import GamificationRepository
from app.schemas.assessment import ScheduleRevisionTaskRequest
from app.schemas.gamification import (
    RecommendationAddToPlanResponse,
    StudentRecommendationResponse,
)
from app.services.assessment_analytics_service import AssessmentAnalyticsService


class RecommendationService:
    """Deterministic rule-based personalized learning recommendations using real Phases 3-6 records."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = GamificationRepository(db)
        self.assessment_analytics = AssessmentAnalyticsService(db)

    def refresh_and_list(
        self,
        profile: StudentProfile,
        *,
        include_resolved: bool = False,
    ) -> list[StudentRecommendationResponse]:
        """Re-evaluates real student metrics, persists new non-duplicate recommendations, and returns them."""
        self._generate_deterministic_recommendations(profile)
        rows = self.repo.list_student_recommendations(
            profile.id,
            status=None if include_resolved else RecommendationStatus.PENDING,
        )
        priority_rank = {
            RecommendationPriority.HIGH: 0,
            RecommendationPriority.MEDIUM: 1,
            RecommendationPriority.LOW: 2,
        }
        rows.sort(
            key=lambda r: (
                0 if r.status == RecommendationStatus.PENDING else 1,
                priority_rank.get(r.priority, 9),
                -(ensure_utc(r.created_at).timestamp() if r.created_at else 0),
            )
        )
        return [self._serialize(r) for r in rows]

    def complete_recommendation(
        self, profile: StudentProfile, rec_id: uuid.UUID
    ) -> StudentRecommendationResponse:
        rec = self.repo.get_recommendation(rec_id, student_id=profile.id)
        if rec is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found."
            )
        rec.status = RecommendationStatus.COMPLETED
        rec.completed_at = utc_now()
        self.db.commit()
        loaded = self.repo.get_recommendation(rec.id, student_id=profile.id)
        assert loaded is not None
        return self._serialize(loaded)

    def dismiss_recommendation(
        self, profile: StudentProfile, rec_id: uuid.UUID
    ) -> StudentRecommendationResponse:
        rec = self.repo.get_recommendation(rec_id, student_id=profile.id)
        if rec is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found."
            )
        rec.status = RecommendationStatus.DISMISSED
        rec.completed_at = utc_now()
        self.db.commit()
        loaded = self.repo.get_recommendation(rec.id, student_id=profile.id)
        assert loaded is not None
        return self._serialize(loaded)

    def add_to_study_plan(
        self, profile: StudentProfile, rec_id: uuid.UUID
    ) -> RecommendationAddToPlanResponse:
        rec = self.repo.get_recommendation(rec_id, student_id=profile.id)
        if rec is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found."
            )
        topic_name = rec.topic.topic_name if rec.topic else rec.title
        task_type = (
            "practice"
            if rec.recommendation_type == RecommendationType.PRACTICE
            else "revision"
        )
        scheduled = self.assessment_analytics.schedule_revision_task(
            profile,
            ScheduleRevisionTaskRequest(
                subject_id=rec.subject_id,
                chapter_id=rec.chapter_id,
                topic_name=topic_name,
                task_type=task_type,
                estimated_duration_minutes=30,
            ),
        )
        return RecommendationAddToPlanResponse(
            created=scheduled.created,
            task_id=scheduled.task_id,
            task_title=scheduled.task_title,
            scheduled_date=scheduled.scheduled_date,
            message=scheduled.message,
        )

    # ------------------------------------------------------------------
    # Deterministic Rule Engine (No Hallucinated Performance Data!)
    # ------------------------------------------------------------------

    def _generate_deterministic_recommendations(self, profile: StudentProfile) -> None:
        settings = get_settings()
        min_attempts = settings.ASSESSMENT_MIN_WEAK_TOPIC_ATTEMPTS
        weak_thresh = settings.ASSESSMENT_WEAK_TOPIC_ACCURACY_THRESHOLD
        now = utc_now()

        existing_rows = self.repo.list_student_recommendations(profile.id, status=None)
        # Never duplicate an existing PENDING recommendation, and respect DISMISSED keys
        blocked_keys = {
            r.dedupe_key
            for r in existing_rows
            if r.status in (RecommendationStatus.PENDING, RecommendationStatus.DISMISSED)
        }

        def add_if_new(
            *,
            dedupe_key: str,
            rec_type: RecommendationType,
            subject_id: uuid.UUID,
            chapter_id: uuid.UUID | None,
            topic_id: uuid.UUID | None,
            title: str,
            explanation: str,
            reason: str,
            priority: RecommendationPriority,
            suggested_action: str,
            resource_url: str | None,
        ) -> None:
            if dedupe_key in blocked_keys:
                return
            blocked_keys.add(dedupe_key)
            self.db.add(
                StudentRecommendation(
                    student_id=profile.id,
                    recommendation_type=rec_type,
                    subject_id=subject_id,
                    chapter_id=chapter_id,
                    topic_id=topic_id,
                    title=title[:220],
                    explanation=explanation,
                    reason=reason[:280],
                    priority=priority,
                    suggested_action=suggested_action[:240],
                    related_resource_url=resource_url,
                    dedupe_key=dedupe_key[:180],
                    status=RecommendationStatus.PENDING,
                )
            )

        # RULE 1: Topic Accuracy (Weak Topic vs Stale Revision vs Strength)
        # Strictly honors min_attempts >= 3 before labeling ANY topic as weak!
        topic_perfs = self.assessment_analytics.get_topic_performance(profile)
        for tp in topic_perfs:
            if tp.topic_id is None:
                continue
            if tp.total_attempted >= min_attempts and tp.accuracy_percentage < weak_thresh:
                add_if_new(
                    dedupe_key=f"weak_topic:{tp.topic_id}",
                    rec_type=RecommendationType.WEAK_TOPIC,
                    subject_id=tp.subject_id,
                    chapter_id=tp.chapter_id,
                    topic_id=tp.topic_id,
                    title=f"Focus Practice: {tp.topic_name}",
                    explanation=(
                        f"Your accuracy in {tp.topic_name} ({tp.subject_name}) is "
                        f"{tp.accuracy_percentage:.1f}% across {tp.total_attempted} verified attempts "
                        f"(below the {weak_thresh:.0f}% mastery target)."
                    ),
                    reason=f"{tp.accuracy_percentage:.0f}% accuracy across {tp.total_attempted} attempts",
                    priority=RecommendationPriority.HIGH,
                    suggested_action="Review textbook notes and attempt a focused topic practice quiz.",
                    resource_url=f"/dashboard/practice/setup?mode=topic&subject_id={tp.subject_id}&topic_id={tp.topic_id}",
                )
                add_if_new(
                    dedupe_key=f"study_plan_topic:{tp.topic_id}",
                    rec_type=RecommendationType.STUDY_PLAN,
                    subject_id=tp.subject_id,
                    chapter_id=tp.chapter_id,
                    topic_id=tp.topic_id,
                    title=f"Schedule Revision Block: {tp.topic_name}",
                    explanation=(
                        f"Adding a dedicated 30-minute study block for {tp.topic_name} "
                        "to your Study Planner helps convert weak concepts into reliable exam marks."
                    ),
                    reason="Weak topic identified from verified quiz history",
                    priority=RecommendationPriority.MEDIUM,
                    suggested_action="Add this topic directly to your active Study Planner.",
                    resource_url="/dashboard/study-planner",
                )
            elif (
                tp.total_attempted >= min_attempts
                and tp.accuracy_percentage >= 80.0
            ):
                add_if_new(
                    dedupe_key=f"strength_topic:{tp.topic_id}",
                    rec_type=RecommendationType.STRENGTH,
                    subject_id=tp.subject_id,
                    chapter_id=tp.chapter_id,
                    topic_id=tp.topic_id,
                    title=f"Strong Mastery: {tp.topic_name}",
                    explanation=(
                        f"Great consistency in {tp.topic_name} ({tp.accuracy_percentage:.1f}% over "
                        f"{tp.total_attempted} attempts). Keep it sharp with occasional timed revision."
                    ),
                    reason=f"Consistently strong ({tp.accuracy_percentage:.0f}% accuracy)",
                    priority=RecommendationPriority.LOW,
                    suggested_action="Maintain mastery with periodic flashcards or mock exams.",
                    resource_url=f"/dashboard/flashcards?subject_id={tp.subject_id}",
                )
            elif (
                tp.last_attempted_at is not None
                and (now - (ensure_utc(tp.last_attempted_at) or now)) >= timedelta(days=7)
                and tp.accuracy_percentage < 75.0
            ):
                add_if_new(
                    dedupe_key=f"stale_revision:{tp.topic_id}",
                    rec_type=RecommendationType.REVISION,
                    subject_id=tp.subject_id,
                    chapter_id=tp.chapter_id,
                    topic_id=tp.topic_id,
                    title=f"Time to Revise: {tp.topic_name}",
                    explanation=(
                        f"You have not revised {tp.topic_name} in over 7 days and your last accuracy was "
                        f"{tp.accuracy_percentage:.1f}%."
                    ),
                    reason="Topic not revised recently",
                    priority=RecommendationPriority.MEDIUM,
                    suggested_action="Complete a quick revision quiz or flashcard deck.",
                    resource_url=f"/dashboard/practice/setup?mode=topic&subject_id={tp.subject_id}&topic_id={tp.topic_id}",
                )

        # RULE 2: Low Flashcard Mastery / Due Cards -> Revision Recommendation
        fc_rows = list(
            self.db.scalars(
                select(StudentFlashcardProgress)
                .options(
                    selectinload(StudentFlashcardProgress.flashcard).selectinload(Flashcard.deck)
                )
                .where(StudentFlashcardProgress.student_id == profile.id)
            ).all()
        )
        low_mastery_by_deck: dict[uuid.UUID, tuple[FlashcardDeck, int]] = {}
        for fp in fc_rows:
            if fp.flashcard is None or fp.flashcard.deck is None:
                continue
            is_low = (
                fp.difficulty_rating in (FlashcardRating.AGAIN, FlashcardRating.DIFFICULT)
                or fp.mastery_status == FlashcardMasteryStatus.LEARNING
            )
            if is_low:
                deck = fp.flashcard.deck
                prev_cnt = low_mastery_by_deck[deck.id][1] if deck.id in low_mastery_by_deck else 0
                low_mastery_by_deck[deck.id] = (deck, prev_cnt + 1)

        for deck_id, (deck, low_cnt) in low_mastery_by_deck.items():
            add_if_new(
                dedupe_key=f"flashcard_revision:{deck_id}",
                rec_type=RecommendationType.REVISION,
                subject_id=deck.subject_id,
                chapter_id=deck.chapter_id,
                topic_id=deck.topic_id,
                title=f"Revise Flashcards: {deck.title}",
                explanation=(
                    f"{low_cnt} flashcard(s) in '{deck.title}' were marked Again or Difficult "
                    "and need spaced-repetition review."
                ),
                reason=f"{low_cnt} low-mastery flashcard(s) due for revision",
                priority=RecommendationPriority.HIGH if low_cnt >= 3 else RecommendationPriority.MEDIUM,
                suggested_action="Open Flashcards and complete due reviews.",
                resource_url="/dashboard/flashcards",
            )

        # RULE 3: Repeated Mistakes in Quiz Answers -> Mistake Recovery Practice Recommendation
        incorrect_rows = self.db.execute(
            select(QuizAttempt.subject_id, Question.chapter_id)
            .join(StudentAnswer, StudentAnswer.attempt_id == QuizAttempt.id)
            .join(Question, StudentAnswer.question_id == Question.id)
            .where(
                QuizAttempt.student_id == profile.id,
                QuizAttempt.status.in_([AttemptStatus.SUBMITTED, AttemptStatus.EXPIRED]),
                StudentAnswer.is_correct.is_(False),
            )
        ).all()
        mistakes_by_subj: dict[uuid.UUID, int] = {}
        for subj_id, _ in incorrect_rows:
            mistakes_by_subj[subj_id] = mistakes_by_subj.get(subj_id, 0) + 1

        subj_names = {
            link.subject_id: link.subject.name
            for link in profile.student_subjects
            if link.subject is not None
        }
        for subj_id, err_cnt in mistakes_by_subj.items():
            if err_cnt >= 2:
                s_name = subj_names.get(subj_id, "Your Subject")
                add_if_new(
                    dedupe_key=f"mistake_practice:{subj_id}",
                    rec_type=RecommendationType.PRACTICE,
                    subject_id=subj_id,
                    chapter_id=None,
                    topic_id=None,
                    title=f"Mistake Recovery Practice: {s_name}",
                    explanation=(
                        f"You have {err_cnt} previously missed question(s) in {s_name}. "
                        "Retrying your missed questions directly reinforces weak exam areas."
                    ),
                    reason=f"{err_cnt} incorrect question(s) in recent assessments",
                    priority=RecommendationPriority.MEDIUM,
                    suggested_action="Launch Mistake Recovery practice drill.",
                    resource_url=f"/dashboard/practice/setup?mode=previously_incorrect&subject_id={subj_id}",
                )

        # RULE 4: Declining Subject Performance -> Study Plan Recommendation
        subj_perfs = self.assessment_analytics.get_subject_performance(profile)
        for sp in subj_perfs:
            if sp.trend == "declining":
                add_if_new(
                    dedupe_key=f"declining_subject:{sp.subject_id}",
                    rec_type=RecommendationType.STUDY_PLAN,
                    subject_id=sp.subject_id,
                    chapter_id=None,
                    topic_id=None,
                    title=f"Stabilize Score Trend in {sp.subject_name}",
                    explanation=(
                        f"Recent assessment scores in {sp.subject_name} have dipped compared to "
                        "earlier attempts. Scheduling focused revision blocks can help reverse the trend."
                    ),
                    reason="Recent assessment trend declining",
                    priority=RecommendationPriority.HIGH,
                    suggested_action="Add a revision task to your Study Planner and review weak chapters.",
                    resource_url="/dashboard/study-planner",
                )

        self.db.commit()

    @staticmethod
    def _serialize(rec: StudentRecommendation) -> StudentRecommendationResponse:
        return StudentRecommendationResponse(
            id=rec.id,
            recommendation_type=rec.recommendation_type,
            subject_id=rec.subject_id,
            subject_name=rec.subject.name if rec.subject else "",
            chapter_id=rec.chapter_id,
            chapter_title=(
                f"Chapter {rec.chapter.chapter_number}: {rec.chapter.title}"
                if rec.chapter
                else None
            ),
            topic_id=rec.topic_id,
            topic_name=rec.topic.topic_name if rec.topic else None,
            title=rec.title,
            explanation=rec.explanation,
            reason=rec.reason,
            priority=rec.priority,
            suggested_action=rec.suggested_action,
            related_resource_url=rec.related_resource_url,
            status=rec.status,
            created_at=rec.created_at,
            completed_at=rec.completed_at,
        )
