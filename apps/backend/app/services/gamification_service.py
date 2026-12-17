from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
import json
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import utc_now
from app.models.assessment import (
    AttemptStatus,
    QuizAttempt,
    StudentTopicPerformance,
)
from app.models.content import ContentAuditLog
from app.models.gamification import (
    Achievement,
    AchievementCriteriaType,
    FlashcardDeck,
    FlashcardStatus,
    FunActivityAttempt,
    FunActivityStatus,
    FunActivityType,
    FunAttemptStatus,
    FunLearningActivity,
    GamificationRule,
    LearningActivityEvent,
    PlatformGamificationSetting,
    PointsTransaction,
    PointsTransactionType,
    RecommendationStatus,
    StudentAchievement,
    StudentFlashcardProgress,
    StudentRecommendation,
    StudentStreak,
)
from app.models.planner import StudentStudyPreference, StudySession, StudySessionStatus
from app.models.student import StudentProfile
from app.models.user import User
from app.repositories.assessment_repository import ensure_utc
from app.repositories.gamification_repository import GamificationRepository
from app.schemas.gamification import (
    AchievementCreateRequest,
    AchievementResponse,
    AchievementUpdateRequest,
    AdminGamificationOverviewResponse,
    AdminLeaderboardSettingsSchema,
    GamificationRuleCreateRequest,
    GamificationRuleResponse,
    GamificationRuleUpdateRequest,
    GamificationStreakResponse,
    GamificationSummaryResponse,
    PointsTransactionResponse,
    ReverseTransactionRequest,
    StreakDayPoint,
)


def get_zone(tz_name: str | None) -> ZoneInfo:
    default_tz = get_settings().GAMIFICATION_DEFAULT_TIMEZONE or "Asia/Karachi"
    try:
        return ZoneInfo(tz_name or default_tz)
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def to_local_date(dt_utc: datetime, tz_name: str | None) -> date:
    aware = ensure_utc(dt_utc) or utc_now()
    return aware.astimezone(get_zone(tz_name)).date()


def local_day_start_utc(local_day: date, tz_name: str | None) -> datetime:
    z = get_zone(tz_name)
    local_midnight = datetime.combine(local_day, time.min, tzinfo=z)
    return local_midnight.astimezone(timezone.utc)


def compute_streaks_from_dates(
    distinct_dates: list[date], today_local: date
) -> tuple[int, int, date | None]:
    """Deterministic timezone-safe streak calculation over sorted distinct local dates."""
    if not distinct_dates:
        return 0, 0, None
    ordered = sorted(set(distinct_dates))
    longest = 1
    run = 1
    for i in range(1, len(ordered)):
        if (ordered[i] - ordered[i - 1]).days == 1:
            run += 1
            if run > longest:
                longest = run
        else:
            run = 1

    last_day = ordered[-1]
    # Current streak stays active if last activity was today OR yesterday in student's timezone
    if (today_local - last_day).days > 1:
        current = 0
    else:
        current = 1
        idx = len(ordered) - 1
        while idx > 0 and (ordered[idx] - ordered[idx - 1]).days == 1:
            current += 1
            idx -= 1

    return current, max(longest, current), last_day


