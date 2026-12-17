from __future__ import annotations

import hashlib
import json
import random
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai.medium_activities import (
    build_daily_challenge_copy,
    generate_funzone_items,
    resolve_student_activity_language,
)
from app.core.security import utc_now
from app.models.academic import Subject
from app.models.assessment import (
    DifficultyLevel,
    Question,
    QuestionType,
    VerificationStatus,
)
from app.models.content import ContentAuditLog
from app.models.gamification import (
    FunActivityAttempt,
    FunActivityStatus,
    FunActivityType,
    FunAttemptStatus,
    FunLearningActivity,
)
from app.models.student import StudentProfile
from app.models.user import User
from app.repositories.gamification_repository import GamificationRepository
from app.schemas.gamification import (
    DailyChallengeSummaryResponse,
    FunActivityAttemptActiveResponse,
    FunActivityCreateRequest,
    FunActivityFeedbackItemResponse,
    FunActivityHistoryItemResponse,
    FunActivityPublicItemResponse,
    FunActivitySubmitRequest,
    FunActivitySubmitResponse,
    FunActivitySummaryResponse,
    FunActivityUpdateRequest,
    FunZoneStartRequest,
    QuickChallengeStartRequest,
)
from app.services.gamification_service import GamificationService, to_local_date


class FunLearningService:
    """Manages interactive educational activities, Quick Quiz Challenge, and Daily Learning Challenge."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = GamificationRepository(db)
        self.gamification = GamificationService(db)

    # ------------------------------------------------------------------
    # Admin CRUD for Educational Activities
    # ------------------------------------------------------------------

    def list_activities_admin(
        self,
        *,
        subject_id: uuid.UUID | None = None,
        activity_type: FunActivityType | None = None,
        status_filter: FunActivityStatus | None = None,
    ) -> list[FunActivitySummaryResponse]:
        items = self.repo.list_activities(
            subject_id=subject_id,
            activity_type=activity_type,
            status=status_filter,
        )
        return [self._serialize_summary(a, False) for a in items]

    def create_activity(
        self, payload: FunActivityCreateRequest, actor: User
    ) -> FunActivitySummaryResponse:
        normalized_items = self._normalize_activity_items(payload.items)
        act = FunLearningActivity(
            title=payload.title.strip(),
            description=payload.description.strip() if payload.description else None,
            activity_type=payload.activity_type,
            board_id=payload.board_id,
            class_id=payload.class_id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            topic_id=payload.topic_id,
            difficulty=payload.difficulty,
            estimated_minutes=payload.estimated_minutes,
            items_json=json.dumps(normalized_items),
            source_type="admin_created",
            status=payload.status,
            is_daily_challenge=payload.is_daily_challenge
            or payload.activity_type == FunActivityType.DAILY_CHALLENGE,
            challenge_date=payload.challenge_date,
            created_by=actor.id,
        )
        self.db.add(act)
        self.db.flush()
        self.db.add(
            ContentAuditLog(
                resource_type="fun_activity",
                resource_id=act.id,
                action="fun_activity_created",
                actor_id=actor.id,
                details=f"Created {act.activity_type.value} activity '{act.title}' ({len(normalized_items)} items)",
            )
        )
        self.db.commit()
        loaded = self.repo.get_activity(act.id)
        assert loaded is not None
        return self._serialize_summary(loaded, False)

    def update_activity(
        self, activity_id: uuid.UUID, payload: FunActivityUpdateRequest, actor: User
    ) -> FunActivitySummaryResponse:
        act = self.repo.get_activity(activity_id)
        if act is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found.")
        if payload.title is not None:
            act.title = payload.title.strip()
        if payload.description is not None:
            act.description = payload.description.strip() or None
        if payload.difficulty is not None:
            act.difficulty = payload.difficulty
        if payload.estimated_minutes is not None:
            act.estimated_minutes = payload.estimated_minutes
        if payload.items is not None:
            act.items_json = json.dumps(self._normalize_activity_items(payload.items))
        if payload.status is not None:
            act.status = payload.status
        if payload.is_daily_challenge is not None:
            act.is_daily_challenge = payload.is_daily_challenge
        if payload.challenge_date is not None:
            act.challenge_date = payload.challenge_date
        self.db.add(
            ContentAuditLog(
                resource_type="fun_activity",
                resource_id=act.id,
                action="fun_activity_updated",
                actor_id=actor.id,
                details=f"Updated activity '{act.title}' (status={act.status.value})",
            )
        )
        self.db.commit()
        loaded = self.repo.get_activity(act.id)
        assert loaded is not None
        return self._serialize_summary(loaded, False)

    def delete_activity(self, activity_id: uuid.UUID, actor: User) -> None:
        act = self.repo.get_activity(activity_id)
        if act is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found.")
        self.db.add(
            ContentAuditLog(
                resource_type="fun_activity",
                resource_id=act.id,
                action="fun_activity_deleted",
                actor_id=actor.id,
                details=f"Deleted activity '{act.title}'",
            )
        )
        self.db.delete(act)
        self.db.commit()

    # ------------------------------------------------------------------
    # Student Discovery, Daily Challenge, Start & Submit
    # ------------------------------------------------------------------

    def list_activities_student(
        self,
        *,
        profile: StudentProfile,
        subject_id: uuid.UUID | None = None,
        activity_type: FunActivityType | None = None,
        difficulty: str | None = None,
    ) -> list[FunActivitySummaryResponse]:
        subject_ids = self._student_subject_ids(profile, subject_id)
        acts = self.repo.list_activities(
            subject_id=subject_id,
            subject_ids=subject_ids or None,
            class_id=profile.class_id,
            activity_type=activity_type,
            difficulty=difficulty,
            status=FunActivityStatus.PUBLISHED,
        )
        completed_ids = {
            att.activity_id
            for att in self.repo.list_fun_attempts(profile.id, limit=200)
            if att.activity_id is not None and att.status == FunAttemptStatus.COMPLETED
        }
        return [
            self._serialize_summary(a, a.id in completed_ids)
            for a in acts
            if a.board_id is None or a.board_id == profile.board_id
        ]

    def get_daily_challenge(self, profile: StudentProfile) -> DailyChallengeSummaryResponse:
        tz = self.gamification.get_student_timezone(profile.id)
        today_local = to_local_date(utc_now(), tz)
        completed = self.repo.has_completed_daily_challenge(profile.id, today_local)
        rule = self.repo.get_rule_by_activity_type("daily_challenge_complete")
        reward_pts = rule.points if (rule and rule.is_active) else 20
        lang = resolve_student_activity_language(profile)

        # 1. Check for Admin-published Daily Challenge matching today's date
        subject_ids = self._student_subject_ids(profile, None)
        admin_daily = self._find_admin_daily_challenge(profile, subject_ids, today_local)
        if admin_daily is not None and lang != "urdu":
            items = self._parse_items(admin_daily.items_json)
            return DailyChallengeSummaryResponse(
                challenge_date=today_local,
                available=len(items) > 0,
                completed_today=completed,
                title=admin_daily.title,
                description=admin_daily.description
                or "Complete today's verified syllabus challenge to earn bonus points.",
                language=lang,
                question_count=len(items),
                reward_points=reward_pts,
                activity_id=admin_daily.id,
                message="Completed for today! Come back tomorrow for a fresh challenge."
                if completed
                else None,
            )

        # 2. Check verified Question Bank pool matching student's medium/language, or medium-adapted daily set
        verified_pool = self._load_verified_mcq_pool(profile, subject_ids, difficulty=None)
        if verified_pool and lang != "urdu":
            q_cnt = min(5, len(verified_pool))
            title, desc, msg = build_daily_challenge_copy(
                lang, today_local.strftime("%b %d"), q_cnt, completed
            )
            return DailyChallengeSummaryResponse(
                challenge_date=today_local,
                available=True,
                completed_today=completed,
                title=title,
                description=desc,
                language=lang,
                question_count=q_cnt,
                reward_points=reward_pts,
                activity_id=None,
                message=msg,
            )

        # For Urdu-medium students (or when enrolled subjects exist), generate a medium-native daily challenge
        if subject_ids:
            title, desc, msg = build_daily_challenge_copy(
                lang, today_local.strftime("%b %d"), 5, completed
            )
            return DailyChallengeSummaryResponse(
                challenge_date=today_local,
                available=True,
                completed_today=completed,
                title=title,
                description=desc,
                language=lang,
                question_count=5,
                reward_points=reward_pts,
                activity_id=None,
                message=msg,
            )

        return DailyChallengeSummaryResponse(
            challenge_date=today_local,
            available=False,
            completed_today=completed,
            title=f"Daily Learning Challenge ({today_local.strftime('%b %d')})",
            description="No verified questions are published for your enrolled subjects yet.",
            language=lang,
            question_count=0,
            reward_points=reward_pts,
            activity_id=None,
            message="Once verified questions or daily challenges are published for your class, today's challenge will unlock automatically.",
        )

    def start_daily_challenge(self, profile: StudentProfile) -> FunActivityAttemptActiveResponse:
        tz = self.gamification.get_student_timezone(profile.id)
        today_local = to_local_date(utc_now(), tz)
        subject_ids = self._student_subject_ids(profile, None)
        lang = resolve_student_activity_language(profile)

        admin_daily = self._find_admin_daily_challenge(profile, subject_ids, today_local)
        if admin_daily is not None and lang != "urdu":
            items = self._parse_items(admin_daily.items_json)
            return self._create_attempt(
                profile=profile,
                activity_id=admin_daily.id,
                activity_type=FunActivityType.DAILY_CHALLENGE,
                title=admin_daily.title,
                subject_id=admin_daily.subject_id,
                difficulty=admin_daily.difficulty,
                items=items,
                challenge_date=today_local,
                language=lang,
            )

        seed_val = int(
            hashlib.sha256(
                f"{profile.board_id}:{profile.class_id}:{lang}:{today_local.isoformat()}".encode()
            ).hexdigest()[:12],
            16,
        )
        title, _, _ = build_daily_challenge_copy(lang, today_local.strftime("%b %d"), 5, False)

        # For Urdu-medium students, check Urdu-language verified MCQs first, then medium-native Urdu daily challenge
        if lang == "urdu":
            pool = self._load_verified_mcq_pool(profile, subject_ids, difficulty=None)
            urdu_pool = [q for q in pool if getattr(q.language, "value", "") == "urdu"]
            if len(urdu_pool) >= 3:
                rng = random.Random(seed_val)
                rng.shuffle(urdu_pool)
                chosen = urdu_pool[:5]
                items = [self._question_to_activity_item(q) for q in chosen]
                subj_id = chosen[0].subject_id
            elif subject_ids:
                _, items = generate_funzone_items(
                    mode="brain_blast", lang="urdu", difficulty="medium", seed=seed_val
                )
                subj_id = subject_ids[0]
            else:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="آج کے چیلنج کے لیے مضامین منتخب کریں۔",
                )
            return self._create_attempt(
                profile=profile,
                activity_id=None,
                activity_type=FunActivityType.DAILY_CHALLENGE,
                title=title,
                subject_id=subj_id,
                difficulty="medium",
                items=items,
                challenge_date=today_local,
                language="urdu",
            )

        pool = self._load_verified_mcq_pool(profile, subject_ids, difficulty=None)
        if not pool:
            if not subject_ids:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No verified syllabus questions are available for today's Daily Challenge yet.",
                )
            _, items = generate_funzone_items(
                mode="brain_blast", lang=lang, difficulty="medium", seed=seed_val
            )
            return self._create_attempt(
                profile=profile,
                activity_id=None,
                activity_type=FunActivityType.DAILY_CHALLENGE,
                title=title,
                subject_id=subject_ids[0],
                difficulty="medium",
                items=items,
                challenge_date=today_local,
                language=lang,
            )

        rng = random.Random(seed_val)
        shuffled = list(pool)
        rng.shuffle(shuffled)
        chosen = shuffled[:5]
        items = [self._question_to_activity_item(q) for q in chosen]
        return self._create_attempt(
            profile=profile,
            activity_id=None,
            activity_type=FunActivityType.DAILY_CHALLENGE,
            title=title,
            subject_id=chosen[0].subject_id,
            difficulty="medium",
            items=items,
            challenge_date=today_local,
            language=lang,
        )

    def start_funzone_activity(
        self, profile: StudentProfile, payload: FunZoneStartRequest
    ) -> FunActivityAttemptActiveResponse:
        """Start any FunZone interactive activity in the student's chosen language or study medium."""
        lang = payload.language or resolve_student_activity_language(profile)
        subject_ids = self._student_subject_ids(profile, payload.subject_id)
        if not subject_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please complete academic onboarding and select subjects first.",
            )

        if payload.mode == "quick_quiz":
            return self.start_quick_quiz_challenge(
                profile,
                QuickChallengeStartRequest(
                    subject_id=payload.subject_id,
                    difficulty=payload.difficulty,
                    question_count=5,
                    language=payload.language,
                ),
            )

        mode_type_map: dict[str, FunActivityType] = {
            "brain_blast": FunActivityType.QUICK_QUIZ,
            "memory_match": FunActivityType.MATCH_FOLLOWING,
            "word_explorer": FunActivityType.WORD_CHALLENGE,
            "science_explorer": FunActivityType.QUICK_QUIZ,
            "math_puzzle": FunActivityType.FORMULA_CHALLENGE,
            "picture_learning": FunActivityType.QUICK_QUIZ,
        }
        title, items = generate_funzone_items(
            mode=payload.mode, lang=lang, difficulty=payload.difficulty
        )
        # Prefer Mathematics subject for math_puzzle if enrolled
        chosen_subject_id = subject_ids[0]
        if payload.mode == "math_puzzle" and payload.subject_id is None:
            for link in profile.student_subjects:
                if link.subject and "math" in link.subject.name.lower():
                    chosen_subject_id = link.subject_id
                    break

        return self._create_attempt(
            profile=profile,
            activity_id=None,
            activity_type=mode_type_map.get(payload.mode, FunActivityType.QUICK_QUIZ),
            title=title,
            subject_id=chosen_subject_id,
            difficulty=payload.difficulty,
            items=items,
            challenge_date=None,
            language=lang,
        )

    def start_quick_quiz_challenge(
        self, profile: StudentProfile, payload: QuickChallengeStartRequest
    ) -> FunActivityAttemptActiveResponse:
        lang = payload.language or resolve_student_activity_language(profile)
        subject_ids = self._student_subject_ids(profile, payload.subject_id)
        diff = DifficultyLevel(payload.difficulty) if payload.difficulty else None
        pool = self._load_verified_mcq_pool(profile, subject_ids, difficulty=diff)
        lang_pool = [q for q in pool if getattr(q.language, "value", "") == lang]
        if lang_pool:
            pool = lang_pool
        if not pool:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No verified MCQ questions match your selected subject/difficulty yet.",
            )
        random.shuffle(pool)
        chosen = pool[: payload.question_count]
        items = [self._question_to_activity_item(q) for q in chosen]
        subj = self.db.get(Subject, chosen[0].subject_id)
        title = (
            f"Quick Quiz Challenge: {subj.name}"
            if subj
            else "Quick Quiz Challenge"
        )
        return self._create_attempt(
            profile=profile,
            activity_id=None,
            activity_type=FunActivityType.QUICK_QUIZ,
            title=title,
            subject_id=chosen[0].subject_id,
            difficulty=payload.difficulty or "medium",
            items=items,
            challenge_date=None,
            language=lang,
        )

    def start_activity(
        self, *, profile: StudentProfile, activity_id: uuid.UUID
    ) -> FunActivityAttemptActiveResponse:
        act = self.repo.get_activity(activity_id)
        subject_ids = set(self._student_subject_ids(profile, None))
        if (
            act is None
            or act.status != FunActivityStatus.PUBLISHED
            or (act.class_id is not None and act.class_id != profile.class_id)
            or (act.board_id is not None and act.board_id != profile.board_id)
            or (subject_ids and act.subject_id not in subject_ids)
        ):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found.")

        items = self._parse_items(act.items_json)
        if not items:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This activity has no published items.",
            )
        tz = self.gamification.get_student_timezone(profile.id)
        ch_date = (
            act.challenge_date or to_local_date(utc_now(), tz)
            if act.is_daily_challenge or act.activity_type == FunActivityType.DAILY_CHALLENGE
            else None
        )
        return self._create_attempt(
            profile=profile,
            activity_id=act.id,
            activity_type=act.activity_type,
            title=act.title,
            subject_id=act.subject_id,
            difficulty=act.difficulty,
            items=items,
            challenge_date=ch_date,
        )

    def submit_activity(
        self,
        *,
        profile: StudentProfile,
        activity_or_attempt_id: uuid.UUID,
        payload: FunActivitySubmitRequest,
    ) -> FunActivitySubmitResponse:
        attempt = None
        if payload.attempt_id is not None:
            attempt = self.repo.get_fun_attempt(payload.attempt_id, student_id=profile.id)
        if attempt is None:
            attempt = self.repo.get_fun_attempt(activity_or_attempt_id, student_id=profile.id)
        if attempt is None:
            attempt = self.repo.get_latest_in_progress_fun_attempt(
                profile.id, activity_or_attempt_id
            )
        if attempt is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Active activity attempt not found. Start the activity first.",
            )
        if attempt.status == FunAttemptStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This activity attempt has already been submitted. Duplicate reward claims are blocked.",
            )

        items = self._parse_items(attempt.items_snapshot_json)
        answers_map = {a.item_id: a.answer for a in payload.answers}

        feedback: list[FunActivityFeedbackItemResponse] = []
        correct_count = 0

        for item in items:
            item_id = str(item["item_id"])
            item_type = str(item.get("item_type", "mcq"))
            correct_ans = item["correct_answer"]
            student_ans = answers_map.get(item_id)
            is_right = self._evaluate_item(item_type, student_ans, correct_ans)
            if is_right:
                correct_count += 1
            feedback.append(
                FunActivityFeedbackItemResponse(
                    item_id=item_id,
                    prompt=str(item["prompt"]),
                    student_answer=student_ans,
                    correct_answer=correct_ans,
                    is_correct=is_right,
                    explanation=item.get("explanation"),
                )
            )

        total_items = len(items)
        score_pct = round((correct_count / total_items) * 100.0, 1) if total_items > 0 else 0.0
        now = utc_now()

        attempt.responses_json = json.dumps(
            [{"item_id": a.item_id, "answer": a.answer} for a in payload.answers]
        )
        attempt.total_items = total_items
        attempt.correct_items = correct_count
        attempt.score_percentage = score_pct
        attempt.status = FunAttemptStatus.COMPLETED
        attempt.completed_at = now
        self.db.flush()

        # Backend-controlled idempotent points calculation (NEVER trust client points!)
        points_awarded = 0
        if attempt.activity_type == FunActivityType.DAILY_CHALLENGE:
            tz = self.gamification.get_student_timezone(profile.id)
            ch_day = attempt.challenge_date or to_local_date(now, tz)
            # Only ONE eligible completion reward per daily challenge per student per local day!
            points_awarded += self.gamification.award_points(
                student_id=profile.id,
                rule_activity_type="daily_challenge_complete",
                source_type="daily_challenge",
                source_id=str(attempt.id),
                idempotency_key=f"daily_challenge:{profile.id}:{ch_day.isoformat()}",
                description=f"Completed Daily Learning Challenge ({ch_day.isoformat()})",
            )
            if correct_count > 0:
                points_awarded += self.gamification.award_points(
                    student_id=profile.id,
                    rule_activity_type="quiz_correct_answer",
                    source_type="daily_challenge_answers",
                    source_id=str(attempt.id),
                    idempotency_key=f"daily_challenge_ans:{profile.id}:{ch_day.isoformat()}",
                    description=f"Daily Challenge correct answers ({correct_count}/{total_items})",
                    multiplier=correct_count,
                )
        else:
            # Award base completion points (idempotent per attempt — if repeating exact same Admin activity same day,
            # daily_limit protects against spam; unique attempt_id prevents re-submitting the same attempt)
            source_key = (
                f"fun_activity:{profile.id}:{attempt.activity_id}"
                if attempt.activity_id is not None
                else f"fun_attempt:{attempt.id}"
            )
            points_awarded += self.gamification.award_points(
                student_id=profile.id,
                rule_activity_type="fun_activity_complete",
                source_type="fun_activity",
                source_id=str(attempt.id),
                idempotency_key=source_key,
                description=f"Completed {attempt.title}",
            )
            # Award per-correct-answer bonus ONLY for genuinely correct answers!
            if correct_count > 0:
                ans_key = (
                    f"fun_activity_ans:{profile.id}:{attempt.activity_id}"
                    if attempt.activity_id is not None
                    else f"fun_attempt_ans:{attempt.id}"
                )
                points_awarded += self.gamification.award_points(
                    student_id=profile.id,
                    rule_activity_type="quiz_correct_answer",
                    source_type="fun_activity_answers",
                    source_id=str(attempt.id),
                    idempotency_key=ans_key,
                    description=f"{attempt.title}: {correct_count} correct answer(s)",
                    multiplier=correct_count,
                )

        attempt.points_awarded = points_awarded

        # Record genuine learning activity event -> update streak -> evaluate achievements!
        self.gamification.record_learning_event(
            student_id=profile.id,
            activity_type=f"fun_{attempt.activity_type.value}",
            source_id=str(attempt.id),
            occurred_at=now,
            metadata={"score_percentage": score_pct, "correct_items": correct_count},
        )
        newly_unlocked = self.gamification.evaluate_achievements(profile.id)
        self.db.commit()

        streak_summary = self.gamification.get_streak_summary(profile)
        return FunActivitySubmitResponse(
            attempt_id=attempt.id,
            activity_type=attempt.activity_type,
            title=attempt.title,
            subject_name=attempt.subject.name if attempt.subject else "",
            total_items=total_items,
            correct_items=correct_count,
            score_percentage=score_pct,
            points_awarded=points_awarded,
            newly_unlocked_achievements=newly_unlocked,
            streak=streak_summary,
            feedback=feedback,
            completed_at=now,
        )

    def get_history(
        self, profile: StudentProfile, *, limit: int = 40
    ) -> list[FunActivityHistoryItemResponse]:
        attempts = self.repo.list_fun_attempts(profile.id, limit=min(max(1, limit), 100))
        return [
            FunActivityHistoryItemResponse(
                attempt_id=att.id,
                activity_id=att.activity_id,
                activity_type=att.activity_type,
                title=att.title,
                subject_name=att.subject.name if att.subject else "",
                difficulty=att.difficulty,
                total_items=att.total_items,
                correct_items=att.correct_items,
                score_percentage=att.score_percentage,
                points_awarded=att.points_awarded,
                status=att.status,
                started_at=att.started_at,
                completed_at=att.completed_at,
            )
            for att in attempts
        ]

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    def _create_attempt(
        self,
        *,
        profile: StudentProfile,
        activity_id: uuid.UUID | None,
        activity_type: FunActivityType,
        title: str,
        subject_id: uuid.UUID,
        difficulty: str,
        items: list[dict],
        challenge_date,
        language: str | None = None,
    ) -> FunActivityAttemptActiveResponse:
        resolved_lang = language or resolve_student_activity_language(profile)
        att = FunActivityAttempt(
            student_id=profile.id,
            activity_id=activity_id,
            activity_type=activity_type,
            title=title[:240],
            subject_id=subject_id,
            difficulty=difficulty,
            challenge_date=challenge_date,
            items_snapshot_json=json.dumps(items),
            total_items=len(items),
            status=FunAttemptStatus.IN_PROGRESS,
        )
        self.db.add(att)
        self.db.commit()
        loaded = self.repo.get_fun_attempt(att.id, student_id=profile.id)
        assert loaded is not None

        public_items: list[FunActivityPublicItemResponse] = []
        for it in items:
            pairs = it.get("pairs")
            left_terms: list[str] = []
            right_terms: list[str] = []
            if isinstance(pairs, dict) and pairs:
                left_terms = list(pairs.keys())
                right_terms = list(pairs.values())
                random.shuffle(right_terms)
            public_items.append(
                FunActivityPublicItemResponse(
                    item_id=str(it["item_id"]),
                    prompt=str(it["prompt"]),
                    item_type=str(it.get("item_type", "mcq")),
                    options=list(it.get("options") or []),
                    left_terms=left_terms,
                    right_terms=right_terms,
                    hint=it.get("hint"),
                    diagram_id=it.get("diagram_id"),
                )
            )

        return FunActivityAttemptActiveResponse(
            attempt_id=loaded.id,
            activity_id=loaded.activity_id,
            activity_type=loaded.activity_type,
            title=loaded.title,
            subject_id=loaded.subject_id,
            subject_name=loaded.subject.name if loaded.subject else "",
            difficulty=loaded.difficulty,
            language=resolved_lang,
            total_items=loaded.total_items,
            status=loaded.status,
            started_at=loaded.started_at,
            items=public_items,
        )

    def _load_verified_mcq_pool(
        self,
        profile: StudentProfile,
        subject_ids: list[uuid.UUID],
        *,
        difficulty: DifficultyLevel | None,
    ) -> list[Question]:
        stmt = (
            select(Question)
            .options(selectinload(Question.options), selectinload(Question.subject))
            .where(
                Question.board_id == profile.board_id,
                Question.class_id == profile.class_id,
                Question.verification_status == VerificationStatus.VERIFIED,
                Question.is_active.is_(True),
                Question.question_type.in_([QuestionType.MCQ, QuestionType.TRUE_FALSE]),
            )
        )
        if subject_ids:
            stmt = stmt.where(Question.subject_id.in_(subject_ids))
        if difficulty is not None:
            stmt = stmt.where(Question.difficulty_level == difficulty)
        qs = list(self.db.scalars(stmt).all())
        return [q for q in qs if any(o.is_correct for o in q.options)]

    def _find_admin_daily_challenge(
        self, profile: StudentProfile, subject_ids: list[uuid.UUID], today_local
    ) -> FunLearningActivity | None:
        acts = self.repo.list_activities(
            subject_ids=subject_ids or None,
            class_id=profile.class_id,
            activity_type=FunActivityType.DAILY_CHALLENGE,
            status=FunActivityStatus.PUBLISHED,
        )
        for act in acts:
            if act.board_id is not None and act.board_id != profile.board_id:
                continue
            if act.challenge_date == today_local:
                return act
        return None

    @staticmethod
    def _question_to_activity_item(q: Question) -> dict:
        opts = sorted(q.options, key=lambda o: o.display_order)
        opt_texts = [o.option_text for o in opts]
        correct = next((o.option_text for o in opts if o.is_correct), opt_texts[0] if opt_texts else "")
        return {
            "item_id": str(q.id),
            "prompt": q.question_text,
            "item_type": "true_false" if q.question_type == QuestionType.TRUE_FALSE else "mcq",
            "options": opt_texts,
            "correct_answer": correct,
            "explanation": q.explanation or f"Verified answer: {correct}",
            "hint": None,
        }

    @staticmethod
    def _normalize_activity_items(items: list) -> list[dict]:
        out: list[dict] = []
        for idx, it in enumerate(items):
            item_id = it.item_id or f"item-{idx + 1}"
            options = list(it.options)
            if it.item_type == "true_false" and not options:
                options = ["True", "False"]
            out.append(
                {
                    "item_id": item_id,
                    "prompt": it.prompt.strip(),
                    "item_type": it.item_type,
                    "options": options,
                    "pairs": it.pairs,
                    "correct_answer": it.correct_answer,
                    "explanation": it.explanation.strip() if it.explanation else None,
                    "hint": it.hint.strip() if it.hint else None,
                }
            )
        return out

    @staticmethod
    def _parse_items(raw_json: str) -> list[dict]:
        try:
            data = json.loads(raw_json or "[]")
            return data if isinstance(data, list) else []
        except Exception:
            return []

    @staticmethod
    def _evaluate_item(
        item_type: str,
        student_ans: str | dict[str, str] | None,
        correct_ans: str | dict[str, str],
    ) -> bool:
        if student_ans is None:
            return False
        if item_type == "match_pair" and isinstance(correct_ans, dict):
            if not isinstance(student_ans, dict):
                return False
            if len(student_ans) != len(correct_ans):
                return False
            return all(
                str(student_ans.get(k, "")).strip().lower() == str(v).strip().lower()
                for k, v in correct_ans.items()
            )
        return str(student_ans).strip().lower() == str(correct_ans).strip().lower()

    @staticmethod
    def _student_subject_ids(
        profile: StudentProfile, requested_subject_id: uuid.UUID | None
    ) -> list[uuid.UUID]:
        enrolled = [
            link.subject_id for link in profile.student_subjects if link.subject is not None
        ]
        if requested_subject_id is not None:
            if enrolled and requested_subject_id not in enrolled:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Subject is not in your enrolled academic profile.",
                )
            return [requested_subject_id]
        return enrolled

    def _serialize_summary(
        self, act: FunLearningActivity, completed_by_student: bool
    ) -> FunActivitySummaryResponse:
        items = self._parse_items(act.items_json)
        return FunActivitySummaryResponse(
            id=act.id,
            title=act.title,
            description=act.description,
            activity_type=act.activity_type,
            subject_id=act.subject_id,
            subject_name=act.subject.name if act.subject else "",
            class_id=act.class_id,
            class_name=act.academic_class.name if act.academic_class else None,
            topic_id=act.topic_id,
            topic_name=act.topic.topic_name if act.topic else None,
            difficulty=act.difficulty,
            question_count=len(items),
            estimated_minutes=act.estimated_minutes,
            source_type=act.source_type,
            status=act.status,
            is_daily_challenge=act.is_daily_challenge,
            challenge_date=act.challenge_date,
            completed_by_student=completed_by_student,
        )
