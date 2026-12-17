"""Phase 6: Fun Learning, Flashcards, Gamification Ledger, Streaks, Leaderboards & Recommendations.

Revision ID: 0006_phase6_fun_learning_gamification
Revises: 0005_phase5_past_paper_quiz_mock
Create Date: 2026-12-08
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_phase6_fun_learning_gamification"
down_revision: Union[str, None] = "0005_phase5_past_paper_quiz_mock"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "gamification_rules",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("activity_type", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("points", sa.Integer(), server_default="10", nullable=False),
        sa.Column("daily_limit", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("points >= 0", name="gamification_rules_points_non_negative"),
        sa.CheckConstraint(
            "daily_limit IS NULL OR daily_limit > 0",
            name="gamification_rules_daily_limit_positive",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_gamification_rules"),
        sa.UniqueConstraint("activity_type", name="uq_gamification_rules_activity_type"),
    )
    op.create_index("ix_gamification_rules_activity_type", "gamification_rules", ["activity_type"])

    op.create_table(
        "points_transactions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("points", sa.Integer(), nullable=False),
        sa.Column("transaction_type", sa.String(length=20), server_default="award", nullable=False),
        sa.Column("source_type", sa.String(length=80), nullable=False),
        sa.Column("source_id", sa.String(length=120), nullable=True),
        sa.Column("idempotency_key", sa.String(length=200), nullable=True),
        sa.Column("description", sa.String(length=300), nullable=False),
        sa.Column("reversed_transaction_id", sa.Uuid(), nullable=True),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("audit_reason", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student_profiles.id"],
            name="fk_points_transactions_student_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["reversed_transaction_id"],
            ["points_transactions.id"],
            name="fk_points_transactions_reversed_id",
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["users.id"],
            name="fk_points_transactions_actor_id",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_points_transactions"),
        sa.UniqueConstraint("idempotency_key", name="uq_points_tx_idempotency_key"),
        sa.UniqueConstraint("reversed_transaction_id", name="uq_points_tx_reversed_id"),
    )
    op.create_index(
        "ix_points_tx_student_created", "points_transactions", ["student_id", "created_at"]
    )
    op.create_index("ix_points_tx_source", "points_transactions", ["source_type", "source_id"])

    op.create_table(
        "achievements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=80), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("icon", sa.String(length=60), server_default="award", nullable=False),
        sa.Column("category", sa.String(length=20), server_default="learning", nullable=False),
        sa.Column("criteria_type", sa.String(length=32), nullable=False),
        sa.Column("criteria_config", sa.Text(), server_default='{"threshold": 1}', nullable=False),
        sa.Column("points_reward", sa.Integer(), server_default="20", nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("points_reward >= 0", name="achievements_points_non_negative"),
        sa.PrimaryKeyConstraint("id", name="pk_achievements"),
        sa.UniqueConstraint("code", name="uq_achievements_code"),
    )

    op.create_table(
        "student_achievements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("achievement_id", sa.Uuid(), nullable=False),
        sa.Column("unlocked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("points_awarded", sa.Integer(), server_default="0", nullable=False),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student_profiles.id"],
            name="fk_student_achievements_student_id",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["achievement_id"],
            ["achievements.id"],
            name="fk_student_achievements_achievement_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_student_achievements"),
        sa.UniqueConstraint("student_id", "achievement_id", name="uq_student_achievement"),
    )
    op.create_index("ix_student_achievements_student", "student_achievements", ["student_id"])

    op.create_table(
        "learning_activity_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("activity_type", sa.String(length=80), nullable=False),
        sa.Column("source_id", sa.String(length=140), nullable=False),
        sa.Column("activity_date", sa.Date(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student_profiles.id"],
            name="fk_learning_events_student_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_learning_activity_events"),
        sa.UniqueConstraint(
            "student_id",
            "activity_type",
            "source_id",
            name="uq_learning_event_student_source",
        ),
    )
    op.create_index(
        "ix_learning_events_student_date",
        "learning_activity_events",
        ["student_id", "activity_date"],
    )

    op.create_table(
        "student_streaks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("current_streak", sa.Integer(), server_default="0", nullable=False),
        sa.Column("longest_streak", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total_active_days", sa.Integer(), server_default="0", nullable=False),
        sa.Column("last_activity_date", sa.Date(), nullable=True),
        sa.Column("timezone", sa.String(length=64), server_default="Asia/Karachi", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student_profiles.id"],
            name="fk_student_streaks_student_id",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_student_streaks"),
        sa.UniqueConstraint("student_id", name="uq_student_streaks_student_id"),
    )

    op.create_table(
        "fun_learning_activities",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("activity_type", sa.String(length=24), nullable=False),
        sa.Column("board_id", sa.Uuid(), nullable=True),
        sa.Column("class_id", sa.Uuid(), nullable=True),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), nullable=True),
        sa.Column("topic_id", sa.Uuid(), nullable=True),
        sa.Column("difficulty", sa.String(length=20), server_default="medium", nullable=False),
        sa.Column("estimated_minutes", sa.Integer(), server_default="5", nullable=False),
        sa.Column("items_json", sa.Text(), server_default="[]", nullable=False),
        sa.Column("source_type", sa.String(length=40), server_default="admin_created", nullable=False),
        sa.Column("status", sa.String(length=16), server_default="draft", nullable=False),
        sa.Column(
            "is_daily_challenge", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.Column("challenge_date", sa.Date(), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["board_id"], ["education_boards.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_fun_learning_activities"),
    )
    op.create_index(
        "ix_fun_activities_filter",
        "fun_learning_activities",
        ["subject_id", "activity_type", "status"],
    )

    op.create_table(
        "fun_activity_attempts",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("activity_id", sa.Uuid(), nullable=True),
        sa.Column("activity_type", sa.String(length=24), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("difficulty", sa.String(length=20), server_default="medium", nullable=False),
        sa.Column("challenge_date", sa.Date(), nullable=True),
        sa.Column("items_snapshot_json", sa.Text(), server_default="[]", nullable=False),
        sa.Column("responses_json", sa.Text(), nullable=True),
        sa.Column("total_items", sa.Integer(), server_default="0", nullable=False),
        sa.Column("correct_items", sa.Integer(), server_default="0", nullable=False),
        sa.Column("score_percentage", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("points_awarded", sa.Integer(), server_default="0", nullable=False),
        sa.Column("status", sa.String(length=16), server_default="in_progress", nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["activity_id"], ["fun_learning_activities.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name="pk_fun_activity_attempts"),
    )
    op.create_index(
        "ix_fun_attempts_student_started", "fun_activity_attempts", ["student_id", "started_at"]
    )

    op.create_table(
        "flashcard_decks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("board_id", sa.Uuid(), nullable=True),
        sa.Column("class_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), nullable=True),
        sa.Column("topic_id", sa.Uuid(), nullable=True),
        sa.Column("created_by", sa.Uuid(), nullable=False),
        sa.Column("owner_student_id", sa.Uuid(), nullable=True),
        sa.Column("visibility", sa.String(length=16), server_default="shared", nullable=False),
        sa.Column("source_type", sa.String(length=20), server_default="admin_created", nullable=False),
        sa.Column("status", sa.String(length=20), server_default="draft", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["board_id"], ["education_boards.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["owner_student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_flashcard_decks"),
    )
    op.create_index(
        "ix_flashcard_decks_filter",
        "flashcard_decks",
        ["class_id", "subject_id", "visibility", "status"],
    )

    op.create_table(
        "flashcards",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("deck_id", sa.Uuid(), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("difficulty", sa.String(length=20), server_default="medium", nullable=False),
        sa.Column("source_reference", sa.String(length=255), nullable=True),
        sa.Column("source_book_id", sa.Uuid(), nullable=True),
        sa.Column("source_page", sa.Integer(), nullable=True),
        sa.Column("source_type", sa.String(length=20), server_default="admin_created", nullable=False),
        sa.Column("status", sa.String(length=20), server_default="published", nullable=False),
        sa.Column("display_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["deck_id"], ["flashcard_decks.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["source_book_id"], ["books.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_flashcards"),
    )
    op.create_index("ix_flashcards_deck_status", "flashcards", ["deck_id", "status"])

    op.create_table(
        "student_flashcard_progress",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("flashcard_id", sa.Uuid(), nullable=False),
        sa.Column("review_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("consecutive_good", sa.Integer(), server_default="0", nullable=False),
        sa.Column("difficulty_rating", sa.String(length=16), nullable=True),
        sa.Column("interval_days", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("is_favorite", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("next_review_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("mastery_status", sa.String(length=16), server_default="new", nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["flashcard_id"], ["flashcards.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_student_flashcard_progress"),
        sa.UniqueConstraint("student_id", "flashcard_id", name="uq_student_flashcard_progress"),
    )
    op.create_index(
        "ix_student_flashcard_due",
        "student_flashcard_progress",
        ["student_id", "next_review_at"],
    )

    op.create_table(
        "student_recommendations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("recommendation_type", sa.String(length=20), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), nullable=True),
        sa.Column("topic_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=220), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("reason", sa.String(length=280), nullable=False),
        sa.Column("priority", sa.String(length=16), server_default="medium", nullable=False),
        sa.Column("suggested_action", sa.String(length=240), nullable=False),
        sa.Column("related_resource_url", sa.String(length=300), nullable=True),
        sa.Column("dedupe_key", sa.String(length=180), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="pending", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_student_recommendations"),
    )
    op.create_index(
        "ix_student_recs_status",
        "student_recommendations",
        ["student_id", "status", "priority"],
    )
    op.create_index(
        "ix_student_recs_dedupe", "student_recommendations", ["student_id", "dedupe_key"]
    )

    op.create_table(
        "leaderboard_preferences",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("display_name", sa.String(length=80), nullable=True),
        sa.Column("is_visible", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_leaderboard_preferences"),
        sa.UniqueConstraint("student_id", name="uq_leaderboard_pref_student"),
    )

    op.create_table(
        "platform_gamification_settings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("setting_key", sa.String(length=100), nullable=False),
        sa.Column("value_json", sa.Text(), server_default="{}", nullable=False),
        sa.Column("updated_by", sa.Uuid(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["updated_by"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_platform_gamification_settings"),
        sa.UniqueConstraint("setting_key", name="uq_platform_gamification_setting_key"),
    )


def downgrade() -> None:
    op.drop_table("platform_gamification_settings")
    op.drop_table("leaderboard_preferences")
    op.drop_index("ix_student_recs_dedupe", table_name="student_recommendations")
    op.drop_index("ix_student_recs_status", table_name="student_recommendations")
    op.drop_table("student_recommendations")
    op.drop_index("ix_student_flashcard_due", table_name="student_flashcard_progress")
    op.drop_table("student_flashcard_progress")
    op.drop_index("ix_flashcards_deck_status", table_name="flashcards")
    op.drop_table("flashcards")
    op.drop_index("ix_flashcard_decks_filter", table_name="flashcard_decks")
    op.drop_table("flashcard_decks")
    op.drop_index("ix_fun_attempts_student_started", table_name="fun_activity_attempts")
    op.drop_table("fun_activity_attempts")
    op.drop_index("ix_fun_activities_filter", table_name="fun_learning_activities")
    op.drop_table("fun_learning_activities")
    op.drop_table("student_streaks")
    op.drop_index("ix_learning_events_student_date", table_name="learning_activity_events")
    op.drop_table("learning_activity_events")
    op.drop_index("ix_student_achievements_student", table_name="student_achievements")
    op.drop_table("student_achievements")
    op.drop_table("achievements")
    op.drop_index("ix_points_tx_source", table_name="points_transactions")
    op.drop_index("ix_points_tx_student_created", table_name="points_transactions")
    op.drop_table("points_transactions")
    op.drop_index("ix_gamification_rules_activity_type", table_name="gamification_rules")
    op.drop_table("gamification_rules")
