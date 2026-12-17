from __future__ import annotations

from datetime import date, timedelta
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.academic import Subject
from app.models.assessment import AttemptStatus, AttemptType, QuizAttempt
from app.models.content import Chapter
from app.models.planner import (
    StudyPlan,
    StudyPlanStatus,
    StudyPlanTask,
    StudyTaskStatus,
    StudyTaskType,
)
from app.models.student import StudentProfile
from app.repositories.assessment_repository import AssessmentRepository
from app.schemas.assessment import (
    AssessmentHistoryItemResponse,
    AssessmentPerformanceOverviewResponse,
    AssessmentRecommendationResponse,
    ChapterAssessmentPerformanceResponse,
    ScheduleRevisionTaskRequest,
    ScheduleRevisionTaskResponse,
    SubjectAssessmentPerformanceResponse,
    TopicAssessmentPerformanceResponse,
)


def classify_topic_performance(
    *,
    total_attempted: int,
    accuracy_percentage: float,
    min_attempts: int,
    weak_threshold: float,
) -> str:
    """Strictly respects minimum attempt threshold — never labels a topic weak on 1-2 attempts."""
    if total_attempted < min_attempts:
        return "insufficient_attempts"
    if accuracy_percentage < weak_threshold:
        return "weak"
    if accuracy_percentage < 80.0:
        return "improving"
    return "strong"


