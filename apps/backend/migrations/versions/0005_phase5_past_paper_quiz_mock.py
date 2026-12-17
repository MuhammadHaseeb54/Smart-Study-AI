"""Phase 5: Past Paper Intelligence, Question Bank, Topics, Quizzes, Mock Exams & Performance.

Revision ID: 0005_phase5_past_paper_quiz_mock
Revises: 0004_phase4_ai_tutor_rag
Create Date: 2026-12-08
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0005_phase5_past_paper_quiz_mock"
down_revision: str | None = "0004_phase4_ai_tutor_rag"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. topics
    op.create_table(
        "topics",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("subject_id", sa.Uuid(), sa.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), sa.ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False),
        sa.Column("topic_name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("chapter_id", "topic_name", name="uq_topics_chapter_name"),
    )
    op.create_index("ix_topics_subject_chapter", "topics", ["subject_id", "chapter_id"])
    op.create_index("ix_topics_name", "topics", ["topic_name"])

    # 2. past_paper_processing_jobs
    op.create_table(
        "past_paper_processing_jobs",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "past_paper_id",
            sa.Uuid(),
            sa.ForeignKey("past_papers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "extracting",
                "OCR_processing",
                "segmenting",
                "classifying",
                "mapping",
                "needs_review",
                "verified",
                "failed",
                name="past_paper_processing_status",
                native_enum=False,
            ),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("total_pages", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extracted_pages", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ocr_pages", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("extracted_questions_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("retry_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("quality_notes", sa.Text(), nullable=True),
        sa.Column("triggered_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_pp_jobs_paper_created", "past_paper_processing_jobs", ["past_paper_id", "created_at"])

    # 3. questions
    op.create_table(
        "questions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("board_id", sa.Uuid(), sa.ForeignKey("education_boards.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("class_id", sa.Uuid(), sa.ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("subject_id", sa.Uuid(), sa.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), sa.ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True),
        sa.Column("topic_id", sa.Uuid(), sa.ForeignKey("topics.id", ondelete="SET NULL"), nullable=True),
        sa.Column("suggested_chapter_id", sa.Uuid(), sa.ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True),
        sa.Column("suggested_topic_id", sa.Uuid(), sa.ForeignKey("topics.id", ondelete="SET NULL"), nullable=True),
        sa.Column("mapping_confidence", sa.Float(), nullable=True),
        sa.Column("mapping_method", sa.String(length=80), nullable=True),
        sa.Column("question_text", sa.Text(), nullable=False),
        sa.Column(
            "question_type",
            sa.Enum(
                "mcq",
                "short_answer",
                "long_answer",
                "numerical",
                "fill_in_blank",
                "true_false",
                "matching",
                "other",
                name="question_type",
                native_enum=False,
            ),
            nullable=False,
            server_default="mcq",
        ),
        sa.Column(
            "difficulty_level",
            sa.Enum("easy", "medium", "hard", name="difficulty_level", native_enum=False),
            nullable=False,
            server_default="medium",
        ),
        sa.Column("marks", sa.Float(), nullable=True),
        sa.Column(
            "language",
            sa.Enum("english", "urdu", "roman_urdu", "mixed", name="question_language", native_enum=False),
            nullable=False,
            server_default="english",
        ),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("correct_answer", sa.Text(), nullable=True),
        sa.Column("has_diagram", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("diagram_note", sa.Text(), nullable=True),
        sa.Column(
            "source_type",
            sa.Enum(
                "past_paper",
                "admin_created",
                "ai_generated",
                "teacher_created",
                name="question_source_type",
                native_enum=False,
            ),
            nullable=False,
            server_default="admin_created",
        ),
        sa.Column("source_paper_id", sa.Uuid(), sa.ForeignKey("past_papers.id", ondelete="SET NULL"), nullable=True),
        sa.Column("source_year", sa.Integer(), nullable=True),
        sa.Column("source_page", sa.Integer(), nullable=True),
        sa.Column("source_section", sa.String(length=100), nullable=True),
        sa.Column("source_question_number", sa.String(length=40), nullable=True),
        sa.Column("source_book_id", sa.Uuid(), sa.ForeignKey("books.id", ondelete="SET NULL"), nullable=True),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column(
            "verification_status",
            sa.Enum("pending", "verified", "rejected", "archived", name="verification_status", native_enum=False),
            nullable=False,
            server_default="pending",
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("verified_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("marks IS NULL OR marks >= 0", name="questions_marks_non_negative"),
    )
    op.create_index(
        "ix_questions_academic_filter",
        "questions",
        ["board_id", "class_id", "subject_id", "verification_status", "is_active"],
    )
    op.create_index("ix_questions_chapter_topic", "questions", ["chapter_id", "topic_id"])
    op.create_index("ix_questions_content_hash", "questions", ["content_hash"])
    op.create_index("ix_questions_source_paper", "questions", ["source_paper_id"])

    # 4. question_options
    op.create_table(
        "question_options",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("question_id", sa.Uuid(), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("option_text", sa.Text(), nullable=False),
        sa.Column("option_label", sa.String(length=10), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_correct", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_question_options_question_order", "question_options", ["question_id", "display_order"])

    # 5. question_sources
    op.create_table(
        "question_sources",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("question_id", sa.Uuid(), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("past_paper_id", sa.Uuid(), sa.ForeignKey("past_papers.id", ondelete="CASCADE"), nullable=False),
        sa.Column("source_question_number", sa.String(length=40), nullable=True),
        sa.Column("source_page", sa.Integer(), nullable=True),
        sa.Column("source_section", sa.String(length=100), nullable=True),
        sa.Column("exam_year", sa.Integer(), nullable=True),
        sa.Column("marks", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "question_id",
            "past_paper_id",
            "source_question_number",
            name="uq_question_source_paper_qnum",
        ),
    )
    op.create_index("ix_question_sources_paper", "question_sources", ["past_paper_id"])
    op.create_index("ix_question_sources_question", "question_sources", ["question_id"])

    # 6. quizzes
    op.create_table(
        "quizzes",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("board_id", sa.Uuid(), sa.ForeignKey("education_boards.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("class_id", sa.Uuid(), sa.ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("subject_id", sa.Uuid(), sa.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), sa.ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True),
        sa.Column("topic_id", sa.Uuid(), sa.ForeignKey("topics.id", ondelete="SET NULL"), nullable=True),
        sa.Column(
            "quiz_type",
            sa.Enum(
                "chapter_quiz",
                "topic_quiz",
                "subject_practice",
                "past_paper_quiz",
                "mock_exam",
                "ai_practice",
                name="quiz_type",
                native_enum=False,
            ),
            nullable=False,
            server_default="chapter_quiz",
        ),
        sa.Column("exam_type", sa.String(length=60), nullable=True),
        sa.Column("paper_structure_json", sa.Text(), nullable=True),
        sa.Column("difficulty", sa.String(length=20), nullable=False, server_default="medium"),
        sa.Column("total_questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_marks", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("duration_minutes", sa.Integer(), nullable=True),
        sa.Column("is_timed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column(
            "status",
            sa.Enum("draft", "published", "archived", name="quiz_status", native_enum=False),
            nullable=False,
            server_default="draft",
        ),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_quizzes_academic_status", "quizzes", ["board_id", "class_id", "subject_id", "status"])

    # 7. quiz_questions
    op.create_table(
        "quiz_questions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("quiz_id", sa.Uuid(), sa.ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Uuid(), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("section_label", sa.String(length=80), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("marks", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("quiz_id", "question_id", name="uq_quiz_questions_quiz_question"),
    )
    op.create_index("ix_quiz_questions_quiz", "quiz_questions", ["quiz_id"])

    # 8. quiz_attempts
    op.create_table(
        "quiz_attempts",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("quiz_id", sa.Uuid(), sa.ForeignKey("quizzes.id", ondelete="SET NULL"), nullable=True),
        sa.Column("board_id", sa.Uuid(), sa.ForeignKey("education_boards.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("class_id", sa.Uuid(), sa.ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("subject_id", sa.Uuid(), sa.ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), sa.ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True),
        sa.Column("topic_id", sa.Uuid(), sa.ForeignKey("topics.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column(
            "attempt_type",
            sa.Enum(
                "practice",
                "chapter_quiz",
                "topic_quiz",
                "past_paper_mcq",
                "ai_generated_practice",
                "subjective_practice",
                "mock_exam",
                name="attempt_type",
                native_enum=False,
            ),
            nullable=False,
            server_default="practice",
        ),
        sa.Column("is_timed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("duration_limit_seconds", sa.Integer(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_answers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("incorrect_answers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("unanswered_questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_marks", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("obtained_marks", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("objective_total_marks", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("objective_obtained_marks", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("percentage", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column(
            "status",
            sa.Enum("in_progress", "submitted", "expired", name="attempt_status", native_enum=False),
            nullable=False,
            server_default="in_progress",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_quiz_attempts_student_started", "quiz_attempts", ["student_id", "started_at"])
    op.create_index("ix_quiz_attempts_student_status", "quiz_attempts", ["student_id", "status"])

    # 9. quiz_attempt_questions
    op.create_table(
        "quiz_attempt_questions",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("attempt_id", sa.Uuid(), sa.ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Uuid(), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("section_label", sa.String(length=80), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("marks", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("option_order_json", sa.Text(), nullable=True),
        sa.UniqueConstraint("attempt_id", "question_id", name="uq_attempt_questions_pair"),
    )
    op.create_index("ix_attempt_questions_attempt", "quiz_attempt_questions", ["attempt_id"])

    # 10. student_answers
    op.create_table(
        "student_answers",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("attempt_id", sa.Uuid(), sa.ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_id", sa.Uuid(), sa.ForeignKey("questions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("selected_option_id", sa.Uuid(), sa.ForeignKey("question_options.id", ondelete="SET NULL"), nullable=True),
        sa.Column("answer_text", sa.Text(), nullable=True),
        sa.Column("is_marked_for_review", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("is_correct", sa.Boolean(), nullable=True),
        sa.Column("obtained_marks", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("time_spent_seconds", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ai_indicative_feedback", sa.Text(), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("attempt_id", "question_id", name="uq_student_answers_attempt_question"),
    )
    op.create_index("ix_student_answers_attempt", "student_answers", ["attempt_id"])

    # 11. student_topic_performance
    op.create_table(
        "student_topic_performance",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column("student_id", sa.Uuid(), sa.ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("subject_id", sa.Uuid(), sa.ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chapter_id", sa.Uuid(), sa.ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True),
        sa.Column("topic_id", sa.Uuid(), sa.ForeignKey("topics.id", ondelete="CASCADE"), nullable=True),
        sa.Column("total_attempted", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_answers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("incorrect_answers", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("accuracy_percentage", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("last_attempted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("student_id", "topic_id", name="uq_student_topic_perf"),
    )
    op.create_index("ix_student_topic_perf_subject", "student_topic_performance", ["student_id", "subject_id"])


def downgrade() -> None:
    op.drop_table("student_topic_performance")
    op.drop_table("student_answers")
    op.drop_table("quiz_attempt_questions")
    op.drop_table("quiz_attempts")
    op.drop_table("quiz_questions")
    op.drop_table("quizzes")
    op.drop_table("question_sources")
    op.drop_table("question_options")
    op.drop_table("questions")
    op.drop_table("past_paper_processing_jobs")
    op.drop_table("topics")
