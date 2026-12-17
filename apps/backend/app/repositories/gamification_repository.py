from __future__ import annotations

from datetime import date, datetime
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.gamification import (
    Achievement,
    Flashcard,
    FlashcardDeck,
    FlashcardStatus,
    FlashcardVisibility,
    FunActivityAttempt,
    FunActivityStatus,
    FunActivityType,
    FunAttemptStatus,
    FunLearningActivity,
    GamificationRule,
    LeaderboardPreference,
    LearningActivityEvent,
    PlatformGamificationSetting,
    PointsTransaction,
    RecommendationStatus,
    StudentAchievement,
    StudentFlashcardProgress,
    StudentRecommendation,
    StudentStreak,
)
from app.models.student import StudentProfile


class GamificationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Rules & Settings
    # ------------------------------------------------------------------

    def get_rule(self, rule_id: uuid.UUID) -> GamificationRule | None:
        return self.db.scalar(
            select(GamificationRule)
            .where(GamificationRule.id == rule_id)
            .execution_options(populate_existing=True)
        )

    def get_rule_by_activity_type(self, activity_type: str) -> GamificationRule | None:
        return self.db.scalar(
            select(GamificationRule).where(GamificationRule.activity_type == activity_type)
        )

    def list_rules(self, *, active_only: bool = False) -> list[GamificationRule]:
        stmt = select(GamificationRule)
        if active_only:
            stmt = stmt.where(GamificationRule.is_active.is_(True))
        return list(self.db.scalars(stmt.order_by(GamificationRule.activity_type.asc())).all())

    def get_setting(self, key: str) -> PlatformGamificationSetting | None:
        return self.db.scalar(
            select(PlatformGamificationSetting).where(
                PlatformGamificationSetting.setting_key == key
            )
        )

    # ------------------------------------------------------------------
    # Points Transaction Ledger
    # ------------------------------------------------------------------

    def get_transaction(self, tx_id: uuid.UUID) -> PointsTransaction | None:
        return self.db.scalar(
            select(PointsTransaction)
            .options(
                selectinload(PointsTransaction.student_profile).selectinload(StudentProfile.user)
            )
            .where(PointsTransaction.id == tx_id)
            .execution_options(populate_existing=True)
        )

    def get_transaction_by_idempotency_key(self, key: str) -> PointsTransaction | None:
        return self.db.scalar(
            select(PointsTransaction).where(PointsTransaction.idempotency_key == key)
        )

    def get_reversal_for_transaction(self, tx_id: uuid.UUID) -> PointsTransaction | None:
        return self.db.scalar(
            select(PointsTransaction).where(
                PointsTransaction.reversed_transaction_id == tx_id
            )
        )

    def sum_student_points(
        self,
        student_id: uuid.UUID,
        *,
        since_utc: datetime | None = None,
    ) -> int:
        stmt = select(func.coalesce(func.sum(PointsTransaction.points), 0)).where(
            PointsTransaction.student_id == student_id
        )
        if since_utc is not None:
            stmt = stmt.where(PointsTransaction.created_at >= since_utc)
        return int(self.db.scalar(stmt) or 0)

    def count_student_transactions_for_source_since(
        self,
        *,
        student_id: uuid.UUID,
        source_type: str,
        since_utc: datetime,
    ) -> int:
        return int(
            self.db.scalar(
                select(func.count(PointsTransaction.id)).where(
                    PointsTransaction.student_id == student_id,
                    PointsTransaction.source_type == source_type,
                    PointsTransaction.points > 0,
                    PointsTransaction.created_at >= since_utc,
                )
            )
            or 0
        )

    def list_student_transactions(
        self, student_id: uuid.UUID, *, limit: int = 50
    ) -> list[PointsTransaction]:
        return list(
            self.db.scalars(
                select(PointsTransaction)
                .where(PointsTransaction.student_id == student_id)
                .order_by(PointsTransaction.created_at.desc())
                .limit(limit)
            ).all()
        )

    def list_all_transactions(
        self,
        *,
        student_id: uuid.UUID | None = None,
        limit: int = 100,
    ) -> list[PointsTransaction]:
        stmt = select(PointsTransaction).options(
            selectinload(PointsTransaction.student_profile).selectinload(StudentProfile.user)
        )
        if student_id is not None:
            stmt = stmt.where(PointsTransaction.student_id == student_id)
        return list(
            self.db.scalars(
                stmt.order_by(PointsTransaction.created_at.desc()).limit(limit)
            ).all()
        )

    def get_reversed_transaction_ids(self, tx_ids: list[uuid.UUID]) -> set[uuid.UUID]:
        if not tx_ids:
            return set()
        rows = self.db.scalars(
            select(PointsTransaction.reversed_transaction_id).where(
                PointsTransaction.reversed_transaction_id.in_(tx_ids)
            )
        ).all()
        return {r for r in rows if r is not None}

    # ------------------------------------------------------------------
    # Achievements
    # ------------------------------------------------------------------

    def get_achievement(self, achievement_id: uuid.UUID) -> Achievement | None:
        return self.db.scalar(
            select(Achievement)
            .where(Achievement.id == achievement_id)
            .execution_options(populate_existing=True)
        )

    def get_achievement_by_code(self, code: str) -> Achievement | None:
        return self.db.scalar(select(Achievement).where(Achievement.code == code))

    def list_achievements(self, *, active_only: bool = False) -> list[Achievement]:
        stmt = select(Achievement)
        if active_only:
            stmt = stmt.where(Achievement.is_active.is_(True))
        return list(
            self.db.scalars(
                stmt.order_by(Achievement.category.asc(), Achievement.points_reward.asc())
            ).all()
        )

    def list_student_achievements(self, student_id: uuid.UUID) -> list[StudentAchievement]:
        return list(
            self.db.scalars(
                select(StudentAchievement)
                .options(selectinload(StudentAchievement.achievement))
                .where(StudentAchievement.student_id == student_id)
                .order_by(StudentAchievement.unlocked_at.desc())
                .execution_options(populate_existing=True)
            ).all()
        )

    # ------------------------------------------------------------------
    # Streaks & Learning Events
    # ------------------------------------------------------------------

    def get_streak(self, student_id: uuid.UUID) -> StudentStreak | None:
        return self.db.scalar(
            select(StudentStreak)
            .where(StudentStreak.student_id == student_id)
            .execution_options(populate_existing=True)
        )

    def get_learning_event(
        self, student_id: uuid.UUID, activity_type: str, source_id: str
    ) -> LearningActivityEvent | None:
        return self.db.scalar(
            select(LearningActivityEvent).where(
                LearningActivityEvent.student_id == student_id,
                LearningActivityEvent.activity_type == activity_type,
                LearningActivityEvent.source_id == source_id,
            )
        )

    def list_distinct_activity_dates(self, student_id: uuid.UUID) -> list[date]:
        rows = self.db.scalars(
            select(LearningActivityEvent.activity_date)
            .where(LearningActivityEvent.student_id == student_id)
            .distinct()
            .order_by(LearningActivityEvent.activity_date.asc())
        ).all()
        return list(rows)

    def count_events_by_date(
        self, student_id: uuid.UUID, start_date: date, end_date: date
    ) -> dict[date, int]:
        rows = self.db.execute(
            select(
                LearningActivityEvent.activity_date,
                func.count(LearningActivityEvent.id),
            )
            .where(
                LearningActivityEvent.student_id == student_id,
                LearningActivityEvent.activity_date >= start_date,
                LearningActivityEvent.activity_date <= end_date,
            )
            .group_by(LearningActivityEvent.activity_date)
        ).all()
        return {row[0]: int(row[1]) for row in rows}

    # ------------------------------------------------------------------
    # Fun Learning Activities
    # ------------------------------------------------------------------

    def get_activity(self, activity_id: uuid.UUID) -> FunLearningActivity | None:
        return self.db.scalar(
            select(FunLearningActivity)
            .options(
                selectinload(FunLearningActivity.subject),
                selectinload(FunLearningActivity.academic_class),
                selectinload(FunLearningActivity.topic),
            )
            .where(FunLearningActivity.id == activity_id)
            .execution_options(populate_existing=True)
        )

    def list_activities(
        self,
        *,
        subject_id: uuid.UUID | None = None,
        subject_ids: list[uuid.UUID] | None = None,
        class_id: uuid.UUID | None = None,
        activity_type: FunActivityType | None = None,
        difficulty: str | None = None,
        status: FunActivityStatus | None = None,
    ) -> list[FunLearningActivity]:
        stmt = select(FunLearningActivity).options(
            selectinload(FunLearningActivity.subject),
            selectinload(FunLearningActivity.academic_class),
            selectinload(FunLearningActivity.topic),
        )
        if subject_id is not None:
            stmt = stmt.where(FunLearningActivity.subject_id == subject_id)
        elif subject_ids is not None:
            stmt = stmt.where(FunLearningActivity.subject_id.in_(subject_ids))
        if class_id is not None:
            stmt = stmt.where(
                or_(
                    FunLearningActivity.class_id.is_(None),
                    FunLearningActivity.class_id == class_id,
                )
            )
        if activity_type is not None:
            stmt = stmt.where(FunLearningActivity.activity_type == activity_type)
        if difficulty is not None:
            stmt = stmt.where(FunLearningActivity.difficulty == difficulty)
        if status is not None:
            stmt = stmt.where(FunLearningActivity.status == status)
        return list(
            self.db.scalars(
                stmt.order_by(FunLearningActivity.created_at.desc())
            ).all()
        )

    def get_fun_attempt(
        self, attempt_id: uuid.UUID, *, student_id: uuid.UUID | None = None
    ) -> FunActivityAttempt | None:
        stmt = (
            select(FunActivityAttempt)
            .options(
                selectinload(FunActivityAttempt.subject),
                selectinload(FunActivityAttempt.activity),
            )
            .where(FunActivityAttempt.id == attempt_id)
            .execution_options(populate_existing=True)
        )
        if student_id is not None:
            stmt = stmt.where(FunActivityAttempt.student_id == student_id)
        return self.db.scalar(stmt)

    def get_latest_in_progress_fun_attempt(
        self, student_id: uuid.UUID, activity_id: uuid.UUID
    ) -> FunActivityAttempt | None:
        return self.db.scalar(
            select(FunActivityAttempt)
            .options(selectinload(FunActivityAttempt.subject))
            .where(
                FunActivityAttempt.student_id == student_id,
                FunActivityAttempt.activity_id == activity_id,
                FunActivityAttempt.status == FunAttemptStatus.IN_PROGRESS,
            )
            .order_by(FunActivityAttempt.started_at.desc())
            .limit(1)
        )

    def list_fun_attempts(
        self, student_id: uuid.UUID, *, limit: int = 50
    ) -> list[FunActivityAttempt]:
        return list(
            self.db.scalars(
                select(FunActivityAttempt)
                .options(selectinload(FunActivityAttempt.subject))
                .where(FunActivityAttempt.student_id == student_id)
                .order_by(FunActivityAttempt.started_at.desc())
                .limit(limit)
            ).all()
        )

    def has_completed_daily_challenge(self, student_id: uuid.UUID, target_date: date) -> bool:
        cnt = self.db.scalar(
            select(func.count(FunActivityAttempt.id)).where(
                FunActivityAttempt.student_id == student_id,
                FunActivityAttempt.activity_type == FunActivityType.DAILY_CHALLENGE,
                FunActivityAttempt.challenge_date == target_date,
                FunActivityAttempt.status == FunAttemptStatus.COMPLETED,
            )
        )
        return int(cnt or 0) > 0

    # ------------------------------------------------------------------
    # Flashcard Decks, Cards & Progress
    # ------------------------------------------------------------------

    def get_deck(self, deck_id: uuid.UUID) -> FlashcardDeck | None:
        return self.db.scalar(
            select(FlashcardDeck)
            .options(
                selectinload(FlashcardDeck.academic_class),
                selectinload(FlashcardDeck.subject),
                selectinload(FlashcardDeck.chapter),
                selectinload(FlashcardDeck.topic),
                selectinload(FlashcardDeck.cards),
            )
            .where(FlashcardDeck.id == deck_id)
            .execution_options(populate_existing=True)
        )

    def list_student_accessible_decks(
        self,
        *,
        student_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_ids: list[uuid.UUID],
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        topic_id: uuid.UUID | None = None,
    ) -> list[FlashcardDeck]:
        stmt = (
            select(FlashcardDeck)
            .options(
                selectinload(FlashcardDeck.academic_class),
                selectinload(FlashcardDeck.subject),
                selectinload(FlashcardDeck.chapter),
                selectinload(FlashcardDeck.topic),
                selectinload(FlashcardDeck.cards),
            )
            .where(
                FlashcardDeck.class_id == class_id,
                or_(
                    (FlashcardDeck.visibility == FlashcardVisibility.SHARED)
                    & (FlashcardDeck.status == FlashcardStatus.PUBLISHED),
                    (FlashcardDeck.visibility == FlashcardVisibility.PERSONAL)
                    & (FlashcardDeck.owner_student_id == student_id)
                    & (FlashcardDeck.status != FlashcardStatus.ARCHIVED),
                ),
            )
        )
        if subject_id is not None:
            stmt = stmt.where(FlashcardDeck.subject_id == subject_id)
        elif subject_ids:
            stmt = stmt.where(FlashcardDeck.subject_id.in_(subject_ids))
        if chapter_id is not None:
            stmt = stmt.where(FlashcardDeck.chapter_id == chapter_id)
        if topic_id is not None:
            stmt = stmt.where(FlashcardDeck.topic_id == topic_id)
        return list(
            self.db.scalars(stmt.order_by(FlashcardDeck.created_at.desc())).all()
        )

    def list_admin_decks(
        self,
        *,
        status: FlashcardStatus | None = None,
        subject_id: uuid.UUID | None = None,
    ) -> list[FlashcardDeck]:
        stmt = select(FlashcardDeck).options(
            selectinload(FlashcardDeck.academic_class),
            selectinload(FlashcardDeck.subject),
            selectinload(FlashcardDeck.chapter),
            selectinload(FlashcardDeck.topic),
            selectinload(FlashcardDeck.cards),
        )
        if status is not None:
            stmt = stmt.where(FlashcardDeck.status == status)
        if subject_id is not None:
            stmt = stmt.where(FlashcardDeck.subject_id == subject_id)
        return list(
            self.db.scalars(stmt.order_by(FlashcardDeck.created_at.desc())).all()
        )

    def get_flashcard(self, flashcard_id: uuid.UUID) -> Flashcard | None:
        return self.db.scalar(
            select(Flashcard)
            .options(selectinload(Flashcard.deck))
            .where(Flashcard.id == flashcard_id)
            .execution_options(populate_existing=True)
        )

    def get_flashcard_progress(
        self, student_id: uuid.UUID, flashcard_id: uuid.UUID
    ) -> StudentFlashcardProgress | None:
        return self.db.scalar(
            select(StudentFlashcardProgress)
            .where(
                StudentFlashcardProgress.student_id == student_id,
                StudentFlashcardProgress.flashcard_id == flashcard_id,
            )
            .execution_options(populate_existing=True)
        )

    def list_student_flashcard_progress(
        self, student_id: uuid.UUID
    ) -> list[StudentFlashcardProgress]:
        return list(
            self.db.scalars(
                select(StudentFlashcardProgress)
                .options(selectinload(StudentFlashcardProgress.flashcard))
                .where(StudentFlashcardProgress.student_id == student_id)
            ).all()
        )

    # ------------------------------------------------------------------
    # Leaderboard Preferences & Recommendations
    # ------------------------------------------------------------------

    def get_leaderboard_pref(self, student_id: uuid.UUID) -> LeaderboardPreference | None:
        return self.db.scalar(
            select(LeaderboardPreference).where(
                LeaderboardPreference.student_id == student_id
            )
        )

    def list_student_recommendations(
        self,
        student_id: uuid.UUID,
        *,
        status: RecommendationStatus | None = None,
    ) -> list[StudentRecommendation]:
        stmt = (
            select(StudentRecommendation)
            .options(
                selectinload(StudentRecommendation.subject),
                selectinload(StudentRecommendation.chapter),
                selectinload(StudentRecommendation.topic),
            )
            .where(StudentRecommendation.student_id == student_id)
        )
        if status is not None:
            stmt = stmt.where(StudentRecommendation.status == status)
        return list(
            self.db.scalars(
                stmt.order_by(StudentRecommendation.created_at.desc())
            ).all()
        )

    def get_recommendation(
        self, rec_id: uuid.UUID, *, student_id: uuid.UUID
    ) -> StudentRecommendation | None:
        return self.db.scalar(
            select(StudentRecommendation)
            .options(
                selectinload(StudentRecommendation.subject),
                selectinload(StudentRecommendation.chapter),
                selectinload(StudentRecommendation.topic),
            )
            .where(
                StudentRecommendation.id == rec_id,
                StudentRecommendation.student_id == student_id,
            )
            .execution_options(populate_existing=True)
        )
