"""FunZone interactive game platform tables: activities, verified packs, shared sessions, and events.

Revision ID: 0008_funzone_platform
Revises: 0007_phase7_performance_indexes
Create Date: 2026-12-17 20:55:00.000000
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0008_funzone_platform"
down_revision = "0007_phase7_performance_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "funzone_activities",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("slug", sa.String(length=64), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("title_en", sa.String(length=160), nullable=False),
        sa.Column("title_ur", sa.String(length=200), nullable=False),
        sa.Column("description_en", sa.Text(), nullable=False),
        sa.Column("description_ur", sa.Text(), nullable=False),
        sa.Column("instructions_en", sa.Text(), nullable=False),
        sa.Column("instructions_ur", sa.Text(), nullable=False),
        sa.Column("icon", sa.String(length=60), nullable=False, server_default="gamepad"),
        sa.Column("accent_color", sa.String(length=40), nullable=False, server_default="blue"),
        sa.Column("default_difficulty", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False, server_default="5"),
        sa.Column("supports_timer", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("supports_textbook_scope", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column(
            "supported_languages_json",
            sa.Text(),
            nullable=False,
            server_default='["english","urdu"]',
        ),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("slug", name="uq_funzone_activities_slug"),
    )
    op.create_index("ix_funzone_activities_slug", "funzone_activities", ["slug"], unique=True)
    op.create_index("ix_funzone_activities_category", "funzone_activities", ["category"])
    op.create_index("ix_funzone_activities_is_published", "funzone_activities", ["is_published"])
    op.create_index(
        "ix_funzone_activities_cat_order", "funzone_activities", ["category", "display_order"]
    )

    op.create_table(
        "funzone_content_packs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("activity_slug", sa.String(length=64), nullable=False),
        sa.Column("code", sa.String(length=120), nullable=False),
        sa.Column("title_en", sa.String(length=220), nullable=False),
        sa.Column("title_ur", sa.String(length=240), nullable=False),
        sa.Column("description_en", sa.Text(), nullable=True),
        sa.Column("description_ur", sa.Text(), nullable=True),
        sa.Column("difficulty", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("is_general_brain_game", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "board_id",
            sa.Uuid(),
            sa.ForeignKey("education_boards.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "class_id",
            sa.Uuid(),
            sa.ForeignKey("classes.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "subject_id",
            sa.Uuid(),
            sa.ForeignKey("subjects.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "book_id",
            sa.Uuid(),
            sa.ForeignKey("books.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "chapter_id",
            sa.Uuid(),
            sa.ForeignKey("chapters.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("source_reference", sa.String(length=260), nullable=True),
        sa.Column("source_page", sa.Integer(), nullable=True),
        sa.Column("asset_url", sa.String(length=300), nullable=True),
        sa.Column("content_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("verification_status", sa.String(length=30), nullable=False, server_default="draft"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("verified_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("code", name="uq_funzone_content_packs_code"),
    )
    op.create_index("ix_funzone_content_packs_activity_slug", "funzone_content_packs", ["activity_slug"])
    op.create_index("ix_funzone_content_packs_code", "funzone_content_packs", ["code"], unique=True)
    op.create_index(
        "ix_fz_packs_activity_pub",
        "funzone_content_packs",
        ["activity_slug", "is_published", "verification_status"],
    )
    op.create_index(
        "ix_fz_packs_scope",
        "funzone_content_packs",
        ["class_id", "subject_id", "book_id", "chapter_id"],
    )

    op.create_table(
        "funzone_game_sessions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "student_id",
            sa.Uuid(),
            sa.ForeignKey("student_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "activity_id",
            sa.Uuid(),
            sa.ForeignKey("funzone_activities.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("activity_slug", sa.String(length=64), nullable=False),
        sa.Column(
            "content_pack_id",
            sa.Uuid(),
            sa.ForeignKey("funzone_content_packs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "board_id",
            sa.Uuid(),
            sa.ForeignKey("education_boards.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "class_id",
            sa.Uuid(),
            sa.ForeignKey("classes.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "subject_id",
            sa.Uuid(),
            sa.ForeignKey("subjects.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "book_id",
            sa.Uuid(),
            sa.ForeignKey("books.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "chapter_id",
            sa.Uuid(),
            sa.ForeignKey("chapters.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("student_medium", sa.String(length=20), nullable=False, server_default="english"),
        sa.Column("interface_language", sa.String(length=20), nullable=False, server_default="english"),
        sa.Column("content_language", sa.String(length=20), nullable=False, server_default="english"),
        sa.Column("difficulty", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("is_timed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("time_limit_seconds", sa.Integer(), nullable=True),
        sa.Column("time_taken_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="in_progress"),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_score", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("accuracy", sa.Float(), nullable=False, server_default="0"),
        sa.Column("stars_earned", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("points_awarded", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("hints_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_hints", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("current_stage", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_stages", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("reward_claimed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("progress_state_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("summary_json", sa.Text(), nullable=True),
        sa.CheckConstraint("score >= 0", name="fz_sessions_score_non_negative"),
        sa.CheckConstraint("max_score >= 0", name="fz_sessions_max_score_non_negative"),
        sa.CheckConstraint("stars_earned >= 0 AND stars_earned <= 3", name="fz_sessions_stars_range"),
    )
    op.create_index("ix_funzone_game_sessions_student_id", "funzone_game_sessions", ["student_id"])
    op.create_index("ix_funzone_game_sessions_activity_slug", "funzone_game_sessions", ["activity_slug"])
    op.create_index("ix_funzone_game_sessions_status", "funzone_game_sessions", ["status"])
    op.create_index(
        "ix_fz_sessions_student_started", "funzone_game_sessions", ["student_id", "started_at"]
    )
    op.create_index(
        "ix_fz_sessions_student_activity",
        "funzone_game_sessions",
        ["student_id", "activity_slug", "status"],
    )

    op.create_table(
        "funzone_session_events",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "session_id",
            sa.Uuid(),
            sa.ForeignKey("funzone_game_sessions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("event_key", sa.String(length=120), nullable=False),
        sa.Column("event_type", sa.String(length=40), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("is_correct", sa.Boolean(), nullable=True),
        sa.Column("points_delta", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("feedback_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("session_id", "event_key", name="uq_fz_session_event_key"),
    )
    op.create_index("ix_funzone_session_events_session_id", "funzone_session_events", ["session_id"])
    op.create_index("ix_funzone_session_events_event_type", "funzone_session_events", ["event_type"])
    op.create_index(
        "ix_fz_events_session_created", "funzone_session_events", ["session_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_table("funzone_session_events")
    op.drop_table("funzone_game_sessions")
    op.drop_table("funzone_content_packs")
    op.drop_table("funzone_activities")
