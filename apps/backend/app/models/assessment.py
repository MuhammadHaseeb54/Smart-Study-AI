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
    from app.models.content import Book, Chapter, PastPaper
    from app.models.student import StudentProfile
    from app.models.user import User


def _enum_col(enum_cls: type[enum.Enum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        values_callable=lambda cls: [member.value for member in cls],
    )


class PastPaperProcessingStatus(str, enum.Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    OCR_PROCESSING = "OCR_processing"
    SEGMENTING = "segmenting"
    CLASSIFYING = "classifying"
    MAPPING = "mapping"
    NEEDS_REVIEW = "needs_review"
    VERIFIED = "verified"
    FAILED = "failed"


class QuestionType(str, enum.Enum):
    MCQ = "mcq"
    SHORT_ANSWER = "short_answer"
    LONG_ANSWER = "long_answer"
    NUMERICAL = "numerical"
    FILL_IN_BLANK = "fill_in_blank"
    TRUE_FALSE = "true_false"
    MATCHING = "matching"
    OTHER = "other"


class DifficultyLevel(str, enum.Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class QuestionLanguage(str, enum.Enum):
    ENGLISH = "english"
    URDU = "urdu"
    ROMAN_URDU = "roman_urdu"
    MIXED = "mixed"


class QuestionSourceType(str, enum.Enum):
    PAST_PAPER = "past_paper"
    ADMIN_CREATED = "admin_created"
    AI_GENERATED = "ai_generated"
    TEACHER_CREATED = "teacher_created"


class VerificationStatus(str, enum.Enum):
    PENDING = "pending"
    VERIFIED = "verified"
    REJECTED = "rejected"
    ARCHIVED = "archived"


class QuizType(str, enum.Enum):
    CHAPTER_QUIZ = "chapter_quiz"
    TOPIC_QUIZ = "topic_quiz"
    SUBJECT_PRACTICE = "subject_practice"
    PAST_PAPER_QUIZ = "past_paper_quiz"
    MOCK_EXAM = "mock_exam"
    AI_PRACTICE = "ai_practice"


class QuizStatus(str, enum.Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class AttemptType(str, enum.Enum):
    PRACTICE = "practice"
    CHAPTER_QUIZ = "chapter_quiz"
    TOPIC_QUIZ = "topic_quiz"
    PAST_PAPER_MCQ = "past_paper_mcq"
    AI_GENERATED_PRACTICE = "ai_generated_practice"
    SUBJECTIVE_PRACTICE = "subjective_practice"
    MOCK_EXAM = "mock_exam"


class AttemptStatus(str, enum.Enum):
    IN_PROGRESS = "in_progress"
    SUBMITTED = "submitted"
    EXPIRED = "expired"


class Topic(Base):
    __tablename__ = "topics"
    __table_args__ = (
        UniqueConstraint("chapter_id", "topic_name", name="uq_topics_chapter_name"),
        Index("ix_topics_subject_chapter", "subject_id", "chapter_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    chapter_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="CASCADE"), nullable=False, index=True
    )
    topic_name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter] = relationship("Chapter")


class PastPaperProcessingJob(Base):
    __tablename__ = "past_paper_processing_jobs"
    __table_args__ = (
        Index("ix_pp_jobs_paper_created", "past_paper_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    past_paper_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("past_papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[PastPaperProcessingStatus] = mapped_column(
        _enum_col(PastPaperProcessingStatus, "past_paper_processing_status"),
        default=PastPaperProcessingStatus.PENDING,
        nullable=False,
        index=True,
    )
    total_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extracted_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ocr_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extracted_questions_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    quality_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    triggered_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    past_paper: Mapped[PastPaper] = relationship("PastPaper")
    actor: Mapped[User | None] = relationship("User")


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = (
        Index(
            "ix_questions_academic_filter",
            "board_id",
            "class_id",
            "subject_id",
            "verification_status",
            "is_active",
        ),
        Index("ix_questions_chapter_topic", "chapter_id", "topic_id"),
        Index("ix_questions_content_hash", "content_hash"),
        CheckConstraint("marks IS NULL OR marks >= 0", name="questions_marks_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    board_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="RESTRICT"), nullable=False, index=True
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
        Uuid, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True
    )
    suggested_chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True
    )
    suggested_topic_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True
    )
    mapping_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    mapping_method: Mapped[str | None] = mapped_column(String(80), nullable=True)

    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    question_type: Mapped[QuestionType] = mapped_column(
        _enum_col(QuestionType, "question_type"),
        default=QuestionType.MCQ,
        nullable=False,
        index=True,
    )
    difficulty_level: Mapped[DifficultyLevel] = mapped_column(
        _enum_col(DifficultyLevel, "difficulty_level"),
        default=DifficultyLevel.MEDIUM,
        nullable=False,
        index=True,
    )
    marks: Mapped[float | None] = mapped_column(Float, nullable=True)
    language: Mapped[QuestionLanguage] = mapped_column(
        _enum_col(QuestionLanguage, "question_language"),
        default=QuestionLanguage.ENGLISH,
        nullable=False,
    )
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    correct_answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    has_diagram: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    diagram_note: Mapped[str | None] = mapped_column(Text, nullable=True)

    source_type: Mapped[QuestionSourceType] = mapped_column(
        _enum_col(QuestionSourceType, "question_source_type"),
        default=QuestionSourceType.ADMIN_CREATED,
        nullable=False,
        index=True,
    )
    source_paper_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("past_papers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source_year: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_section: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source_question_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    source_book_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("books.id", ondelete="SET NULL"), nullable=True
    )

    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    verification_status: Mapped[VerificationStatus] = mapped_column(
        _enum_col(VerificationStatus, "verification_status"),
        default=VerificationStatus.PENDING,
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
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

    board: Mapped[EducationBoard] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass] = relationship("AcademicClass")
    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter", foreign_keys=[chapter_id])
    topic: Mapped[Topic | None] = relationship("Topic", foreign_keys=[topic_id])
    suggested_chapter: Mapped[Chapter | None] = relationship(
        "Chapter", foreign_keys=[suggested_chapter_id]
    )
    suggested_topic: Mapped[Topic | None] = relationship("Topic", foreign_keys=[suggested_topic_id])
    source_paper: Mapped[PastPaper | None] = relationship("PastPaper")
    source_book: Mapped[Book | None] = relationship("Book")
    options: Mapped[list[QuestionOption]] = relationship(
        "QuestionOption",
        back_populates="question",
        order_by="QuestionOption.display_order.asc()",
        cascade="all, delete-orphan",
    )
    sources: Mapped[list[QuestionSource]] = relationship(
        "QuestionSource",
        back_populates="question",
        cascade="all, delete-orphan",
    )


class QuestionOption(Base):
    __tablename__ = "question_options"
    __table_args__ = (
        Index("ix_question_options_question_order", "question_id", "display_order"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    option_text: Mapped[str] = mapped_column(Text, nullable=False)
    option_label: Mapped[str] = mapped_column(String(10), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    question: Mapped[Question] = relationship("Question", back_populates="options")


class QuestionSource(Base):
    __tablename__ = "question_sources"
    __table_args__ = (
        UniqueConstraint(
            "question_id",
            "past_paper_id",
            "source_question_number",
            name="uq_question_source_paper_qnum",
        ),
        Index("ix_question_sources_paper", "past_paper_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    past_paper_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("past_papers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_question_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    source_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_section: Mapped[str | None] = mapped_column(String(100), nullable=True)
    exam_year: Mapped[int | None] = mapped_column(Integer, nullable=True, index=True)
    marks: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    question: Mapped[Question] = relationship("Question", back_populates="sources")
    past_paper: Mapped[PastPaper] = relationship("PastPaper")


class Quiz(Base):
    __tablename__ = "quizzes"
    __table_args__ = (
        Index("ix_quizzes_academic_status", "board_id", "class_id", "subject_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    board_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="RESTRICT"), nullable=False, index=True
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
        Uuid, ForeignKey("topics.id", ondelete="SET NULL"), nullable=True, index=True
    )
    quiz_type: Mapped[QuizType] = mapped_column(
        _enum_col(QuizType, "quiz_type"),
        default=QuizType.CHAPTER_QUIZ,
        nullable=False,
        index=True,
    )
    exam_type: Mapped[str | None] = mapped_column(String(60), nullable=True)
    paper_structure_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    difficulty: Mapped[str] = mapped_column(String(20), default="medium", nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_marks: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_timed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[QuizStatus] = mapped_column(
        _enum_col(QuizStatus, "quiz_status"),
        default=QuizStatus.DRAFT,
        nullable=False,
        index=True,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    board: Mapped[EducationBoard] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass] = relationship("AcademicClass")
    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter")
    topic: Mapped[Topic | None] = relationship("Topic")
    quiz_questions: Mapped[list[QuizQuestion]] = relationship(
        "QuizQuestion",
        back_populates="quiz",
        order_by="QuizQuestion.display_order.asc()",
        cascade="all, delete-orphan",
    )


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"
    __table_args__ = (
        UniqueConstraint("quiz_id", "question_id", name="uq_quiz_questions_quiz_question"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    quiz_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("quizzes.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    section_label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    marks: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    quiz: Mapped[Quiz] = relationship("Quiz", back_populates="quiz_questions")
    question: Mapped[Question] = relationship("Question")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"
    __table_args__ = (
        Index("ix_quiz_attempts_student_started", "student_id", "started_at"),
        Index("ix_quiz_attempts_student_status", "student_id", "status"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    quiz_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("quizzes.id", ondelete="SET NULL"), nullable=True, index=True
    )
    board_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="RESTRICT"), nullable=False
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False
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
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    attempt_type: Mapped[AttemptType] = mapped_column(
        _enum_col(AttemptType, "attempt_type"),
        default=AttemptType.PRACTICE,
        nullable=False,
        index=True,
    )
    is_timed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    duration_limit_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_questions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_answers: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    incorrect_answers: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    unanswered_questions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_marks: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    obtained_marks: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    objective_total_marks: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    objective_obtained_marks: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    percentage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[AttemptStatus] = mapped_column(
        _enum_col(AttemptStatus, "attempt_status"),
        default=AttemptStatus.IN_PROGRESS,
        nullable=False,
        index=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    quiz: Mapped[Quiz | None] = relationship("Quiz")
    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter")
    topic: Mapped[Topic | None] = relationship("Topic")
    attempt_questions: Mapped[list[QuizAttemptQuestion]] = relationship(
        "QuizAttemptQuestion",
        back_populates="attempt",
        order_by="QuizAttemptQuestion.display_order.asc()",
        cascade="all, delete-orphan",
    )
    answers: Mapped[list[StudentAnswer]] = relationship(
        "StudentAnswer",
        back_populates="attempt",
        cascade="all, delete-orphan",
    )


class QuizAttemptQuestion(Base):
    __tablename__ = "quiz_attempt_questions"
    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id", name="uq_attempt_questions_pair"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    section_label: Mapped[str | None] = mapped_column(String(80), nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    marks: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    option_order_json: Mapped[str | None] = mapped_column(Text, nullable=True)

    attempt: Mapped[QuizAttempt] = relationship("QuizAttempt", back_populates="attempt_questions")
    question: Mapped[Question] = relationship("Question")


class StudentAnswer(Base):
    __tablename__ = "student_answers"
    __table_args__ = (
        UniqueConstraint("attempt_id", "question_id", name="uq_student_answers_attempt_question"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    attempt_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("quiz_attempts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    question_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("questions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    selected_option_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("question_options.id", ondelete="SET NULL"), nullable=True
    )
    answer_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_marked_for_review: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    obtained_marks: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    time_spent_seconds: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ai_indicative_feedback: Mapped[str | None] = mapped_column(Text, nullable=True)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    attempt: Mapped[QuizAttempt] = relationship("QuizAttempt", back_populates="answers")
    question: Mapped[Question] = relationship("Question")
    selected_option: Mapped[QuestionOption | None] = relationship("QuestionOption")


class StudentTopicPerformance(Base):
    __tablename__ = "student_topic_performance"
    __table_args__ = (
        UniqueConstraint("student_id", "topic_id", name="uq_student_topic_perf"),
        Index("ix_student_topic_perf_subject", "student_id", "subject_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    topic_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("topics.id", ondelete="CASCADE"), nullable=True, index=True
    )
    total_attempted: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_answers: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    incorrect_answers: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    accuracy_percentage: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    last_attempted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter")
    topic: Mapped[Topic | None] = relationship("Topic")
