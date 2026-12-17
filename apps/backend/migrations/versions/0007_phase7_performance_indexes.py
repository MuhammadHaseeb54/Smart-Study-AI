"""Phase 7 performance composite indexes for cohort leaderboards and token revocation.

Revision ID: 0007_phase7_performance_indexes
Revises: 0006_phase6_fun_learning_gamification
Create Date: 2026-12-08 23:15:00.000000
"""

from __future__ import annotations

from alembic import op

revision = "0007_phase7_performance_indexes"
down_revision = "0006_phase6_fun_learning_gamification"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_student_profiles_cohort",
        "student_profiles",
        ["board_id", "class_id", "academic_session_id"],
        unique=False,
        if_not_exists=True,
    )
    op.create_index(
        "ix_refresh_tokens_user_revoked",
        "refresh_tokens",
        ["user_id", "revoked_at"],
        unique=False,
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_refresh_tokens_user_revoked",
        table_name="refresh_tokens",
        if_exists=True,
    )
    op.drop_index(
        "ix_student_profiles_cohort",
        table_name="student_profiles",
        if_exists=True,
    )
