"""Phase 3: Smart Study Planner, Sessions, Daily Goals, Progress & Notifications.

Revision ID: 0003_phase3_planner_progress
Revises: 0002_phase2_cms_library
Create Date: 2026-01-03 00:00:00+00:00
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0003_phase3_planner_progress"
down_revision: str | None = "0002_phase2_cms_library"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


REVISION_FREQ_ENUM = sa.Enum(
    "spaced_1_3_7", "daily", "every_3_days", "weekly", name="revision_frequency", native_enum=False
)
STUDY_PLAN_STATUS_ENUM = sa.Enum(
    "active", "paused", "completed", "archived", name="study_plan_status", native_enum=False
)
STUDY_TASK_TYPE_ENUM = sa.Enum(
    "learning", "revision", "practice", "reading", name="study_task_type", native_enum=False
)
STUDY_TASK_STATUS_ENUM = sa.Enum(
    "pending",
    "in_progress",
    "completed",
    "skipped",
    "rescheduled",
    name="study_task_status",
    native_enum=False,
)
STUDY_SESSION_STATUS_ENUM = sa.Enum(
    "active", "paused", "completed", "interrupted", name="study_session_status", native_enum=False
)
CHAPTER_PROGRESS_ENUM = sa.Enum(
    "not_started", "in_progress", "completed", name="chapter_progress_status", native_enum=False
)
DAILY_GOAL_STATUS_ENUM = sa.Enum(
    "not_started", "in_progress", "achieved", "missed", name="daily_goal_status", native_enum=False
)
NOTIFICATION_TYPE_ENUM = sa.Enum(
    "upcoming_task",
    "overdue_task",
    "daily_goal",
    "revision_reminder",
    "exam_approaching",
    name="notification_type",
    native_enum=False,
)


def upgrade() -> None:
    op.create_table(
        "student_study_preferences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("daily_target_minutes", sa.Integer(), nullable=False),
        sa.Column("preferred_start_time", sa.Time(), nullable=False),
        sa.Column("preferred_end_time", sa.Time(), nullable=False),
        sa.Column("preferred_session_minutes", sa.Integer(), nullable=False),
        sa.Column("break_duration_minutes", sa.Integer(), nullable=False),
        sa.Column("study_days", sa.String(length=64), nullable=False),
        sa.Column("revision_frequency", REVISION_FREQ_ENUM, nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column("exam_date", sa.Date(), nullable=True),
        sa.Column("min_streak_minutes", sa.Integer(), nullable=False),
        sa.Column("notifications_enabled", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "daily_target_minutes >= 15 AND daily_target_minutes <= 720",
            name=op.f("ck_student_study_preferences_pref_daily_target_range"),
        ),
        sa.CheckConstraint(
            "preferred_session_minutes >= 15 AND preferred_session_minutes <= 180",
            name=op.f("ck_student_study_preferences_pref_session_range"),
        ),
        sa.CheckConstraint(
            "break_duration_minutes >= 0 AND break_duration_minutes <= 60",
            name=op.f("ck_student_study_preferences_pref_break_range"),
        ),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_student_study_preferences")),
        sa.UniqueConstraint("student_id", name=op.f("uq_student_study_preferences_student_id")),
    )
    op.create_index(
        op.f("ix_student_study_preferences_student_id"),
        "student_study_preferences",
        ["student_id"],
        unique=True,
    )

    op.create_table(
        "student_priority_subjects",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("preferences_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("priority_level", sa.Integer(), nullable=False),
        sa.Column("self_estimated_difficulty", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "priority_level >= 1 AND priority_level <= 3",
            name=op.f("ck_student_priority_subjects_priority_level_range"),
        ),
        sa.CheckConstraint(
            "self_estimated_difficulty >= 1 AND self_estimated_difficulty <= 5",
            name=op.f("ck_student_priority_subjects_difficulty_range"),
        ),
        sa.ForeignKeyConstraint(
            ["preferences_id"], ["student_study_preferences.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_student_priority_subjects")),
        sa.UniqueConstraint("preferences_id", "subject_id", name="uq_pref_priority_subject"),
    )
    op.create_index(
        op.f("ix_student_priority_subjects_preferences_id"),
        "student_priority_subjects",
        ["preferences_id"],
    )

    op.create_table(
        "study_plans",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("exam_date", sa.Date(), nullable=True),
        sa.Column("daily_target_minutes", sa.Integer(), nullable=False),
        sa.Column("preferred_session_minutes", sa.Integer(), nullable=False),
        sa.Column("break_duration_minutes", sa.Integer(), nullable=False),
        sa.Column("generation_method", sa.String(length=50), nullable=False),
        sa.Column("status", STUDY_PLAN_STATUS_ENUM, nullable=False),
        sa.Column("feasibility_warning", sa.Text(), nullable=True),
        sa.Column("plan_summary", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "end_date >= start_date", name=op.f("ck_study_plans_study_plans_date_range")
        ),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_study_plans")),
    )
    op.create_index("ix_study_plans_student_status", "study_plans", ["student_id", "status"])
    op.create_index(op.f("ix_study_plans_start_date"), "study_plans", ["start_date"])

    op.create_table(
        "study_plan_tasks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("study_plan_id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), nullable=True),
        sa.Column("task_title", sa.String(length=255), nullable=False),
        sa.Column("task_description", sa.Text(), nullable=True),
        sa.Column("task_type", STUDY_TASK_TYPE_ENUM, nullable=False),
        sa.Column("scheduled_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=True),
        sa.Column("end_time", sa.Time(), nullable=True),
        sa.Column("estimated_duration_minutes", sa.Integer(), nullable=False),
        sa.Column("actual_duration_minutes", sa.Integer(), nullable=False),
        sa.Column("priority_score", sa.Float(), nullable=False),
        sa.Column("priority_reason", sa.Text(), nullable=True),
        sa.Column("status", STUDY_TASK_STATUS_ENUM, nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "estimated_duration_minutes > 0",
            name=op.f("ck_study_plan_tasks_study_tasks_estimated_positive"),
        ),
        sa.CheckConstraint(
            "actual_duration_minutes >= 0",
            name=op.f("ck_study_plan_tasks_study_tasks_actual_non_negative"),
        ),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["study_plan_id"], ["study_plans.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_study_plan_tasks")),
    )
    op.create_index(
        "ix_study_tasks_student_date_status",
        "study_plan_tasks",
        ["student_id", "scheduled_date", "status"],
    )
    op.create_index(op.f("ix_study_plan_tasks_study_plan_id"), "study_plan_tasks", ["study_plan_id"])

    op.create_table(
        "study_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("study_plan_task_id", sa.Uuid(), nullable=True),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_resumed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("paused_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("accumulated_active_seconds", sa.Integer(), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column("status", STUDY_SESSION_STATUS_ENUM, nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "duration_seconds >= 0",
            name=op.f("ck_study_sessions_study_sessions_duration_non_negative"),
        ),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["study_plan_task_id"], ["study_plan_tasks.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_study_sessions")),
    )
    op.create_index(
        "ix_study_sessions_student_started", "study_sessions", ["student_id", "started_at"]
    )
    op.create_index(op.f("ix_study_sessions_status"), "study_sessions", ["status"])

    op.create_table(
        "student_chapter_progress",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), nullable=False),
        sa.Column("status", CHAPTER_PROGRESS_ENUM, nullable=False),
        sa.Column("completion_percentage", sa.Integer(), nullable=False),
        sa.Column("total_study_minutes", sa.Integer(), nullable=False),
        sa.Column("completed_manually", sa.Boolean(), nullable=False),
        sa.Column("estimated_minutes_override", sa.Integer(), nullable=True),
        sa.Column("last_studied_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "completion_percentage >= 0 AND completion_percentage <= 100",
            name=op.f("ck_student_chapter_progress_chapter_progress_pct_range"),
        ),
        sa.CheckConstraint(
            "total_study_minutes >= 0",
            name=op.f("ck_student_chapter_progress_chapter_progress_minutes_non_negative"),
        ),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_student_chapter_progress")),
        sa.UniqueConstraint("student_id", "chapter_id", name="uq_student_chapter_progress"),
    )
    op.create_index(
        op.f("ix_student_chapter_progress_student_id"),
        "student_chapter_progress",
        ["student_id"],
    )

    op.create_table(
        "student_daily_goals",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("goal_date", sa.Date(), nullable=False),
        sa.Column("target_minutes", sa.Integer(), nullable=False),
        sa.Column("completed_minutes", sa.Integer(), nullable=False),
        sa.Column("target_tasks", sa.Integer(), nullable=False),
        sa.Column("completed_tasks", sa.Integer(), nullable=False),
        sa.Column("status", DAILY_GOAL_STATUS_ENUM, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_student_daily_goals")),
        sa.UniqueConstraint("student_id", "goal_date", name="uq_student_daily_goal_date"),
    )
    op.create_index(
        "ix_daily_goals_student_date", "student_daily_goals", ["student_id", "goal_date"]
    )

    op.create_table(
        "student_notifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("notification_type", NOTIFICATION_TYPE_ENUM, nullable=False),
        sa.Column("related_task_id", sa.Uuid(), nullable=True),
        sa.Column("dedupe_key", sa.String(length=180), nullable=True),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["related_task_id"], ["study_plan_tasks.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_student_notifications")),
    )
    op.create_index(
        "ix_notifications_student_read", "student_notifications", ["student_id", "read_at"]
    )
    op.create_index(
        "ix_notifications_student_dedupe", "student_notifications", ["student_id", "dedupe_key"]
    )


def downgrade() -> None:
    op.drop_table("student_notifications")
    op.drop_table("student_daily_goals")
    op.drop_table("student_chapter_progress")
    op.drop_table("study_sessions")
    op.drop_table("study_plan_tasks")
    op.drop_table("study_plans")
    op.drop_table("student_priority_subjects")
    op.drop_table("student_study_preferences")
