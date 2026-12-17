"""Phase 4: AI Tutor, Textbook-Based RAG, pgvector Chunks, Conversations & Feedback.

Revision ID: 0004_phase4_ai_tutor_rag
Revises: 0003_phase3_planner_progress
Create Date: 2026-12-08
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0004_phase4_ai_tutor_rag"
down_revision: str | None = "0003_phase3_planner_progress"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EMBEDDING_DIM = 384


def _is_postgresql() -> bool:
    return op.get_context().dialect.name == "postgresql"


def _embedding_column_type() -> sa.types.TypeEngine:
    if _is_postgresql():
        from pgvector.sqlalchemy import Vector

        return Vector(EMBEDDING_DIM)
    return sa.Text()


def upgrade() -> None:
    if _is_postgresql():
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # 1. ai_indexed_resources
    op.create_table(
        "ai_indexed_resources",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("resource_type", sa.String(length=50), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("file_sha256", sa.String(length=64), nullable=True),
        sa.Column("current_version", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("embedding_model", sa.String(length=150), nullable=True),
        sa.Column(
            "processing_status",
            sa.Enum(
                "pending",
                "extracting",
                "OCR_processing",
                "chunking",
                "embedding",
                "indexed",
                "failed",
                "needs_review",
                name="document_processing_status",
                native_enum=False,
            ),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("ai_enabled", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("chunk_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_pages", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extracted_pages", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ocr_pages", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("quality_notes", sa.Text(), nullable=True),
        sa.Column("extracted_preview", sa.Text(), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("last_indexed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("resource_type", "resource_id", name="uq_ai_indexed_resource"),
    )
    op.create_index("ix_ai_indexed_resources_type", "ai_indexed_resources", ["resource_type"])
    op.create_index("ix_ai_indexed_resources_res_id", "ai_indexed_resources", ["resource_id"])
    op.create_index(
        "ix_ai_indexed_resources_status",
        "ai_indexed_resources",
        ["processing_status", "ai_enabled"],
    )

    # 2. document_processing_jobs
    op.create_table(
        "document_processing_jobs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "indexed_resource_id",
            sa.Uuid(),
            sa.ForeignKey("ai_indexed_resources.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("resource_type", sa.String(length=50), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("document_version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column(
            "job_status",
            sa.Enum(
                "pending",
                "extracting",
                "OCR_processing",
                "chunking",
                "embedding",
                "indexed",
                "failed",
                "needs_review",
                name="document_processing_status",
                native_enum=False,
            ),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "triggered_by",
            sa.Uuid(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_doc_jobs_indexed_res", "document_processing_jobs", ["indexed_resource_id"])
    op.create_index(
        "ix_doc_jobs_resource_lookup",
        "document_processing_jobs",
        ["resource_type", "resource_id", "created_at"],
    )

    # 3. document_chunks
    op.create_table(
        "document_chunks",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "indexed_resource_id",
            sa.Uuid(),
            sa.ForeignKey("ai_indexed_resources.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("document_version", sa.Integer(), nullable=False),
        sa.Column("resource_type", sa.String(length=50), nullable=False),
        sa.Column("book_id", sa.Uuid(), sa.ForeignKey("books.id", ondelete="CASCADE"), nullable=True),
        sa.Column(
            "chapter_id",
            sa.Uuid(),
            sa.ForeignKey("chapters.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "board_id",
            sa.Uuid(),
            sa.ForeignKey("education_boards.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "class_id",
            sa.Uuid(),
            sa.ForeignKey("classes.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "subject_id",
            sa.Uuid(),
            sa.ForeignKey("subjects.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "academic_session_id",
            sa.Uuid(),
            sa.ForeignKey("academic_sessions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("page_start", sa.Integer(), nullable=True),
        sa.Column("page_end", sa.Integer(), nullable=True),
        sa.Column("section_heading", sa.String(length=255), nullable=True),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("chunk_text", sa.Text(), nullable=False),
        sa.Column("token_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("embedding", _embedding_column_type(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "document_id",
            "document_version",
            "chunk_index",
            name="uq_document_chunks_doc_ver_idx",
        ),
        sa.CheckConstraint("chunk_index >= 0", name="document_chunks_index_non_negative"),
    )
    op.create_index("ix_document_chunks_indexed_res", "document_chunks", ["indexed_resource_id"])
    op.create_index("ix_document_chunks_doc_id", "document_chunks", ["document_id"])
    op.create_index(
        "ix_document_chunks_academic_scope",
        "document_chunks",
        ["board_id", "class_id", "subject_id", "is_active"],
    )
    op.create_index(
        "ix_document_chunks_chapter_active",
        "document_chunks",
        ["chapter_id", "is_active"],
    )
    op.create_index("ix_document_chunks_hash", "document_chunks", ["content_hash"])

    if _is_postgresql():
        op.execute(
            "CREATE INDEX ix_document_chunks_embedding_hnsw "
            "ON document_chunks USING hnsw (embedding vector_cosine_ops)"
        )
        op.execute(
            "CREATE INDEX ix_document_chunks_fts "
            "ON document_chunks USING gin (to_tsvector('simple', chunk_text))"
        )

    # 4. ai_conversations
    op.create_table(
        "ai_conversations",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "student_id",
            sa.Uuid(),
            sa.ForeignKey("student_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column(
            "board_id",
            sa.Uuid(),
            sa.ForeignKey("education_boards.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "class_id",
            sa.Uuid(),
            sa.ForeignKey("classes.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "subject_id",
            sa.Uuid(),
            sa.ForeignKey("subjects.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "chapter_id",
            sa.Uuid(),
            sa.ForeignKey("chapters.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "preferred_language",
            sa.Enum(
                "english",
                "urdu",
                "roman_urdu",
                name="preferred_language",
                native_enum=False,
            ),
            nullable=False,
            server_default="english",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_message_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_ai_conversations_student_last_msg",
        "ai_conversations",
        ["student_id", "last_message_at"],
    )

    # 5. ai_messages
    op.create_table(
        "ai_messages",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "conversation_id",
            sa.Uuid(),
            sa.ForeignKey("ai_conversations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "role",
            sa.Enum("user", "assistant", "system", name="ai_message_role", native_enum=False),
            nullable=False,
        ),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "tutor_mode",
            sa.Enum(
                "explain",
                "beginner",
                "chapter_summary",
                "numerical",
                "examples",
                "key_terms",
                name="ai_tutor_mode",
                native_enum=False,
            ),
            nullable=False,
            server_default="explain",
        ),
        sa.Column(
            "response_language",
            sa.Enum(
                "english",
                "urdu",
                "roman_urdu",
                name="preferred_language",
                native_enum=False,
            ),
            nullable=False,
            server_default="english",
        ),
        sa.Column(
            "grounding_status",
            sa.Enum(
                "textbook_grounded",
                "partially_grounded",
                "general_fallback",
                "insufficient_evidence",
                "not_applicable",
                name="ai_grounding_status",
                native_enum=False,
            ),
            nullable=False,
            server_default="not_applicable",
        ),
        sa.Column(
            "response_status",
            sa.Enum(
                "completed",
                "insufficient_evidence",
                "provider_error",
                name="ai_response_status",
                native_enum=False,
            ),
            nullable=False,
            server_default="completed",
        ),
        sa.Column("follow_up_suggestions_json", sa.Text(), nullable=True),
        sa.Column("token_usage", sa.Integer(), nullable=True),
        sa.Column("model_name", sa.String(length=120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_ai_messages_conv_created",
        "ai_messages",
        ["conversation_id", "created_at"],
    )

    # 6. ai_message_sources
    op.create_table(
        "ai_message_sources",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "message_id",
            sa.Uuid(),
            sa.ForeignKey("ai_messages.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "document_chunk_id",
            sa.Uuid(),
            sa.ForeignKey("document_chunks.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("resource_type", sa.String(length=50), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("resource_title", sa.String(length=255), nullable=False),
        sa.Column("book_id", sa.Uuid(), sa.ForeignKey("books.id", ondelete="SET NULL"), nullable=True),
        sa.Column(
            "chapter_id",
            sa.Uuid(),
            sa.ForeignKey("chapters.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("chapter_title", sa.String(length=255), nullable=True),
        sa.Column("page_start", sa.Integer(), nullable=True),
        sa.Column("page_end", sa.Integer(), nullable=True),
        sa.Column("relevance_score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("snippet", sa.Text(), nullable=True),
    )
    op.create_index("ix_ai_message_sources_msg_id", "ai_message_sources", ["message_id"])

    # 7. ai_message_feedback
    op.create_table(
        "ai_message_feedback",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "student_id",
            sa.Uuid(),
            sa.ForeignKey("student_profiles.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "message_id",
            sa.Uuid(),
            sa.ForeignKey("ai_messages.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "feedback_type",
            sa.Enum(
                "helpful",
                "not_helpful",
                "incorrect",
                "not_understandable",
                "missing_textbook_reference",
                name="ai_feedback_type",
                native_enum=False,
            ),
            nullable=False,
        ),
        sa.Column("optional_comment", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("student_id", "message_id", name="uq_ai_feedback_student_message"),
    )
    op.create_index("ix_ai_message_feedback_msg", "ai_message_feedback", ["message_id"])
    op.create_index("ix_ai_message_feedback_type", "ai_message_feedback", ["feedback_type"])


def downgrade() -> None:
    op.drop_table("ai_message_feedback")
    op.drop_table("ai_message_sources")
    op.drop_table("ai_messages")
    op.drop_table("ai_conversations")
    if _is_postgresql():
        op.execute("DROP INDEX IF EXISTS ix_document_chunks_fts")
        op.execute("DROP INDEX IF EXISTS ix_document_chunks_embedding_hnsw")
    op.drop_table("document_chunks")
    op.drop_table("document_processing_jobs")
    op.drop_table("ai_indexed_resources")