class GamificationService:
    """Authoritative backend engine for points ledger, timezone-aware streaks, and achievements."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = GamificationRepository(db)

    def get_student_timezone(self, student_id: uuid.UUID) -> str:
        pref = self.db.scalar(
            select(StudentStudyPreference).where(
                StudentStudyPreference.student_id == student_id
            )
        )
        if pref and pref.timezone:
            return pref.timezone
        return get_settings().GAMIFICATION_DEFAULT_TIMEZONE or "Asia/Karachi"

    # ------------------------------------------------------------------
    # Points Transaction Ledger (Backend-Only, Idempotent, Daily Limits)
    # ------------------------------------------------------------------

    def award_points(
        self,
        *,
        student_id: uuid.UUID,
        rule_activity_type: str,
        source_type: str,
        source_id: str | None,
        idempotency_key: str,
        description: str,
        multiplier: int = 1,
        transaction_type: PointsTransactionType = PointsTransactionType.AWARD,
        override_points: int | None = None,
        commit: bool = False,
    ) -> int:
        """Awards points idempotently using the ledger. Returns points actually awarded (0 if duplicate/inactive/limit)."""
        existing = self.repo.get_transaction_by_idempotency_key(idempotency_key)
        if existing is not None:
            return 0

        if override_points is not None:
            total_pts = max(0, int(override_points))
        else:
            rule = self.repo.get_rule_by_activity_type(rule_activity_type)
            if rule is None or not rule.is_active or rule.points <= 0:
                return 0
            if rule.daily_limit is not None:
                tz = self.get_student_timezone(student_id)
                today_local = to_local_date(utc_now(), tz)
                day_start = local_day_start_utc(today_local, tz)
                used_today = self.repo.count_student_transactions_for_source_since(
                    student_id=student_id,
                    source_type=source_type,
                    since_utc=day_start,
                )
                if used_today >= rule.daily_limit:
                    return 0
            total_pts = rule.points * max(1, int(multiplier))

        if total_pts <= 0:
            return 0

        tx = PointsTransaction(
            student_id=student_id,
            points=total_pts,
            transaction_type=transaction_type,
            source_type=source_type,
            source_id=source_id,
            idempotency_key=idempotency_key,
            description=description[:300],
        )
        self.db.add(tx)
        self.db.flush()
        if commit:
            self.db.commit()
        return total_pts

    # ------------------------------------------------------------------
    # Timezone-Aware Learning Events & Streaks
    # ------------------------------------------------------------------

    def record_learning_event(
        self,
        *,
        student_id: uuid.UUID,
        activity_type: str,
        source_id: str,
        occurred_at: datetime | None = None,
        metadata: dict | None = None,
        tz_override: str | None = None,
        commit: bool = False,
    ) -> StudentStreak:
        tz = tz_override or self.get_student_timezone(student_id)
        ts = ensure_utc(occurred_at) or utc_now()
        local_day = to_local_date(ts, tz)

        existing = self.repo.get_learning_event(student_id, activity_type, source_id)
        if existing is None:
            self.db.add(
                LearningActivityEvent(
                    student_id=student_id,
                    activity_type=activity_type,
                    source_id=source_id,
                    activity_date=local_day,
                    metadata_json=json.dumps(metadata) if metadata else None,
                )
            )
            self.db.flush()

        streak = self.recalculate_streak(
            student_id, tz_override=tz, reference_now_utc=ts
        )

        # Award 7-day streak bonus idempotently whenever hitting a 7-day milestone
        if streak.current_streak >= 7 and streak.current_streak % 7 == 0:
            self.award_points(
                student_id=student_id,
                rule_activity_type="streak_7_day",
                source_type="streak_bonus",
                source_id=f"{local_day.isoformat()}:{streak.current_streak}",
                idempotency_key=f"streak_bonus:{student_id}:{local_day.isoformat()}:{streak.current_streak}",
                description=f"Maintained a {streak.current_streak}-day learning streak!",
                transaction_type=PointsTransactionType.STREAK_BONUS,
                commit=False,
            )

        if commit:
            self.db.commit()
        return streak

    def recalculate_streak(
        self,
        student_id: uuid.UUID,
        *,
        tz_override: str | None = None,
        reference_now_utc: datetime | None = None,
    ) -> StudentStreak:
        tz = tz_override or self.get_student_timezone(student_id)
        today_local = to_local_date(reference_now_utc or utc_now(), tz)
        dates = self.repo.list_distinct_activity_dates(student_id)
        current, longest, last_day = compute_streaks_from_dates(dates, today_local)

        streak = self.repo.get_streak(student_id)
        if streak is None:
            streak = StudentStreak(
                student_id=student_id,
                current_streak=current,
                longest_streak=longest,
                total_active_days=len(dates),
                last_activity_date=last_day,
                timezone=tz,
            )
            self.db.add(streak)
        else:
            streak.current_streak = current
            streak.longest_streak = max(streak.longest_streak, longest)
            streak.total_active_days = len(dates)
            streak.last_activity_date = last_day
            streak.timezone = tz
        self.db.flush()
        return streak

    # ------------------------------------------------------------------
    # Automatic Reusable Achievement Evaluation Engine
    # ------------------------------------------------------------------

    def evaluate_achievements(
        self, student_id: uuid.UUID, *, commit: bool = False
    ) -> list[AchievementResponse]:
        """Evaluates all active achievements against REAL DB metrics; unlocks idempotently."""
        active_achs = self.repo.list_achievements(active_only=True)
        existing_unlocks = self.repo.list_student_achievements(student_id)
        unlocked_ids = {ua.achievement_id for ua in existing_unlocks}

        metrics = self._collect_real_student_metrics(student_id)
        newly_unlocked: list[AchievementResponse] = []

        for ach in active_achs:
            if ach.id in unlocked_ids:
                continue
            if not self._criteria_met(ach, metrics):
                continue

            now = utc_now()
            awarded = 0
            if ach.points_reward > 0:
                awarded = self.award_points(
                    student_id=student_id,
                    rule_activity_type="achievement_bonus",
                    source_type="achievement",
                    source_id=str(ach.id),
                    idempotency_key=f"achievement:{student_id}:{ach.id}",
                    description=f"Achievement unlocked: {ach.name}",
                    transaction_type=PointsTransactionType.ACHIEVEMENT_BONUS,
                    override_points=ach.points_reward,
                    commit=False,
                )

            ua = StudentAchievement(
                student_id=student_id,
                achievement_id=ach.id,
                unlocked_at=now,
                points_awarded=awarded,
            )
            self.db.add(ua)
            self.db.flush()
            unlocked_ids.add(ach.id)
            newly_unlocked.append(self._serialize_achievement(ach, ua))

        if commit:
            self.db.commit()
        return newly_unlocked

    def _collect_real_student_metrics(self, student_id: uuid.UUID) -> dict[str, int]:
        study_sessions = int(
            self.db.scalar(
                select(func.count(StudySession.id)).where(
                    StudySession.student_id == student_id,
                    StudySession.status == StudySessionStatus.COMPLETED,
                )
            )
            or 0
        )
        quizzes_completed = int(
            self.db.scalar(
                select(func.count(QuizAttempt.id)).where(
                    QuizAttempt.student_id == student_id,
                    QuizAttempt.status.in_([AttemptStatus.SUBMITTED, AttemptStatus.EXPIRED]),
                )
            )
            or 0
        )
        perfect_quiz_max_q = int(
            self.db.scalar(
                select(func.coalesce(func.max(QuizAttempt.total_questions), 0)).where(
                    QuizAttempt.student_id == student_id,
                    QuizAttempt.status.in_([AttemptStatus.SUBMITTED, AttemptStatus.EXPIRED]),
                    QuizAttempt.percentage >= 99.9,
                    QuizAttempt.objective_total_marks > 0,
                )
            )
            or 0
        )
        flashcards_reviewed = int(
            self.db.scalar(
                select(func.coalesce(func.sum(StudentFlashcardProgress.review_count), 0)).where(
                    StudentFlashcardProgress.student_id == student_id
                )
            )
            or 0
        )
        streak = self.repo.get_streak(student_id)
        best_streak = max(streak.current_streak, streak.longest_streak) if streak else 0
        daily_challenges = int(
            self.db.scalar(
                select(func.count(FunActivityAttempt.id)).where(
                    FunActivityAttempt.student_id == student_id,
                    FunActivityAttempt.activity_type == FunActivityType.DAILY_CHALLENGE,
                    FunActivityAttempt.status == FunAttemptStatus.COMPLETED,
                )
            )
            or 0
        )
        from app.models.funzone import FunZoneGameSession, FunZoneSessionStatus

        funzone_completed = int(
            self.db.scalar(
                select(func.count(FunZoneGameSession.id)).where(
                    FunZoneGameSession.student_id == student_id,
                    FunZoneGameSession.status == FunZoneSessionStatus.COMPLETED,
                )
            )
            or 0
        )
        fun_activities = (
            int(
                self.db.scalar(
                    select(func.count(FunActivityAttempt.id)).where(
                        FunActivityAttempt.student_id == student_id,
                        FunActivityAttempt.status == FunAttemptStatus.COMPLETED,
                    )
                )
                or 0
            )
            + funzone_completed
        )
        mastered_topics = int(
            self.db.scalar(
                select(func.count(StudentTopicPerformance.id)).where(
                    StudentTopicPerformance.student_id == student_id,
                    StudentTopicPerformance.total_attempted >= 3,
                    StudentTopicPerformance.accuracy_percentage >= 80.0,
                )
            )
            or 0
        )
        return {
            "study_sessions_count": study_sessions,
            "quizzes_completed": quizzes_completed,
            "perfect_quiz_max_questions": perfect_quiz_max_q,
            "flashcards_reviewed": flashcards_reviewed,
            "streak_days": best_streak,
            "daily_challenges_completed": daily_challenges,
            "fun_activities_completed": fun_activities,
            "mastered_topics": mastered_topics,
        }

    @staticmethod
    def _criteria_met(ach: Achievement, metrics: dict[str, int]) -> bool:
        try:
            cfg = json.loads(ach.criteria_config or "{}")
        except Exception:
            cfg = {}
        threshold = int(cfg.get("threshold", 1))
        ct = ach.criteria_type
        if ct == AchievementCriteriaType.STUDY_SESSIONS_COUNT:
            return metrics["study_sessions_count"] >= threshold
        if ct == AchievementCriteriaType.QUIZZES_COMPLETED:
            return metrics["quizzes_completed"] >= threshold
        if ct == AchievementCriteriaType.QUIZ_PERFECT_SCORE:
            min_q = int(cfg.get("min_questions", 3))
            return metrics["perfect_quiz_max_questions"] >= min_q
        if ct == AchievementCriteriaType.FLASHCARDS_REVIEWED:
            return metrics["flashcards_reviewed"] >= threshold
        if ct == AchievementCriteriaType.STREAK_DAYS:
            return metrics["streak_days"] >= threshold
        if ct == AchievementCriteriaType.DAILY_CHALLENGES_COMPLETED:
            return metrics["daily_challenges_completed"] >= threshold
        if ct == AchievementCriteriaType.FUN_ACTIVITIES_COMPLETED:
            return metrics["fun_activities_completed"] >= threshold
        if ct == AchievementCriteriaType.SUBJECT_MASTERY:
            return metrics["mastered_topics"] >= threshold
        return False

    # ------------------------------------------------------------------
    # Student Gamification Views
    # ------------------------------------------------------------------

    def get_streak_summary(self, profile: StudentProfile) -> GamificationStreakResponse:
        tz = self.get_student_timezone(profile.id)
        streak = self.recalculate_streak(profile.id, tz_override=tz)
        self.db.commit()

        today_local = to_local_date(utc_now(), tz)
        start_day = today_local - timedelta(days=6)
        counts = self.repo.count_events_by_date(profile.id, start_day, today_local)

        calendar: list[StreakDayPoint] = []
        active_week = 0
        for offset in range(7):
            d = start_day + timedelta(days=offset)
            c = counts.get(d, 0)
            is_act = c > 0
            if is_act:
                active_week += 1
            calendar.append(
                StreakDayPoint(
                    date=d.isoformat(),
                    day_label=d.strftime("%a"),
                    events_count=c,
                    is_active=is_act,
                )
            )

        return GamificationStreakResponse(
            current_streak=streak.current_streak,
            longest_streak=streak.longest_streak,
            total_active_days=streak.total_active_days,
            last_activity_date=streak.last_activity_date.isoformat()
            if streak.last_activity_date
            else None,
            timezone=streak.timezone,
            active_days_this_week=active_week,
            weekly_calendar=calendar,
        )

    def get_student_achievements(self, profile: StudentProfile) -> list[AchievementResponse]:
        # Evaluate first so any newly met milestone is reflected live
        self.evaluate_achievements(profile.id, commit=True)
        all_achs = self.repo.list_achievements(active_only=True)
        unlocks = {
            ua.achievement_id: ua
            for ua in self.repo.list_student_achievements(profile.id)
        }
        return [self._serialize_achievement(a, unlocks.get(a.id)) for a in all_achs]

    def get_points_history(
        self, profile: StudentProfile, *, limit: int = 50
    ) -> list[PointsTransactionResponse]:
        txs = self.repo.list_student_transactions(profile.id, limit=min(max(1, limit), 200))
        reversed_ids = self.repo.get_reversed_transaction_ids([t.id for t in txs])
        return [self._serialize_tx(t, t.id in reversed_ids) for t in txs]

    def get_summary(self, profile: StudentProfile) -> GamificationSummaryResponse:
        tz = self.get_student_timezone(profile.id)
        today_local = to_local_date(utc_now(), tz)
        today_start = local_day_start_utc(today_local, tz)
        week_start = local_day_start_utc(today_local - timedelta(days=today_local.weekday()), tz)
        month_start = local_day_start_utc(today_local.replace(day=1), tz)

        streak = self.get_streak_summary(profile)
        achievements = self.get_student_achievements(profile)
        unlocked = [a for a in achievements if a.unlocked]
        unlocked.sort(key=lambda a: a.unlocked_at or datetime.min.replace(tzinfo=timezone.utc), reverse=True)

        total_pts = self.repo.sum_student_points(profile.id)
        pts_today = self.repo.sum_student_points(profile.id, since_utc=today_start)
        pts_week = self.repo.sum_student_points(profile.id, since_utc=week_start)
        pts_month = self.repo.sum_student_points(profile.id, since_utc=month_start)

        now = utc_now()
        due_cards = int(
            self.db.scalar(
                select(func.count(StudentFlashcardProgress.id)).where(
                    StudentFlashcardProgress.student_id == profile.id,
                    StudentFlashcardProgress.next_review_at.is_not(None),
                    StudentFlashcardProgress.next_review_at <= now,
                )
            )
            or 0
        )
        pending_recs = int(
            self.db.scalar(
                select(func.count(StudentRecommendation.id)).where(
                    StudentRecommendation.student_id == profile.id,
                    StudentRecommendation.status == RecommendationStatus.PENDING,
                )
            )
            or 0
        )
        daily_done = self.repo.has_completed_daily_challenge(profile.id, today_local)
        recent_txs = self.get_points_history(profile, limit=8)

        return GamificationSummaryResponse(
            total_points=total_pts,
            points_today=pts_today,
            points_this_week=pts_week,
            points_this_month=pts_month,
            unlocked_achievements_count=len(unlocked),
            total_achievements_count=len(achievements),
            flashcards_due_count=due_cards,
            pending_recommendations_count=pending_recs,
            daily_challenge_completed_today=daily_done,
            streak=streak,
            recent_achievements=unlocked[:4],
            recent_transactions=recent_txs,
        )

    # ------------------------------------------------------------------
    # Admin Gamification Management (Rules, Achievements, Reversals, Settings)
    # ------------------------------------------------------------------

    def list_rules(self) -> list[GamificationRuleResponse]:
        return [GamificationRuleResponse.model_validate(r) for r in self.repo.list_rules()]

    def create_rule(
        self, payload: GamificationRuleCreateRequest, actor: User
    ) -> GamificationRuleResponse:
        key = payload.activity_type.strip().lower()
        if self.repo.get_rule_by_activity_type(key) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A gamification rule for this activity_type already exists.",
            )
        rule = GamificationRule(
            activity_type=key,
            title=payload.title.strip(),
            description=payload.description.strip() if payload.description else None,
            points=payload.points,
            daily_limit=payload.daily_limit,
            is_active=payload.is_active,
        )
        self.db.add(rule)
        self.db.flush()
        self.db.add(
            ContentAuditLog(
                resource_type="gamification_rule",
                resource_id=rule.id,
                action="gamification_rule_created",
                actor_id=actor.id,
                details=f"Created rule '{rule.activity_type}' ({rule.points} pts)",
            )
        )
        self.db.commit()
        return GamificationRuleResponse.model_validate(rule)

    def update_rule(
        self, rule_id: uuid.UUID, payload: GamificationRuleUpdateRequest, actor: User
    ) -> GamificationRuleResponse:
        rule = self.repo.get_rule(rule_id)
        if rule is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found.")
        if payload.title is not None:
            rule.title = payload.title.strip()
        if payload.description is not None:
            rule.description = payload.description.strip() or None
        if payload.points is not None:
            rule.points = payload.points
        if payload.clear_daily_limit:
            rule.daily_limit = None
        elif payload.daily_limit is not None:
            rule.daily_limit = payload.daily_limit
        if payload.is_active is not None:
            rule.is_active = payload.is_active
        self.db.add(
            ContentAuditLog(
                resource_type="gamification_rule",
                resource_id=rule.id,
                action="gamification_rule_updated",
                actor_id=actor.id,
                details=f"Updated rule '{rule.activity_type}' -> {rule.points} pts (active={rule.is_active})",
            )
        )
        self.db.commit()
        return GamificationRuleResponse.model_validate(rule)

    def list_achievements_admin(self) -> list[AchievementResponse]:
        return [
            self._serialize_achievement(a, None)
            for a in self.repo.list_achievements(active_only=False)
        ]

    def create_achievement(
        self, payload: AchievementCreateRequest, actor: User
    ) -> AchievementResponse:
        code = payload.code.strip().lower()
        if self.repo.get_achievement_by_code(code) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An achievement with this code already exists.",
            )
        ach = Achievement(
            code=code,
            name=payload.name.strip(),
            description=payload.description.strip(),
            icon=payload.icon.strip(),
            category=payload.category,
            criteria_type=payload.criteria_type,
            criteria_config=json.dumps(payload.criteria_config),
            points_reward=payload.points_reward,
            is_active=payload.is_active,
        )
        self.db.add(ach)
        self.db.flush()
        self.db.add(
            ContentAuditLog(
                resource_type="achievement",
                resource_id=ach.id,
                action="achievement_created",
                actor_id=actor.id,
                details=f"Created achievement '{ach.name}' ({ach.points_reward} pts)",
            )
        )
        self.db.commit()
        return self._serialize_achievement(ach, None)

    def update_achievement(
        self, achievement_id: uuid.UUID, payload: AchievementUpdateRequest, actor: User
    ) -> AchievementResponse:
        ach = self.repo.get_achievement(achievement_id)
        if ach is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Achievement not found."
            )
        if payload.name is not None:
            ach.name = payload.name.strip()
        if payload.description is not None:
            ach.description = payload.description.strip()
        if payload.icon is not None:
            ach.icon = payload.icon.strip()
        if payload.category is not None:
            ach.category = payload.category
        if payload.criteria_type is not None:
            ach.criteria_type = payload.criteria_type
        if payload.criteria_config is not None:
            ach.criteria_config = json.dumps(payload.criteria_config)
        if payload.points_reward is not None:
            ach.points_reward = payload.points_reward
        if payload.is_active is not None:
            ach.is_active = payload.is_active
        self.db.add(
            ContentAuditLog(
                resource_type="achievement",
                resource_id=ach.id,
                action="achievement_updated",
                actor_id=actor.id,
                details=f"Updated achievement '{ach.name}' (active={ach.is_active})",
            )
        )
        self.db.commit()
        return self._serialize_achievement(ach, None)

    def list_transactions_admin(
        self, *, student_id: uuid.UUID | None = None, limit: int = 100
    ) -> list[PointsTransactionResponse]:
        txs = self.repo.list_all_transactions(student_id=student_id, limit=limit)
        rev_ids = self.repo.get_reversed_transaction_ids([t.id for t in txs])
        return [self._serialize_tx(t, t.id in rev_ids) for t in txs]

    def reverse_transaction(
        self, tx_id: uuid.UUID, payload: ReverseTransactionRequest, actor: User
    ) -> PointsTransactionResponse:
        tx = self.repo.get_transaction(tx_id)
        if tx is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Points transaction not found."
            )
        if tx.transaction_type == PointsTransactionType.ADMIN_REVERSAL or tx.points <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only positive award transactions can be reversed.",
            )
        if self.repo.get_reversal_for_transaction(tx.id) is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This transaction has already been reversed.",
            )

        reversal = PointsTransaction(
            student_id=tx.student_id,
            points=-abs(tx.points),
            transaction_type=PointsTransactionType.ADMIN_REVERSAL,
            source_type="admin_reversal",
            source_id=str(tx.id),
            idempotency_key=f"reversal:{tx.id}",
            description=f"Reversal of '{tx.description}'",
            reversed_transaction_id=tx.id,
            actor_id=actor.id,
            audit_reason=payload.reason.strip(),
        )
        self.db.add(reversal)
        self.db.flush()
        self.db.add(
            ContentAuditLog(
                resource_type="points_transaction",
                resource_id=tx.id,
                action="points_transaction_reversed",
                actor_id=actor.id,
                details=f"Reversed {tx.points} pts: {payload.reason.strip()[:300]}",
            )
        )
        self.db.commit()
        loaded = self.repo.get_transaction(reversal.id)
        assert loaded is not None
        return self._serialize_tx(loaded, False)

    def get_leaderboard_settings(self) -> AdminLeaderboardSettingsSchema:
        row = self.repo.get_setting("leaderboard_settings")
        if row is None:
            return AdminLeaderboardSettingsSchema()
        try:
            return AdminLeaderboardSettingsSchema.model_validate(json.loads(row.value_json))
        except Exception:
            return AdminLeaderboardSettingsSchema()

    def update_leaderboard_settings(
        self, payload: AdminLeaderboardSettingsSchema, actor: User
    ) -> AdminLeaderboardSettingsSchema:
        row = self.repo.get_setting("leaderboard_settings")
        encoded = payload.model_dump_json()
        if row is None:
            row = PlatformGamificationSetting(
                setting_key="leaderboard_settings",
                value_json=encoded,
                updated_by=actor.id,
            )
            self.db.add(row)
        else:
            row.value_json = encoded
            row.updated_by = actor.id
        self.db.flush()
        self.db.add(
            ContentAuditLog(
                resource_type="gamification_settings",
                resource_id=row.id,
                action="leaderboard_settings_updated",
                actor_id=actor.id,
                details=encoded[:400],
            )
        )
        self.db.commit()
        return payload

    def get_admin_overview(self) -> AdminGamificationOverviewResponse:
        awarded = int(
            self.db.scalar(
                select(func.coalesce(func.sum(PointsTransaction.points), 0)).where(
                    PointsTransaction.points > 0
                )
            )
            or 0
        )
        reversed_pts = abs(
            int(
                self.db.scalar(
                    select(func.coalesce(func.sum(PointsTransaction.points), 0)).where(
                        PointsTransaction.points < 0
                    )
                )
                or 0
            )
        )
        active_rules = int(
            self.db.scalar(
                select(func.count(GamificationRule.id)).where(GamificationRule.is_active.is_(True))
            )
            or 0
        )
        active_achs = int(
            self.db.scalar(
                select(func.count(Achievement.id)).where(Achievement.is_active.is_(True))
            )
            or 0
        )
        total_unlocks = int(self.db.scalar(select(func.count(StudentAchievement.id))) or 0)
        pub_acts = int(
            self.db.scalar(
                select(func.count(FunLearningActivity.id)).where(
                    FunLearningActivity.status == FunActivityStatus.PUBLISHED
                )
            )
            or 0
        )
        pub_decks = int(
            self.db.scalar(
                select(func.count(FlashcardDeck.id)).where(
                    FlashcardDeck.status == FlashcardStatus.PUBLISHED
                )
            )
            or 0
        )
        pending_ai_decks = int(
            self.db.scalar(
                select(func.count(FlashcardDeck.id)).where(
                    FlashcardDeck.status == FlashcardStatus.PENDING_REVIEW
                )
            )
            or 0
        )
        return AdminGamificationOverviewResponse(
            total_points_awarded=awarded,
            total_points_reversed=reversed_pts,
            active_rules_count=active_rules,
            active_achievements_count=active_achs,
            total_unlocks=total_unlocks,
            published_activities_count=pub_acts,
            published_flashcard_decks_count=pub_decks,
            pending_ai_decks_count=pending_ai_decks,
            recent_transactions=self.list_transactions_admin(limit=15),
        )

    # ------------------------------------------------------------------
    # Serialization Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _serialize_achievement(
        ach: Achievement, unlock: StudentAchievement | None
    ) -> AchievementResponse:
        try:
            cfg = json.loads(ach.criteria_config or "{}")
        except Exception:
            cfg = {}
        return AchievementResponse(
            id=ach.id,
            code=ach.code,
            name=ach.name,
            description=ach.description,
            icon=ach.icon,
            category=ach.category,
            criteria_type=ach.criteria_type,
            criteria_config=cfg,
            points_reward=ach.points_reward,
            is_active=ach.is_active,
            unlocked=unlock is not None,
            unlocked_at=unlock.unlocked_at if unlock else None,
            points_awarded=unlock.points_awarded if unlock else None,
        )

    @staticmethod
    def _serialize_tx(
        tx: PointsTransaction, is_reversed: bool
    ) -> PointsTransactionResponse:
        stu_name = None
        if tx.student_profile and tx.student_profile.user:
            stu_name = tx.student_profile.user.full_name
        return PointsTransactionResponse(
            id=tx.id,
            student_id=tx.student_id,
            student_name=stu_name,
            points=tx.points,
            transaction_type=tx.transaction_type,
            source_type=tx.source_type,
            source_id=tx.source_id,
            description=tx.description,
            reversed_transaction_id=tx.reversed_transaction_id,
            is_reversed=is_reversed,
            audit_reason=tx.audit_reason,
            created_at=tx.created_at,
        )
