from __future__ import annotations

from datetime import date, datetime, time
import enum
import uuid
from typing import TYPE_CHECKING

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
    Time,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utc_now

if TYPE_CHECKING:
    from app.models.academic import Subject
    from app.models.content import Chapter
    from app.models.student import StudentProfile


def _enum_col(enum_cls: type[enum.Enum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        values_callable=lambda cls: [member.value for member in cls],
    )


class RevisionFrequency(str, enum.Enum):
    SPACED_1_3_7 = "spaced_1_3_7"
    DAILY = "daily"
    EVERY_3_DAYS = "every_3_days"
    WEEKLY = "weekly"


class StudyPlanStatus(str, enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"


class StudyTaskType(str, enum.Enum):
    LEARNING = "learning"
    REVISION = "revision"
    PRACTICE = "practice"
    READING = "reading"


class StudyTaskStatus(str, enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    RESCHEDULED = "rescheduled"


class StudySessionStatus(str, enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    INTERRUPTED = "interrupted"


class ChapterProgressStatus(str, enum.Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class DailyGoalStatus(str, enum.Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    ACHIEVED = "achieved"
    MISSED = "missed"


class NotificationType(str, enum.Enum):
    UPCOMING_TASK = "upcoming_task"
    OVERDUE_TASK = "overdue_task"
    DAILY_GOAL = "daily_goal"
    REVISION_REMINDER = "revision_reminder"
    EXAM_APPROACHING = "exam_approaching"


class StudentStudyPreference(Base):
    __tablename__ = "student_study_preferences"
    __table_args__ = (
        CheckConstraint(
            "daily_target_minutes >= 15 AND daily_target_minutes <= 720",
            name="pref_daily_target_range",
        ),
        CheckConstraint(
            "preferred_session_minutes >= 15 AND preferred_session_minutes <= 180",
            name="pref_session_range",
        ),
        CheckConstraint(
            "break_duration_minutes >= 0 AND break_duration_minutes <= 60",
            name="pref_break_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("student_profiles.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    daily_target_minutes: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    preferred_start_time: Mapped[time] = mapped_column(Time, default=time(16, 0), nullable=False)
    preferred_end_time: Mapped[time] = mapped_column(Time, default=time(21, 0), nullable=False)
    preferred_session_minutes: Mapped[int] = mapped_column(Integer, default=45, nullable=False)
    break_duration_minutes: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    study_days: Mapped[str] = mapped_column(
        String(64), default="mon,tue,wed,thu,fri,sat", nullable=False
    )
    revision_frequency: Mapped[RevisionFrequency] = mapped_column(
        _enum_col(RevisionFrequency, "revision_frequency"),
        default=RevisionFrequency.SPACED_1_3_7,
        nullable=False,
    )
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Karachi", nullable=False)
    exam_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    min_streak_minutes: Mapped[int] = mapped_column(Integer, default=15, nullable=False)
    notifications_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    priority_subjects: Mapped[list[StudentPrioritySubject]] = relationship(
        "StudentPrioritySubject",
        back_populates="preferences",
        cascade="all, delete-orphan",
    )


class StudentPrioritySubject(Base):
    __tablename__ = "student_priority_subjects"
    __table_args__ = (
        UniqueConstraint("preferences_id", "subject_id", name="uq_pref_priority_subject"),
        CheckConstraint(
            "priority_level >= 1 AND priority_level <= 3", name="priority_level_range"
        ),
        CheckConstraint(
            "self_estimated_difficulty >= 1 AND self_estimated_difficulty <= 5",
            name="difficulty_range",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    preferences_id: Mapped[uuid.UUID] = mapped_column(
        Uuid,
        ForeignKey("student_study_preferences.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    priority_level: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    self_estimated_difficulty: Mapped[int] = mapped_column(Integer, default=3, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    preferences: Mapped[StudentStudyPreference] = relationship(
        "StudentStudyPreference", back_populates="priority_subjects"
    )
    subject: Mapped[Subject] = relationship("Subject")


class StudyPlan(Base):
    __tablename__ = "study_plans"
    __table_args__ = (
        Index("ix_study_plans_student_status", "student_id", "status"),
        CheckConstraint("end_date >= start_date", name="study_plans_date_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    end_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    exam_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    daily_target_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    preferred_session_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    break_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    generation_method: Mapped[str] = mapped_column(
        String(50), default="rule_based_v1", nullable=False
    )
    status: Mapped[StudyPlanStatus] = mapped_column(
        _enum_col(StudyPlanStatus, "study_plan_status"),
        default=StudyPlanStatus.ACTIVE,
        nullable=False,
        index=True,
    )
    feasibility_warning: Mapped[str | None] = mapped_column(Text, nullable=True)
    plan_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    tasks: Mapped[list[StudyPlanTask]] = relationship(
        "StudyPlanTask",
        back_populates="study_plan",
        order_by="StudyPlanTask.scheduled_date.asc(), StudyPlanTask.start_time.asc()",
        cascade="all, delete-orphan",
    )


class StudyPlanTask(Base):
    __tablename__ = "study_plan_tasks"
    __table_args__ = (
        Index("ix_study_tasks_student_date_status", "student_id", "scheduled_date", "status"),
        CheckConstraint(
            "estimated_duration_minutes > 0", name="study_tasks_estimated_positive"
        ),
        CheckConstraint(
            "actual_duration_minutes >= 0", name="study_tasks_actual_non_negative"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    study_plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("study_plans.id", ondelete="CASCADE"), nullable=False, index=True
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    task_title: Mapped[str] = mapped_column(String(255), nullable=False)
    task_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    task_type: Mapped[StudyTaskType] = mapped_column(
        _enum_col(StudyTaskType, "study_task_type"),
        default=StudyTaskType.LEARNING,
        nullable=False,
        index=True,
    )
    scheduled_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    end_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    estimated_duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    actual_duration_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    priority_score: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)
    priority_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[StudyTaskStatus] = mapped_column(
        _enum_col(StudyTaskStatus, "study_task_status"),
        default=StudyTaskStatus.PENDING,
        nullable=False,
        index=True,
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    study_plan: Mapped[StudyPlan] = relationship("StudyPlan", back_populates="tasks")
    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter")


class StudySession(Base):
    __tablename__ = "study_sessions"
    __table_args__ = (
        Index("ix_study_sessions_student_started", "student_id", "started_at"),
        CheckConstraint("duration_seconds >= 0", name="study_sessions_duration_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    study_plan_task_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("study_plan_tasks.id", ondelete="SET NULL"), nullable=True, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    last_resumed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    paused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    accumulated_active_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[StudySessionStatus] = mapped_column(
        _enum_col(StudySessionStatus, "study_session_status"),
        default=StudySessionStatus.ACTIVE,
        nullable=False,
        index=True,
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    study_plan_task: Mapped[StudyPlanTask | None] = relationship("StudyPlanTask")
    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter")


class StudentChapterProgress(Base):
    __tablename__ = "student_chapter_progress"
    __table_args__ = (
        UniqueConstraint("student_id", "chapter_id", name="uq_student_chapter_progress"),
        CheckConstraint(
            "completion_percentage >= 0 AND completion_percentage <= 100",
            name="chapter_progress_pct_range",
        ),
        CheckConstraint(
            "total_study_minutes >= 0", name="chapter_progress_minutes_non_negative"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chapter_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[ChapterProgressStatus] = mapped_column(
        _enum_col(ChapterProgressStatus, "chapter_progress_status"),
        default=ChapterProgressStatus.NOT_STARTED,
        nullable=False,
        index=True,
    )
    completion_percentage: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_study_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_manually: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    estimated_minutes_override: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_studied_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    chapter: Mapped[Chapter] = relationship("Chapter")


class StudentDailyGoal(Base):
    __tablename__ = "student_daily_goals"
    __table_args__ = (
        UniqueConstraint("student_id", "goal_date", name="uq_student_daily_goal_date"),
        Index("ix_daily_goals_student_date", "student_id", "goal_date"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    goal_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    target_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    completed_minutes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    target_tasks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_tasks: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[DailyGoalStatus] = mapped_column(
        _enum_col(DailyGoalStatus, "daily_goal_status"),
        default=DailyGoalStatus.NOT_STARTED,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")


class StudentNotification(Base):
    __tablename__ = "student_notifications"
    __table_args__ = (
        Index("ix_notifications_student_read", "student_id", "read_at"),
        Index("ix_notifications_student_dedupe", "student_id", "dedupe_key"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    notification_type: Mapped[NotificationType] = mapped_column(
        _enum_col(NotificationType, "notification_type"),
        nullable=False,
        index=True,
    )
    related_task_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("study_plan_tasks.id", ondelete="SET NULL"), nullable=True
    )
    dedupe_key: Mapped[str | None] = mapped_column(String(180), nullable=True)
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    related_task: Mapped[StudyPlanTask | None] = relationship("StudyPlanTask")
