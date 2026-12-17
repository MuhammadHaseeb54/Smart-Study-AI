from __future__ import annotations

from datetime import date, datetime
import enum
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utc_now

if TYPE_CHECKING:
    from app.models.academic import AcademicClass, EducationBoard, Subject
    from app.models.assessment import Topic
    from app.models.content import Book, Chapter
    from app.models.student import StudentProfile
    from app.models.user import User


def _enum_col(enum_cls: type[enum.Enum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        values_callable=lambda cls: [member.value for member in cls],
    )


class PointsTransactionType(str, enum.Enum):
    AWARD = "award"
    ACHIEVEMENT_BONUS = "achievement_bonus"
    STREAK_BONUS = "streak_bonus"
    ADMIN_REVERSAL = "admin_reversal"


class AchievementCategory(str, enum.Enum):
    STUDY = "study"
    QUIZ = "quiz"
    FLASHCARD = "flashcard"
    CONSISTENCY = "consistency"
    LEARNING = "learning"


class AchievementCriteriaType(str, enum.Enum):
    STUDY_SESSIONS_COUNT = "study_sessions_count"
    QUIZZES_COMPLETED = "quizzes_completed"
    QUIZ_PERFECT_SCORE = "quiz_perfect_score"
    FLASHCARDS_REVIEWED = "flashcards_reviewed"
    STREAK_DAYS = "streak_days"
    DAILY_CHALLENGES_COMPLETED = "daily_challenges_completed"
    FUN_ACTIVITIES_COMPLETED = "fun_activities_completed"
    SUBJECT_MASTERY = "subject_mastery"


class FunActivityType(str, enum.Enum):
    QUICK_QUIZ = "quick_quiz"
    WORD_CHALLENGE = "word_challenge"
    MATCH_FOLLOWING = "match_following"
    TRUE_FALSE = "true_false"
    FORMULA_CHALLENGE = "formula_challenge"
    DAILY_CHALLENGE = "daily_challenge"


class FunActivityStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class FunAttemptStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class FlashcardVisibility(str, enum.Enum):
    SHARED = "shared"
    PERSONAL = "personal"


class FlashcardSourceType(str, enum.Enum):
    ADMIN_CREATED = "admin_created"
    AI_GENERATED = "ai_generated"
    STUDENT_CREATED = "student_created"


class FlashcardStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class FlashcardRating(str, enum.Enum):
    AGAIN = "again"
    DIFFICULT = "difficult"
    GOOD = "good"
    EASY = "easy"


class FlashcardMasteryStatus(str, enum.Enum):
    NEW = "new"
    LEARNING = "learning"
    REVIEWING = "reviewing"
    MASTERED = "mastered"


class RecommendationType(str, enum.Enum):
    WEAK_TOPIC = "weak_topic"
    REVISION = "revision"
    PRACTICE = "practice"
    STUDY_PLAN = "study_plan"
    STRENGTH = "strength"


class RecommendationPriority(str, enum.Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RecommendationStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    DISMISSED = "dismissed"


# ---------------------------------------------------------------------------
# Gamification Rules & Points Transaction Ledger
# ---------------------------------------------------------------------------


class GamificationRule(Base):
    __tablename__ = "gamification_rules"
    __table_args__ = (
        CheckConstraint("points >= 0", name="gamification_rules_points_non_negative"),
        CheckConstraint(
            "daily_limit IS NULL OR daily_limit > 0",
            name="gamification_rules_daily_limit_positive",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    activity_type: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    points: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    daily_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class PointsTransaction(Base):
    __tablename__ = "points_transactions"
    __table_args__ = (
        Index("ix_points_tx_student_created", "student_id", "created_at"),
        Index("ix_points_tx_source", "source_type", "source_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    points: Mapped[int] = mapped_column(Integer, nullable=False)
    transaction_type: Mapped[PointsTransactionType] = mapped_column(
        _enum_col(PointsTransactionType, "points_transaction_type"),
        default=PointsTransactionType.AWARD,
        nullable=False,
        index=True,
    )
    source_type: Mapped[str] = mapped_column(String(80), nullable=False)
    source_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(200), unique=True, nullable=True)
    description: Mapped[str] = mapped_column(String(300), nullable=False)
    reversed_transaction_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid,
        ForeignKey("points_transactions.id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
    )
    actor_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    audit_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    actor: Mapped[User | None] = relationship("User")


# ---------------------------------------------------------------------------
# Achievements & Badges
# ---------------------------------------------------------------------------


class Achievement(Base):
    __tablename__ = "achievements"
    __table_args__ = (
        CheckConstraint("points_reward >= 0", name="achievements_points_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    icon: Mapped[str] = mapped_column(String(60), default="award", nullable=False)
    category: Mapped[AchievementCategory] = mapped_column(
        _enum_col(AchievementCategory, "achievement_category"),
        default=AchievementCategory.LEARNING,
        nullable=False,
        index=True,
    )
    criteria_type: Mapped[AchievementCriteriaType] = mapped_column(
        _enum_col(AchievementCriteriaType, "achievement_criteria_type"),
        nullable=False,
        index=True,
    )
    criteria_config: Mapped[str] = mapped_column(Text, default='{"threshold": 1}', nullable=False)
    points_reward: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class StudentAchievement(Base):
    __tablename__ = "student_achievements"
    __table_args__ = (
        UniqueConstraint("student_id", "achievement_id", name="uq_student_achievement"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    achievement_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("achievements.id", ondelete="CASCADE"), nullable=False, index=True
    )
    unlocked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    points_awarded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    achievement: Mapped[Achievement] = relationship("Achievement")


# ---------------------------------------------------------------------------
# Learning Activity Events & Timezone-Aware Streaks
# ---------------------------------------------------------------------------


class LearningActivityEvent(Base):
    __tablename__ = "learning_activity_events"
    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "activity_type",
            "source_id",
            name="uq_learning_event_student_source",
        ),
        Index("ix_learning_events_student_date", "student_id", "activity_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    activity_type: Mapped[str] = mapped_column(String(80), nullable=False, index=True)
    source_id: Mapped[str] = mapped_column(String(140), nullable=False)
    activity_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")


class StudentStreak(Base):
    __tablename__ = "student_streaks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    current_streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    longest_streak: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_active_days: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_activity_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Karachi", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")


# ---------------------------------------------------------------------------
# Fun Learning Activities & Attempts
# ---------------------------------------------------------------------------


class FunLearningActivity(Base):
    __tablename__ = "fun_learning_activities"
    __table_args__ = (
        Index("ix_fun_activities_filter", "subject_id", "activity_type", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    activity_type: Mapped[FunActivityType] = mapped_column(
        _enum_col(FunActivityType, "fun_activity_type"),
        nullable=False,
        index=True,
    )
    board_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="SET NULL"), nullable=True
    )
    class_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True
    )
    topic_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    items_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), default="admin_created", nullable=False)
    status: Mapped[FunActivityStatus] = mapped_column(
        _enum_col(FunActivityStatus, "fun_activity_status"),
        default=FunActivityStatus.DRAFT,
        nullable=False,
        index=True,
    )
    is_daily_challenge: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    challenge_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    board: Mapped[EducationBoard | None] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass | None] = relationship("AcademicClass")
    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter")
    topic: Mapped[Topic | None] = relationship("Topic")


class FunActivityAttempt(Base):
    __tablename__ = "fun_activity_attempts"
    __table_args__ = (
        Index("ix_fun_attempts_student_started", "student_id", "started_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    activity_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("fun_learning_activities.id", ondelete="SET NULL"), nullable=True, index=True
    )
    activity_type: Mapped[FunActivityType] = mapped_column(
        _enum_col(FunActivityType, "fun_attempt_activity_type"),
        nullable=False,
        index=True,
    )
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False
    )
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    challenge_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    items_snapshot_json: Mapped[str] = mapped_column(Text, default="[]", nullable=False)
    responses_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    total_items: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_items: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    score_percentage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    points_awarded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[FunAttemptStatus] = mapped_column(
        _enum_col(FunAttemptStatus, "fun_attempt_status"),
        default=FunAttemptStatus.IN_PROGRESS,
        nullable=False,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    activity: Mapped[FunLearningActivity | None] = relationship("FunLearningActivity")
    subject: Mapped[Subject] = relationship("Subject")


# ---------------------------------------------------------------------------
# Interactive Flashcards & Spaced Repetition
# ---------------------------------------------------------------------------


class FlashcardDeck(Base):
    __tablename__ = "flashcard_decks"
    __table_args__ = (
        Index("ix_flashcard_decks_filter", "class_id", "subject_id", "visibility", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    board_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="SET NULL"), nullable=True
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    topic_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    owner_student_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=True, index=True
    )
    visibility: Mapped[FlashcardVisibility] = mapped_column(
        _enum_col(FlashcardVisibility, "flashcard_visibility"),
        default=FlashcardVisibility.SHARED,
        nullable=False,
        index=True,
    )
    source_type: Mapped[FlashcardSourceType] = mapped_column(
        _enum_col(FlashcardSourceType, "flashcard_deck_source_type"),
        default=FlashcardSourceType.ADMIN_CREATED,
        nullable=False,
    )
    status: Mapped[FlashcardStatus] = mapped_column(
        _enum_col(FlashcardStatus, "flashcard_deck_status"),
        default=FlashcardStatus.DRAFT,
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    academic_class: Mapped[AcademicClass] = relationship("AcademicClass")
    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter")
    topic: Mapped[Topic | None] = relationship("Topic")
    cards: Mapped[list[Flashcard]] = relationship(
        "Flashcard",
        back_populates="deck",
        order_by="Flashcard.display_order.asc(), Flashcard.created_at.asc()",
        cascade="all, delete-orphan",
    )


class Flashcard(Base):
    __tablename__ = "flashcards"
    __table_args__ = (Index("ix_flashcards_deck_status", "deck_id", "status"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    deck_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("flashcard_decks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    source_reference: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_book_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("books.id", ondelete="SET NULL"), nullable=True
    )
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_type: Mapped[FlashcardSourceType] = mapped_column(
        _enum_col(FlashcardSourceType, "flashcard_source_type"),
        default=FlashcardSourceType.ADMIN_CREATED,
        nullable=False,
    )
    status: Mapped[FlashcardStatus] = mapped_column(
        _enum_col(FlashcardStatus, "flashcard_status"),
        default=FlashcardStatus.PUBLISHED,
        nullable=False,
        index=True,
    )
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    deck: Mapped[FlashcardDeck] = relationship("FlashcardDeck", back_populates="cards")
    source_book: Mapped[Book | None] = relationship("Book")


class StudentFlashcardProgress(Base):
    __tablename__ = "student_flashcard_progress"
    __table_args__ = (
        UniqueConstraint("student_id", "flashcard_id", name="uq_student_flashcard_progress"),
        Index("ix_student_flashcard_due", "student_id", "next_review_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    flashcard_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("flashcards.id", ondelete="CASCADE"), nullable=False, index=True
    )
    review_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    consecutive_good: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    difficulty_rating: Mapped[FlashcardRating | None] = mapped_column(
        _enum_col(FlashcardRating, "flashcard_rating"),
        nullable=True,
    )
    interval_days: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    next_review_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, index=True
    )
    mastery_status: Mapped[FlashcardMasteryStatus] = mapped_column(
        _enum_col(FlashcardMasteryStatus, "flashcard_mastery_status"),
        default=FlashcardMasteryStatus.NEW,
        nullable=False,
        index=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    flashcard: Mapped[Flashcard] = relationship("Flashcard")


# ---------------------------------------------------------------------------
# Personalized Learning Recommendations
# ---------------------------------------------------------------------------


class StudentRecommendation(Base):
    __tablename__ = "student_recommendations"
    __table_args__ = (
        Index("ix_student_recs_status", "student_id", "status", "priority"),
        Index("ix_student_recs_dedupe", "student_id", "dedupe_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    recommendation_type: Mapped[RecommendationType] = mapped_column(
        _enum_col(RecommendationType, "recommendation_type"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True
    )
    topic_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(String(280), nullable=False)
    priority: Mapped[RecommendationPriority] = mapped_column(
        _enum_col(RecommendationPriority, "recommendation_priority"),
        default=RecommendationPriority.MEDIUM,
        nullable=False,
    )
    suggested_action: Mapped[str] = mapped_column(String(240), nullable=False)
    related_resource_url: Mapped[str | None] = mapped_column(String(300), nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(180), nullable=False)
    status: Mapped[RecommendationStatus] = mapped_column(
        _enum_col(RecommendationStatus, "recommendation_status"),
        default=RecommendationStatus.PENDING,
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter")
    topic: Mapped[Topic | None] = relationship("Topic")


# ---------------------------------------------------------------------------
# Leaderboard Preferences & Platform Gamification Config
# ---------------------------------------------------------------------------


class LeaderboardPreference(Base):
    __tablename__ = "leaderboard_preferences"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    display_name: Mapped[str | None] = mapped_column(String(80), nullable=True)
    is_visible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")


class PlatformGamificationSetting(Base):
    __tablename__ = "platform_gamification_settings"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    setting_key: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    value_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
