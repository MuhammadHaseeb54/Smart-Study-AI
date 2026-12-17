from __future__ import annotations

from datetime import datetime
import enum
import json
from typing import TYPE_CHECKING, Any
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
    TypeDecorator,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utc_now
from app.models.student import PreferredLanguage

if TYPE_CHECKING:
    from app.models.academic import AcademicClass, AcademicSession, EducationBoard, Subject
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


class EmbeddingVector(TypeDecorator[list[float]]):
    """Dual-dialect vector column: native pgvector VECTOR(dim) on PostgreSQL, JSON TEXT on SQLite."""

    impl = Text
    cache_ok = True

    def __init__(self, dim: int = 384) -> None:
        super().__init__()
        self.dim = dim

    def load_dialect_impl(self, dialect: Any) -> Any:
        if dialect.name == "postgresql":
            from pgvector.sqlalchemy import Vector

            return dialect.type_descriptor(Vector(self.dim))
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value: list[float] | None, dialect: Any) -> Any:
        if value is None:
            return None
        as_floats = [float(x) for x in value]
        if dialect.name == "postgresql":
            return as_floats
        return json.dumps(as_floats)

    def process_result_value(self, value: Any, dialect: Any) -> list[float] | None:
        if value is None:
            return None
        if isinstance(value, str):
            return [float(x) for x in json.loads(value)]
        return [float(x) for x in value]


class DocumentProcessingStatus(str, enum.Enum):
    PENDING = "pending"
    EXTRACTING = "extracting"
    OCR_PROCESSING = "OCR_processing"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    INDEXED = "indexed"
    FAILED = "failed"
    NEEDS_REVIEW = "needs_review"


