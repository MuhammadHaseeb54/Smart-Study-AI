"""Phase 2: Educational CMS & Digital Library schema.

Revision ID: 0002_phase2_cms_library
Revises: 0001_initial_phase1
Create Date: 2026-01-02 00:00:00+00:00
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0002_phase2_cms_library"
down_revision: str | None = "0001_initial_phase1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


CONTENT_STATUS_ENUM = sa.Enum(
    "draft", "pending_review", "published", "archived", name="content_status", native_enum=False
)
CONTENT_LANG_ENUM = sa.Enum("english", "urdu", name="content_language", native_enum=False)
COPYRIGHT_ENUM = sa.Enum(
    "official_open",
    "licensed",
    "public_domain",
    "permission_granted",
    "pending_verification",
    name="copyright_status",
    native_enum=False,
)
MATERIAL_TYPE_ENUM = sa.Enum(
    "chapter_notes",
    "study_guide",
    "important_questions",
    "solved_exercises",
    "revision_notes",
    "other",
    name="material_type",
    native_enum=False,
)
EXAM_TYPE_ENUM = sa.Enum(
    "annual", "supplementary", "other", name="exam_type", native_enum=False
)
PAPER_TYPE_ENUM = sa.Enum(
    "objective", "subjective", "combined", name="paper_type", native_enum=False
)
RESOURCE_TYPE_ENUM = sa.Enum(
    "book",
    "learning_material",
    "past_paper",
    "model_paper",
    "pairing_scheme",
    name="resource_type",
    native_enum=False,
)


def upgrade() -> None:
    op.create_table(
        "books",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("board_id", sa.Uuid(), nullable=False),
        sa.Column("class_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("academic_session_id", sa.Uuid(), nullable=True),
        sa.Column("language", CONTENT_LANG_ENUM, nullable=False),
        sa.Column("edition", sa.String(length=100), nullable=True),
        sa.Column("publisher", sa.String(length=200), nullable=True),
        sa.Column("author", sa.String(length=200), nullable=True),
        sa.Column("cover_image_key", sa.String(length=500), nullable=True),
        sa.Column("file_key", sa.String(length=500), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("total_pages", sa.Integer(), nullable=True),
        sa.Column("source_name", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("copyright_status", COPYRIGHT_ENUM, nullable=False),
        sa.Column("attribution", sa.Text(), nullable=True),
        sa.Column("download_allowed", sa.Boolean(), nullable=False),
        sa.Column("status", CONTENT_STATUS_ENUM, nullable=False),
        sa.Column("uploaded_by", sa.Uuid(), nullable=False),
        sa.Column("published_by", sa.Uuid(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("file_size > 0", name=op.f("ck_books_books_file_size_positive")),
        sa.ForeignKeyConstraint(["academic_session_id"], ["academic_sessions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["board_id"], ["education_boards.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["published_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uploaded_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_books")),
        sa.UniqueConstraint("file_key", name=op.f("uq_books_file_key")),
    )
    op.create_index("ix_books_academic_filter", "books", ["board_id", "class_id", "subject_id", "status"])
    op.create_index(op.f("ix_books_title"), "books", ["title"])
    op.create_index(op.f("ix_books_status"), "books", ["status"])
    op.create_index(op.f("ix_books_academic_session_id"), "books", ["academic_session_id"])
    op.create_index(op.f("ix_books_created_at"), "books", ["created_at"])

    op.create_table(
        "chapters",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("book_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("chapter_number", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("start_page", sa.Integer(), nullable=True),
        sa.Column("end_page", sa.Integer(), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "start_page IS NULL OR start_page >= 1",
            name=op.f("ck_chapters_chapters_start_page_positive"),
        ),
        sa.CheckConstraint(
            "end_page IS NULL OR start_page IS NULL OR end_page >= start_page",
            name=op.f("ck_chapters_chapters_page_range_valid"),
        ),
        sa.ForeignKeyConstraint(["book_id"], ["books.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_chapters")),
    )
    op.create_index("ix_chapters_book_order", "chapters", ["book_id", "display_order"])
    op.create_index(op.f("ix_chapters_title"), "chapters", ["title"])

    op.create_table(
        "learning_materials",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("material_type", MATERIAL_TYPE_ENUM, nullable=False),
        sa.Column("board_id", sa.Uuid(), nullable=False),
        sa.Column("class_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), nullable=True),
        sa.Column("academic_session_id", sa.Uuid(), nullable=True),
        sa.Column("language", CONTENT_LANG_ENUM, nullable=False),
        sa.Column("file_key", sa.String(length=500), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("source_name", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("copyright_status", COPYRIGHT_ENUM, nullable=False),
        sa.Column("attribution", sa.Text(), nullable=True),
        sa.Column("download_allowed", sa.Boolean(), nullable=False),
        sa.Column("status", CONTENT_STATUS_ENUM, nullable=False),
        sa.Column("uploaded_by", sa.Uuid(), nullable=False),
        sa.Column("published_by", sa.Uuid(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "file_size > 0", name=op.f("ck_learning_materials_materials_file_size_positive")
        ),
        sa.ForeignKeyConstraint(["academic_session_id"], ["academic_sessions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["board_id"], ["education_boards.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["chapter_id"], ["chapters.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["published_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uploaded_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_learning_materials")),
        sa.UniqueConstraint("file_key", name=op.f("uq_learning_materials_file_key")),
    )
    op.create_index(
        "ix_materials_academic_filter",
        "learning_materials",
        ["board_id", "class_id", "subject_id", "status"],
    )
    op.create_index(op.f("ix_learning_materials_chapter_id"), "learning_materials", ["chapter_id"])
    op.create_index(op.f("ix_learning_materials_material_type"), "learning_materials", ["material_type"])
    op.create_index(op.f("ix_learning_materials_status"), "learning_materials", ["status"])

    op.create_table(
        "past_papers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("board_id", sa.Uuid(), nullable=False),
        sa.Column("class_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("exam_year", sa.Integer(), nullable=False),
        sa.Column("exam_type", EXAM_TYPE_ENUM, nullable=False),
        sa.Column("session", sa.String(length=80), nullable=True),
        sa.Column("paper_type", PAPER_TYPE_ENUM, nullable=False),
        sa.Column("language", CONTENT_LANG_ENUM, nullable=False),
        sa.Column("file_key", sa.String(length=500), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("total_marks", sa.Integer(), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("source_name", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("copyright_status", COPYRIGHT_ENUM, nullable=False),
        sa.Column("attribution", sa.Text(), nullable=True),
        sa.Column("download_allowed", sa.Boolean(), nullable=False),
        sa.Column("status", CONTENT_STATUS_ENUM, nullable=False),
        sa.Column("uploaded_by", sa.Uuid(), nullable=False),
        sa.Column("published_by", sa.Uuid(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("file_size > 0", name=op.f("ck_past_papers_past_papers_file_size_positive")),
        sa.CheckConstraint(
            "exam_year >= 1980 AND exam_year <= 2100",
            name=op.f("ck_past_papers_past_papers_year_range"),
        ),
        sa.ForeignKeyConstraint(["board_id"], ["education_boards.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["published_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uploaded_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_past_papers")),
        sa.UniqueConstraint("file_key", name=op.f("uq_past_papers_file_key")),
    )
    op.create_index(
        "ix_past_papers_filter",
        "past_papers",
        ["board_id", "class_id", "subject_id", "exam_year", "status"],
    )
    op.create_index(op.f("ix_past_papers_exam_year"), "past_papers", ["exam_year"])
    op.create_index(op.f("ix_past_papers_status"), "past_papers", ["status"])

    op.create_table(
        "model_papers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("board_id", sa.Uuid(), nullable=False),
        sa.Column("class_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("academic_session_id", sa.Uuid(), nullable=True),
        sa.Column("paper_type", PAPER_TYPE_ENUM, nullable=False),
        sa.Column("language", CONTENT_LANG_ENUM, nullable=False),
        sa.Column("total_marks", sa.Integer(), nullable=True),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("file_key", sa.String(length=500), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("source_name", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("copyright_status", COPYRIGHT_ENUM, nullable=False),
        sa.Column("attribution", sa.Text(), nullable=True),
        sa.Column("download_allowed", sa.Boolean(), nullable=False),
        sa.Column("status", CONTENT_STATUS_ENUM, nullable=False),
        sa.Column("uploaded_by", sa.Uuid(), nullable=False),
        sa.Column("published_by", sa.Uuid(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "file_size > 0", name=op.f("ck_model_papers_model_papers_file_size_positive")
        ),
        sa.ForeignKeyConstraint(["academic_session_id"], ["academic_sessions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["board_id"], ["education_boards.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["published_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uploaded_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_model_papers")),
        sa.UniqueConstraint("file_key", name=op.f("uq_model_papers_file_key")),
    )
    op.create_index(
        "ix_model_papers_filter", "model_papers", ["board_id", "class_id", "subject_id", "status"]
    )
    op.create_index(op.f("ix_model_papers_status"), "model_papers", ["status"])

    op.create_table(
        "pairing_schemes",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("board_id", sa.Uuid(), nullable=False),
        sa.Column("class_id", sa.Uuid(), nullable=False),
        sa.Column("subject_id", sa.Uuid(), nullable=False),
        sa.Column("academic_session_id", sa.Uuid(), nullable=True),
        sa.Column("scheme_year", sa.Integer(), nullable=False),
        sa.Column("language", CONTENT_LANG_ENUM, nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_verified", sa.Boolean(), nullable=False),
        sa.Column("file_key", sa.String(length=500), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("source_name", sa.String(length=255), nullable=True),
        sa.Column("source_url", sa.String(length=500), nullable=True),
        sa.Column("copyright_status", COPYRIGHT_ENUM, nullable=False),
        sa.Column("attribution", sa.Text(), nullable=True),
        sa.Column("download_allowed", sa.Boolean(), nullable=False),
        sa.Column("status", CONTENT_STATUS_ENUM, nullable=False),
        sa.Column("uploaded_by", sa.Uuid(), nullable=False),
        sa.Column("published_by", sa.Uuid(), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "file_size > 0", name=op.f("ck_pairing_schemes_pairing_schemes_file_size_positive")
        ),
        sa.CheckConstraint(
            "scheme_year >= 2000 AND scheme_year <= 2100",
            name=op.f("ck_pairing_schemes_pairing_schemes_year_range"),
        ),
        sa.ForeignKeyConstraint(["academic_session_id"], ["academic_sessions.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["board_id"], ["education_boards.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["class_id"], ["classes.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["published_by"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["uploaded_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pairing_schemes")),
        sa.UniqueConstraint("file_key", name=op.f("uq_pairing_schemes_file_key")),
    )
    op.create_index(
        "ix_pairing_schemes_filter",
        "pairing_schemes",
        ["board_id", "class_id", "subject_id", "status"],
    )
    op.create_index(op.f("ix_pairing_schemes_scheme_year"), "pairing_schemes", ["scheme_year"])
    op.create_index(op.f("ix_pairing_schemes_status"), "pairing_schemes", ["status"])

    op.create_table(
        "student_bookmarks",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("student_id", sa.Uuid(), nullable=False),
        sa.Column("resource_type", RESOURCE_TYPE_ENUM, nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["student_id"], ["student_profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_student_bookmarks")),
        sa.UniqueConstraint(
            "student_id",
            "resource_type",
            "resource_id",
            name="uq_student_bookmarks_student_resource",
        ),
    )
    op.create_index(
        "ix_student_bookmarks_lookup", "student_bookmarks", ["student_id", "resource_type"]
    )
    op.create_index(
        op.f("ix_student_bookmarks_resource_id"), "student_bookmarks", ["resource_id"]
    )

    op.create_table(
        "content_audit_logs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("resource_type", sa.String(length=50), nullable=False),
        sa.Column("resource_id", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=False),
        sa.Column("details", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_content_audit_logs")),
    )
    op.create_index("ix_content_audit_resource", "content_audit_logs", ["resource_type", "resource_id"])
    op.create_index(op.f("ix_content_audit_logs_created_at"), "content_audit_logs", ["created_at"])


def downgrade() -> None:
    op.drop_table("content_audit_logs")
    op.drop_table("student_bookmarks")
    op.drop_table("pairing_schemes")
    op.drop_table("model_papers")
    op.drop_table("past_papers")
    op.drop_table("learning_materials")
    op.drop_table("chapters")
    op.drop_table("books")
