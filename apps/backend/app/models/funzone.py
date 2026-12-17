from __future__ import annotations

from datetime import datetime
import enum
from typing import TYPE_CHECKING
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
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


class FunZoneCategory(str, enum.Enum):
    BRAIN_GAMES = "brain_games"
    SUBJECT_CHALLENGES = "subject_challenges"
    STUDY_GAMES = "study_games"
    ADVENTURE_ZONE = "adventure_zone"
    SCIENCE_ZONE = "science_zone"


class FunZoneSessionStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"
    PAUSED = "paused"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class FunZonePackVerificationStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    VERIFIED = "verified"
    ARCHIVED = "archived"


class FunZoneActivity(Base):
    """Catalogue record for each of the 8 core FunZone activities with bilingual metadata."""

    __tablename__ = "funzone_activities"
    __table_args__ = (
        Index("ix_funzone_activities_cat_order", "category", "display_order"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    category: Mapped[FunZoneCategory] = mapped_column(
        _enum_col(FunZoneCategory, "funzone_category"),
        nullable=False,
        index=True,
    )
    title_en: Mapped[str] = mapped_column(String(160), nullable=False)
    title_ur: Mapped[str] = mapped_column(String(200), nullable=False)
    description_en: Mapped[str] = mapped_column(Text, nullable=False)
    description_ur: Mapped[str] = mapped_column(Text, nullable=False)
    instructions_en: Mapped[str] = mapped_column(Text, nullable=False)
    instructions_ur: Mapped[str] = mapped_column(Text, nullable=False)
    icon: Mapped[str] = mapped_column(String(60), default="gamepad", nullable=False)
    accent_color: Mapped[str] = mapped_column(String(40), default="blue", nullable=False)
    default_difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    supports_timer: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    supports_textbook_scope: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    supported_languages_json: Mapped[str] = mapped_column(
        Text, default='["english","urdu"]', nullable=False
    )
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )


class FunZoneContentPack(Base):
    """Admin-verified bilingual content packs for FunZone activities (pairs, puzzles, word hunts, diagrams, missions, labs)."""

    __tablename__ = "funzone_content_packs"
    __table_args__ = (
        Index("ix_fz_packs_activity_pub", "activity_slug", "is_published", "verification_status"),
        Index("ix_fz_packs_scope", "class_id", "subject_id", "book_id", "chapter_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    activity_slug: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    title_en: Mapped[str] = mapped_column(String(220), nullable=False)
    title_ur: Mapped[str] = mapped_column(String(240), nullable=False)
    description_en: Mapped[str | None] = mapped_column(Text, nullable=True)
    description_ur: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False, index=True)
    is_general_brain_game: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Academic provenance (nullable only for explicitly labeled general brain games)
    board_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="SET NULL"), nullable=True
    )
    class_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="SET NULL"), nullable=True
    )
    subject_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True
    )
    book_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("books.id", ondelete="SET NULL"), nullable=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True
    )
    source_reference: Mapped[str | None] = mapped_column(String(260), nullable=True)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    asset_url: Mapped[str | None] = mapped_column(String(300), nullable=True)

    # Structured bilingual gameplay content JSON
    content_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)

    # Verification & publishing workflow
    verification_status: Mapped[FunZonePackVerificationStatus] = mapped_column(
        _enum_col(FunZonePackVerificationStatus, "funzone_pack_verification_status"),
        default=FunZonePackVerificationStatus.DRAFT,
        nullable=False,
        index=True,
    )
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    board: Mapped[EducationBoard | None] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass | None] = relationship("AcademicClass")
    subject: Mapped[Subject | None] = relationship("Subject")
    book: Mapped[Book | None] = relationship("Book")
    chapter: Mapped[Chapter | None] = relationship("Chapter")


class FunZoneGameSession(Base):
    """Shared server-authoritative game session for all 8 FunZone activities."""

    __tablename__ = "funzone_game_sessions"
    __table_args__ = (
        CheckConstraint("score >= 0", name="fz_sessions_score_non_negative"),
        CheckConstraint("max_score >= 0", name="fz_sessions_max_score_non_negative"),
        CheckConstraint("stars_earned >= 0 AND stars_earned <= 3", name="fz_sessions_stars_range"),
        Index("ix_fz_sessions_student_started", "student_id", "started_at"),
        Index("ix_fz_sessions_student_activity", "student_id", "activity_slug", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    activity_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("funzone_activities.id", ondelete="SET NULL"), nullable=True
    )
    activity_slug: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    content_pack_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("funzone_content_packs.id", ondelete="SET NULL"), nullable=True
    )

    # Academic & language context
    board_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="SET NULL"), nullable=True
    )
    class_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="SET NULL"), nullable=True
    )
    subject_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True
    )
    book_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("books.id", ondelete="SET NULL"), nullable=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True
    )

    student_medium: Mapped[str] = mapped_column(String(20), default="english", nullable=False)
    interface_language: Mapped[str] = mapped_column(String(20), default="english", nullable=False)
    content_language: Mapped[str] = mapped_column(String(20), default="english", nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)

    # Timing & status
    is_timed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    time_limit_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    time_taken_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[FunZoneSessionStatus] = mapped_column(
        _enum_col(FunZoneSessionStatus, "funzone_session_status"),
        default=FunZoneSessionStatus.IN_PROGRESS,
        nullable=False,
        index=True,
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Authoritative server-calculated metrics
    score: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_score: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    accuracy: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    stars_earned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    points_awarded: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    hints_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    max_hints: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    current_stage: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_stages: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    reward_claimed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # Server-private key/payload and resumable progress snapshot
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    progress_state_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    summary_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    activity: Mapped[FunZoneActivity | None] = relationship("FunZoneActivity")
    content_pack: Mapped[FunZoneContentPack | None] = relationship("FunZoneContentPack")
    subject: Mapped[Subject | None] = relationship("Subject")
    book: Mapped[Book | None] = relationship("Book")
    chapter: Mapped[Chapter | None] = relationship("Chapter")
    events: Mapped[list[FunZoneSessionEvent]] = relationship(
        "FunZoneSessionEvent",
        back_populates="session",
        cascade="all, delete-orphan",
        order_by="FunZoneSessionEvent.created_at.asc()",
    )


class FunZoneSessionEvent(Base):
    """Idempotent server-evaluated gameplay events (answers, hints, checkpoints, lab steps)."""

    __tablename__ = "funzone_session_events"
    __table_args__ = (
        UniqueConstraint("session_id", "event_key", name="uq_fz_session_event_key"),
        Index("ix_fz_events_session_created", "session_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    session_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("funzone_game_sessions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_key: Mapped[str] = mapped_column(String(120), nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    payload_json: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    points_delta: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    feedback_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    session: Mapped[FunZoneGameSession] = relationship("FunZoneGameSession", back_populates="events")