class AiMessageRole(str, enum.Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class AiResponseStatus(str, enum.Enum):
    COMPLETED = "completed"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    PROVIDER_ERROR = "provider_error"


class AiGroundingStatus(str, enum.Enum):
    TEXTBOOK_GROUNDED = "textbook_grounded"
    PARTIALLY_GROUNDED = "partially_grounded"
    GENERAL_FALLBACK = "general_fallback"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    NOT_APPLICABLE = "not_applicable"


class AiTutorMode(str, enum.Enum):
    EXPLAIN = "explain"
    BEGINNER = "beginner"
    CHAPTER_SUMMARY = "chapter_summary"
    NUMERICAL = "numerical"
    EXAMPLES = "examples"
    KEY_TERMS = "key_terms"


class AiFeedbackType(str, enum.Enum):
    HELPFUL = "helpful"
    NOT_HELPFUL = "not_helpful"
    INCORRECT = "incorrect"
    IRRELEVANT = "irrelevant"
    MISSING_EXPLANATION = "missing_explanation"
    NOT_UNDERSTANDABLE = "not_understandable"
    MISSING_TEXTBOOK_REFERENCE = "missing_textbook_reference"


class AiIndexedResource(Base):
    """Tracks AI RAG indexing state, versioning, quality diagnostics, and admin retrieval toggle."""

    __tablename__ = "ai_indexed_resources"
    __table_args__ = (
        UniqueConstraint("resource_type", "resource_id", name="uq_ai_indexed_resource"),
        Index("ix_ai_indexed_resources_status", "processing_status", "ai_enabled"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    resource_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    file_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    current_version: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    embedding_model: Mapped[str | None] = mapped_column(String(150), nullable=True)
    processing_status: Mapped[DocumentProcessingStatus] = mapped_column(
        _enum_col(DocumentProcessingStatus, "document_processing_status"),
        default=DocumentProcessingStatus.PENDING,
        nullable=False,
        index=True,
    )
    ai_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    chunk_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    extracted_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    ocr_pages: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    quality_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    jobs: Mapped[list[DocumentProcessingJob]] = relationship(
        "DocumentProcessingJob",
        back_populates="indexed_resource",
        order_by="DocumentProcessingJob.created_at.desc()",
        cascade="all, delete-orphan",
    )
    chunks: Mapped[list[DocumentChunk]] = relationship(
        "DocumentChunk",
        back_populates="indexed_resource",
        cascade="all, delete-orphan",
    )


class DocumentProcessingJob(Base):
    __tablename__ = "document_processing_jobs"
    __table_args__ = (
        Index("ix_doc_jobs_resource_lookup", "resource_type", "resource_id", "created_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    indexed_resource_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("ai_indexed_resources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    document_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    job_status: Mapped[DocumentProcessingStatus] = mapped_column(
        _enum_col(DocumentProcessingStatus, "document_processing_status"),
        default=DocumentProcessingStatus.PENDING,
        nullable=False,
        index=True,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    triggered_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    indexed_resource: Mapped[AiIndexedResource] = relationship(
        "AiIndexedResource", back_populates="jobs"
    )
    actor: Mapped[User | None] = relationship("User")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"
    __table_args__ = (
        UniqueConstraint(
            "document_id",
            "document_version",
            "chunk_index",
            name="uq_document_chunks_doc_ver_idx",
        ),
        Index(
            "ix_document_chunks_academic_scope",
            "board_id",
            "class_id",
            "subject_id",
            "is_active",
        ),
        Index("ix_document_chunks_chapter_active", "chapter_id", "is_active"),
        CheckConstraint("chunk_index >= 0", name="document_chunks_index_non_negative"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    indexed_resource_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("ai_indexed_resources.id", ondelete="CASCADE"), nullable=False, index=True
    )
    document_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    document_version: Mapped[int] = mapped_column(Integer, nullable=False)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    book_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("books.id", ondelete="CASCADE"), nullable=True, index=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    board_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    academic_session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("academic_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    page_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section_heading: Mapped[str | None] = mapped_column(String(255), nullable=True)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False)
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    token_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    embedding: Mapped[list[float] | None] = mapped_column(EmbeddingVector(384), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    indexed_resource: Mapped[AiIndexedResource] = relationship(
        "AiIndexedResource", back_populates="chunks"
    )
    book: Mapped[Book | None] = relationship("Book")
    chapter: Mapped[Chapter | None] = relationship("Chapter")
    board: Mapped[EducationBoard] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass] = relationship("AcademicClass")
    subject: Mapped[Subject] = relationship("Subject")
    academic_session: Mapped[AcademicSession | None] = relationship("AcademicSession")


class AiConversation(Base):
    __tablename__ = "ai_conversations"
    __table_args__ = (
        Index("ix_ai_conversations_student_last_msg", "student_id", "last_message_at"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    board_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="RESTRICT"), nullable=False
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False
    )
    subject_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True, index=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    preferred_language: Mapped[PreferredLanguage] = mapped_column(
        _enum_col(PreferredLanguage, "preferred_language"),
        default=PreferredLanguage.ENGLISH,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )
    last_message_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    subject: Mapped[Subject | None] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter")
    messages: Mapped[list[AiMessage]] = relationship(
        "AiMessage",
        back_populates="conversation",
        order_by="AiMessage.created_at.asc()",
        cascade="all, delete-orphan",
    )


class AiMessage(Base):
    __tablename__ = "ai_messages"
    __table_args__ = (Index("ix_ai_messages_conv_created", "conversation_id", "created_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[AiMessageRole] = mapped_column(
        _enum_col(AiMessageRole, "ai_message_role"), nullable=False
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    tutor_mode: Mapped[AiTutorMode] = mapped_column(
        _enum_col(AiTutorMode, "ai_tutor_mode"),
        default=AiTutorMode.EXPLAIN,
        nullable=False,
    )
    response_language: Mapped[PreferredLanguage] = mapped_column(
        _enum_col(PreferredLanguage, "preferred_language"),
        default=PreferredLanguage.ENGLISH,
        nullable=False,
    )
    grounding_status: Mapped[AiGroundingStatus] = mapped_column(
        _enum_col(AiGroundingStatus, "ai_grounding_status"),
        default=AiGroundingStatus.NOT_APPLICABLE,
        nullable=False,
    )
    response_status: Mapped[AiResponseStatus] = mapped_column(
        _enum_col(AiResponseStatus, "ai_response_status"),
        default=AiResponseStatus.COMPLETED,
        nullable=False,
    )
    follow_up_suggestions_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    token_usage: Mapped[int | None] = mapped_column(Integer, nullable=True)
    model_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    conversation: Mapped[AiConversation] = relationship(
        "AiConversation", back_populates="messages"
    )
    sources: Mapped[list[AiMessageSource]] = relationship(
        "AiMessageSource",
        back_populates="message",
        order_by="AiMessageSource.relevance_score.desc()",
        cascade="all, delete-orphan",
    )
    feedback_entries: Mapped[list[AiMessageFeedback]] = relationship(
        "AiMessageFeedback",
        back_populates="message",
        cascade="all, delete-orphan",
    )


class AiMessageSource(Base):
    __tablename__ = "ai_message_sources"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("ai_messages.id", ondelete="CASCADE"), nullable=False, index=True
    )
    document_chunk_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("document_chunks.id", ondelete="SET NULL"), nullable=True
    )
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    resource_title: Mapped[str] = mapped_column(String(255), nullable=False)
    book_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("books.id", ondelete="SET NULL"), nullable=True
    )
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True
    )
    chapter_title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    page_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    relevance_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    snippet: Mapped[str | None] = mapped_column(Text, nullable=True)

    message: Mapped[AiMessage] = relationship("AiMessage", back_populates="sources")


class AiMessageFeedback(Base):
    __tablename__ = "ai_message_feedback"
    __table_args__ = (
        UniqueConstraint("student_id", "message_id", name="uq_ai_feedback_student_message"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    message_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("ai_messages.id", ondelete="CASCADE"), nullable=False, index=True
    )
    feedback_type: Mapped[AiFeedbackType] = mapped_column(
        _enum_col(AiFeedbackType, "ai_feedback_type"), nullable=False, index=True
    )
    optional_comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")
    message: Mapped[AiMessage] = relationship("AiMessage", back_populates="feedback_entries")