class AssessmentAnalyticsService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AssessmentRepository(db)

    def get_performance_overview(
        self, profile: StudentProfile
    ) -> AssessmentPerformanceOverviewResponse:
        completed = self.repo.list_student_attempts(
            student_id=profile.id, completed_only=True, limit=200
        )
        total_quizzes = sum(
            1 for a in completed if a.attempt_type != AttemptType.MOCK_EXAM
        )
        total_mocks = sum(
            1 for a in completed if a.attempt_type == AttemptType.MOCK_EXAM
        )
        total_practiced = sum(
            a.correct_answers + a.incorrect_answers for a in completed
        )
        total_correct = sum(a.correct_answers for a in completed)
        avg_mcq_acc = (
            round((total_correct / total_practiced) * 100.0, 1)
            if total_practiced > 0
            else 0.0
        )
        highest_pct = (
            round(max(a.percentage for a in completed), 1) if completed else 0.0
        )

        return AssessmentPerformanceOverviewResponse(
            total_quizzes_attempted=total_quizzes,
            total_mock_tests_attempted=total_mocks,
            total_questions_practiced=total_practiced,
            average_mcq_accuracy=avg_mcq_acc,
            highest_quiz_percentage=highest_pct,
            recent_attempts=[self._serialize_history_item(a) for a in completed[:10]],
        )

    def get_history(
        self,
        profile: StudentProfile,
        *,
        subject_id: uuid.UUID | None = None,
        attempt_type: AttemptType | None = None,
        limit: int = 50,
    ) -> list[AssessmentHistoryItemResponse]:
        attempts = self.repo.list_student_attempts(
            student_id=profile.id,
            subject_id=subject_id,
            attempt_type=attempt_type,
            completed_only=False,
            limit=min(max(1, limit), 200),
        )
        return [self._serialize_history_item(a) for a in attempts]

    def get_subject_performance(
        self, profile: StudentProfile
    ) -> list[SubjectAssessmentPerformanceResponse]:
        completed = self.repo.list_student_attempts(
            student_id=profile.id, completed_only=True, limit=300
        )
        by_subj: dict[uuid.UUID, list[QuizAttempt]] = {}
        for att in completed:
            by_subj.setdefault(att.subject_id, []).append(att)

        results: list[SubjectAssessmentPerformanceResponse] = []
        for link in profile.student_subjects:
            if link.subject is None:
                continue
            subj = link.subject
            atts = by_subj.get(subj.id, [])
            attempted = sum(a.correct_answers + a.incorrect_answers for a in atts)
            correct = sum(a.correct_answers for a in atts)
            incorrect = sum(a.incorrect_answers for a in atts)
            acc = round((correct / attempted) * 100.0, 1) if attempted > 0 else 0.0
            recent_pct = round(atts[0].percentage, 1) if atts else None

            if len(atts) < 2:
                trend = "insufficient_data"
            else:
                # atts is newest-first
                recent_avg = sum(a.percentage for a in atts[:2]) / 2.0
                older_slice = atts[2:5] if len(atts) > 2 else [atts[-1]]
                older_avg = sum(a.percentage for a in older_slice) / len(older_slice)
                delta = recent_avg - older_avg
                if delta >= 5.0:
                    trend = "improving"
                elif delta <= -5.0:
                    trend = "declining"
                else:
                    trend = "stable"

            results.append(
                SubjectAssessmentPerformanceResponse(
                    subject_id=subj.id,
                    subject_name=subj.name,
                    questions_attempted=attempted,
                    correct_answers=correct,
                    incorrect_answers=incorrect,
                    accuracy_percentage=acc,
                    attempts_count=len(atts),
                    recent_percentage=recent_pct,
                    trend=trend,  # type: ignore[arg-type]
                )
            )

        results.sort(key=lambda r: (-r.attempts_count, r.subject_name))
        return results

    def get_chapter_performance(
        self, profile: StudentProfile, *, subject_id: uuid.UUID | None = None
    ) -> list[ChapterAssessmentPerformanceResponse]:
        answers = self.repo.list_completed_student_answers(
            student_id=profile.id, subject_id=subject_id
        )
        topic_perfs = self.get_topic_performance(profile, subject_id=subject_id)
        weak_topics_by_chapter: dict[uuid.UUID, int] = {}
        for tp in topic_perfs:
            if tp.chapter_id and tp.classification == "weak":
                weak_topics_by_chapter[tp.chapter_id] = (
                    weak_topics_by_chapter.get(tp.chapter_id, 0) + 1
                )

        buckets: dict[uuid.UUID, dict[str, object]] = {}
        for ans in answers:
            if ans.is_correct is None or ans.question is None or ans.question.chapter is None:
                continue
            ch = ans.question.chapter
            subj = ans.question.subject
            entry = buckets.setdefault(
                ch.id,
                {
                    "chapter_id": ch.id,
                    "chapter_title": f"Chapter {ch.chapter_number}: {ch.title}",
                    "subject_id": subj.id,
                    "subject_name": subj.name,
                    "attempted": 0,
                    "correct": 0,
                    "last_practiced_at": ans.submitted_at,
                },
            )
            entry["attempted"] = int(entry["attempted"]) + 1  # type: ignore[arg-type]
            if ans.is_correct:
                entry["correct"] = int(entry["correct"]) + 1  # type: ignore[arg-type]
            if ans.submitted_at and (
                entry["last_practiced_at"] is None
                or ans.submitted_at > entry["last_practiced_at"]  # type: ignore[operator]
            ):
                entry["last_practiced_at"] = ans.submitted_at

        settings = get_settings()
        min_attempts = settings.ASSESSMENT_MIN_WEAK_TOPIC_ATTEMPTS
        weak_thresh = settings.ASSESSMENT_WEAK_TOPIC_ACCURACY_THRESHOLD

        items: list[ChapterAssessmentPerformanceResponse] = []
        for ch_id, data in buckets.items():
            att = int(data["attempted"])  # type: ignore[arg-type]
            cor = int(data["correct"])  # type: ignore[arg-type]
            acc = round((cor / att) * 100.0, 1) if att > 0 else 0.0
            weak_cnt = weak_topics_by_chapter.get(ch_id, 0)
            if att < min_attempts:
                action = f"Practice at least {min_attempts - att} more question(s) for a reliable chapter score."
            elif acc < weak_thresh or weak_cnt > 0:
                action = "Review textbook chapter concepts, ask AI Tutor, and schedule a focused revision block."
            elif acc < 80.0:
                action = "Attempt another timed chapter MCQ drill to raise accuracy above 80%."
            else:
                action = "Strong grasp — keep sharp with periodic spaced revision."

            items.append(
                ChapterAssessmentPerformanceResponse(
                    chapter_id=ch_id,
                    chapter_title=str(data["chapter_title"]),
                    subject_id=data["subject_id"],  # type: ignore[arg-type]
                    subject_name=str(data["subject_name"]),
                    questions_attempted=att,
                    correct_answers=cor,
                    accuracy_percentage=acc,
                    weak_topics_count=weak_cnt,
                    last_practiced_at=data["last_practiced_at"],  # type: ignore[arg-type]
                    recommended_action=action,
                )
            )
        items.sort(key=lambda x: (x.accuracy_percentage, -x.questions_attempted))
        return items

    def get_topic_performance(
        self, profile: StudentProfile, *, subject_id: uuid.UUID | None = None
    ) -> list[TopicAssessmentPerformanceResponse]:
        settings = get_settings()
        min_attempts = settings.ASSESSMENT_MIN_WEAK_TOPIC_ATTEMPTS
        weak_thresh = settings.ASSESSMENT_WEAK_TOPIC_ACCURACY_THRESHOLD

        rows = self.repo.list_student_topic_performances(
            student_id=profile.id, subject_id=subject_id
        )
        results: list[TopicAssessmentPerformanceResponse] = []
        for row in rows:
            classification = classify_topic_performance(
                total_attempted=row.total_attempted,
                accuracy_percentage=row.accuracy_percentage,
                min_attempts=min_attempts,
                weak_threshold=weak_thresh,
            )
            ch_title = (
                f"Chapter {row.chapter.chapter_number}: {row.chapter.title}"
                if row.chapter
                else None
            )
            results.append(
                TopicAssessmentPerformanceResponse(
                    topic_id=row.topic_id,
                    topic_name=row.topic.topic_name if row.topic else "General Topic",
                    chapter_id=row.chapter_id,
                    chapter_title=ch_title,
                    subject_id=row.subject_id,
                    subject_name=row.subject.name if row.subject else "",
                    total_attempted=row.total_attempted,
                    correct_answers=row.correct_answers,
                    incorrect_answers=row.incorrect_answers,
                    accuracy_percentage=round(row.accuracy_percentage, 1),
                    classification=classification,  # type: ignore[arg-type]
                    min_attempts_required=min_attempts,
                    last_attempted_at=row.last_attempted_at,
                )
            )
        return results

    def get_recommendations(
        self, profile: StudentProfile, *, subject_id: uuid.UUID | None = None
    ) -> list[AssessmentRecommendationResponse]:
        topic_perfs = self.get_topic_performance(profile, subject_id=subject_id)
        recs: list[AssessmentRecommendationResponse] = []

        for tp in topic_perfs:
            if tp.classification == "weak":
                recs.append(
                    AssessmentRecommendationResponse(
                        recommendation_type="weak_topic",
                        subject_id=tp.subject_id,
                        subject_name=tp.subject_name,
                        chapter_id=tp.chapter_id,
                        chapter_title=tp.chapter_title,
                        topic_id=tp.topic_id,
                        topic_name=tp.topic_name,
                        message=(
                            f"Your accuracy in '{tp.topic_name}' is {tp.accuracy_percentage:.0f}% "
                            f"across {tp.total_attempted} verified attempts."
                        ),
                        suggested_action=(
                            "Review this topic in your textbook, ask the AI Tutor for step-by-step help, "
                            "and schedule a 30-minute revision session in your Study Planner."
                        ),
                        ai_tutor_prompt=(
                            f"Explain {tp.topic_name} in {tp.subject_name} step-by-step with textbook examples."
                        ),
                        can_add_planner_task=True,
                    )
                )
            elif tp.classification == "insufficient_attempts" and tp.incorrect_answers > 0:
                remaining = max(1, tp.min_attempts_required - tp.total_attempted)
                recs.append(
                    AssessmentRecommendationResponse(
                        recommendation_type="insufficient_attempts",
                        subject_id=tp.subject_id,
                        subject_name=tp.subject_name,
                        chapter_id=tp.chapter_id,
                        chapter_title=tp.chapter_title,
                        topic_id=tp.topic_id,
                        topic_name=tp.topic_name,
                        message=(
                            f"You have attempted {tp.total_attempted} question(s) in '{tp.topic_name}'. "
                            f"Attempt at least {remaining} more before this topic is evaluated as weak or strong."
                        ),
                        suggested_action="Take a short topic practice quiz to build reliable performance data.",
                        ai_tutor_prompt=f"Give me key points and practice tips for {tp.topic_name} in {tp.subject_name}.",
                        can_add_planner_task=False,
                    )
                )
            elif tp.classification == "improving":
                recs.append(
                    AssessmentRecommendationResponse(
                        recommendation_type="improving",
                        subject_id=tp.subject_id,
                        subject_name=tp.subject_name,
                        chapter_id=tp.chapter_id,
                        chapter_title=tp.chapter_title,
                        topic_id=tp.topic_id,
                        topic_name=tp.topic_name,
                        message=(
                            f"Steady progress in '{tp.topic_name}' ({tp.accuracy_percentage:.0f}% over "
                            f"{tp.total_attempted} attempts)."
                        ),
                        suggested_action="One focused practice quiz can push this topic into the strong zone (80%+).",
                        ai_tutor_prompt=f"What common board exam mistakes should I avoid in {tp.topic_name}?",
                        can_add_planner_task=True,
                    )
                )

        # Prioritize weak topics first
        order_map = {"weak_topic": 0, "revision_needed": 1, "improving": 2, "insufficient_attempts": 3}
        recs.sort(key=lambda r: order_map.get(r.recommendation_type, 9))
        return recs[:10]

    def schedule_revision_task(
        self, profile: StudentProfile, payload: ScheduleRevisionTaskRequest
    ) -> ScheduleRevisionTaskResponse:
        selected_subject_ids = {
            link.subject_id for link in profile.student_subjects if link.subject is not None
        }
        if selected_subject_ids and payload.subject_id not in selected_subject_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Subject is not in your enrolled subjects.",
            )
        subject = self.db.get(Subject, payload.subject_id)
        if subject is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

        chapter = self.db.get(Chapter, payload.chapter_id) if payload.chapter_id else None
        target_label = payload.topic_name or (
            f"Chapter {chapter.chapter_number}: {chapter.title}" if chapter else subject.name
        )
        task_title = (
            f"Revise {target_label} ({subject.name})"
            if payload.task_type == "revision"
            else f"Practice Quiz: {target_label} ({subject.name})"
        )[:255]
        task_type_enum = (
            StudyTaskType.REVISION
            if payload.task_type == "revision"
            else StudyTaskType.PRACTICE
        )

        # Find student's active study plan, or create a clean active 7-day revision plan if none exists
        plan = self.db.scalar(
            select(StudyPlan)
            .where(
                StudyPlan.student_id == profile.id,
                StudyPlan.status == StudyPlanStatus.ACTIVE,
            )
            .order_by(StudyPlan.created_at.desc())
            .limit(1)
        )
        today = date.today()
        if plan is None:
            plan = StudyPlan(
                student_id=profile.id,
                title="Exam Revision & Practice Plan",
                start_date=today,
                end_date=today + timedelta(days=7),
                daily_target_minutes=90,
                preferred_session_minutes=30,
                break_duration_minutes=10,
                generation_method="assessment_revision_v1",
                status=StudyPlanStatus.ACTIVE,
                plan_summary="Automatically initialized from assessment performance recommendations.",
            )
            self.db.add(plan)
            self.db.flush()

        # Deduplicate against existing pending/in-progress task for the same topic/chapter
        existing_stmt = select(StudyPlanTask).where(
            StudyPlanTask.student_id == profile.id,
            StudyPlanTask.study_plan_id == plan.id,
            StudyPlanTask.subject_id == payload.subject_id,
            StudyPlanTask.task_type == task_type_enum,
            StudyPlanTask.task_title == task_title,
            StudyPlanTask.status.in_([StudyTaskStatus.PENDING, StudyTaskStatus.IN_PROGRESS]),
        )
        if payload.chapter_id is not None:
            existing_stmt = existing_stmt.where(StudyPlanTask.chapter_id == payload.chapter_id)
        existing_task = self.db.scalar(existing_stmt.limit(1))
        if existing_task is not None:
            return ScheduleRevisionTaskResponse(
                created=False,
                task_id=existing_task.id,
                task_title=existing_task.task_title,
                scheduled_date=existing_task.scheduled_date.isoformat(),
                message="An active study planner task for this topic already exists (no duplicate created).",
            )

        scheduled_day = today if plan.start_date <= today <= plan.end_date else max(today, plan.start_date)
        if scheduled_day > plan.end_date:
            plan.end_date = scheduled_day

        new_task = StudyPlanTask(
            study_plan_id=plan.id,
            student_id=profile.id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            task_title=task_title,
            task_description=(
                f"Targeted {payload.task_type} task recommended from quiz/mock test performance "
                f"for {target_label}."
            ),
            task_type=task_type_enum,
            scheduled_date=scheduled_day,
            estimated_duration_minutes=payload.estimated_duration_minutes,
            priority_score=85.0,
            priority_reason="Recommended from Phase 5 assessment performance analytics.",
            status=StudyTaskStatus.PENDING,
        )
        self.db.add(new_task)
        self.db.commit()
        return ScheduleRevisionTaskResponse(
            created=True,
            task_id=new_task.id,
            task_title=new_task.task_title,
            scheduled_date=new_task.scheduled_date.isoformat(),
            message="Revision task added to your active Study Planner.",
        )

    @staticmethod
    def _serialize_history_item(att: QuizAttempt) -> AssessmentHistoryItemResponse:
        return AssessmentHistoryItemResponse(
            attempt_id=att.id,
            title=att.title,
            attempt_type=att.attempt_type,
            subject_id=att.subject_id,
            subject_name=att.subject.name if att.subject else "",
            chapter_title=(
                f"Chapter {att.chapter.chapter_number}: {att.chapter.title}"
                if att.chapter
                else None
            ),
            total_questions=att.total_questions,
            correct_answers=att.correct_answers,
            incorrect_answers=att.incorrect_answers,
            obtained_marks=att.obtained_marks,
            total_marks=att.total_marks,
            percentage=att.percentage,
            status=att.status,
            started_at=att.started_at,
            submitted_at=att.submitted_at,
        )
