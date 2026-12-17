from __future__ import annotations

from datetime import datetime
import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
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
    from app.models.academic import AcademicClass, AcademicSession, EducationBoard, Subject
    from app.models.student import StudentProfile
    from app.models.user import User


def _enum_col(enum_cls: type[enum.Enum], name: str) -> Enum:
    return Enum(
        enum_cls,
        name=name,
        native_enum=False,
        values_callable=lambda cls: [member.value for member in cls],
    )


class ContentStatus(str, enum.Enum):
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    PUBLISHED = "published"
    ARCHIVED = "archived"


class ContentLanguage(str, enum.Enum):
    ENGLISH = "english"
    URDU = "urdu"


class CopyrightStatus(str, enum.Enum):
    OFFICIAL_OPEN = "official_open"
    LICENSED = "licensed"
    PUBLIC_DOMAIN = "public_domain"
    PERMISSION_GRANTED = "permission_granted"
    PENDING_VERIFICATION = "pending_verification"


class MaterialType(str, enum.Enum):
    CHAPTER_NOTES = "chapter_notes"
    STUDY_GUIDE = "study_guide"
    IMPORTANT_QUESTIONS = "important_questions"
    SOLVED_EXERCISES = "solved_exercises"
    REVISION_NOTES = "revision_notes"
    OTHER = "other"


class ExamType(str, enum.Enum):
    ANNUAL = "annual"
    SUPPLEMENTARY = "supplementary"
    OTHER = "other"


class PaperType(str, enum.Enum):
    OBJECTIVE = "objective"
    SUBJECTIVE = "subjective"
    COMBINED = "combined"


class ResourceType(str, enum.Enum):
    BOOK = "book"
    LEARNING_MATERIAL = "learning_material"
    PAST_PAPER = "past_paper"
    MODEL_PAPER = "model_paper"
    PAIRING_SCHEME = "pairing_scheme"


class Book(Base):
    __tablename__ = "books"
    __table_args__ = (
        Index("ix_books_academic_filter", "board_id", "class_id", "subject_id", "status"),
        CheckConstraint("file_size > 0", name="books_file_size_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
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
    academic_session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("academic_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    language: Mapped[ContentLanguage] = mapped_column(
        _enum_col(ContentLanguage, "content_language"),
        default=ContentLanguage.ENGLISH,
        nullable=False,
        index=True,
    )
    edition: Mapped[str | None] = mapped_column(String(100), nullable=True)
    publisher: Mapped[str | None] = mapped_column(String(200), nullable=True)
    author: Mapped[str | None] = mapped_column(String(200), nullable=True)
    cover_image_key: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False, default="application/pdf")
    total_pages: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    copyright_status: Mapped[CopyrightStatus] = mapped_column(
        _enum_col(CopyrightStatus, "copyright_status"),
        default=CopyrightStatus.PENDING_VERIFICATION,
        nullable=False,
    )
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    download_allowed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[ContentStatus] = mapped_column(
        _enum_col(ContentStatus, "content_status"),
        default=ContentStatus.DRAFT,
        nullable=False,
        index=True,
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    published_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    board: Mapped[EducationBoard] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass] = relationship("AcademicClass")
    subject: Mapped[Subject] = relationship("Subject")
    academic_session: Mapped[AcademicSession | None] = relationship("AcademicSession")
    uploader: Mapped[User] = relationship("User", foreign_keys=[uploaded_by])
    publisher_user: Mapped[User | None] = relationship("User", foreign_keys=[published_by])
    chapters: Mapped[list[Chapter]] = relationship(
        "Chapter",
        back_populates="book",
        order_by="Chapter.display_order.asc()",
        cascade="all, delete-orphan",
    )


class Chapter(Base):
    __tablename__ = "chapters"
    __table_args__ = (
        Index("ix_chapters_book_order", "book_id", "display_order"),
        CheckConstraint(
            "start_page IS NULL OR start_page >= 1", name="chapters_start_page_positive"
        ),
        CheckConstraint(
            "end_page IS NULL OR start_page IS NULL OR end_page >= start_page",
            name="chapters_page_range_valid",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    book_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("books.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    chapter_number: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    end_page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    book: Mapped[Book] = relationship("Book", back_populates="chapters")
    learning_materials: Mapped[list[LearningMaterial]] = relationship(
        "LearningMaterial", back_populates="chapter"
    )


class LearningMaterial(Base):
    __tablename__ = "learning_materials"
    __table_args__ = (
        Index("ix_materials_academic_filter", "board_id", "class_id", "subject_id", "status"),
        CheckConstraint("file_size > 0", name="materials_file_size_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    material_type: Mapped[MaterialType] = mapped_column(
        _enum_col(MaterialType, "material_type"),
        default=MaterialType.CHAPTER_NOTES,
        nullable=False,
        index=True,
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
    chapter_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("chapters.id", ondelete="SET NULL"), nullable=True, index=True
    )
    academic_session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("academic_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    language: Mapped[ContentLanguage] = mapped_column(
        _enum_col(ContentLanguage, "content_language"),
        default=ContentLanguage.ENGLISH,
        nullable=False,
        index=True,
    )
    file_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False, default="application/pdf")
    source_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    copyright_status: Mapped[CopyrightStatus] = mapped_column(
        _enum_col(CopyrightStatus, "copyright_status"),
        default=CopyrightStatus.PENDING_VERIFICATION,
        nullable=False,
    )
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    download_allowed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[ContentStatus] = mapped_column(
        _enum_col(ContentStatus, "content_status"),
        default=ContentStatus.DRAFT,
        nullable=False,
        index=True,
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    published_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    board: Mapped[EducationBoard] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass] = relationship("AcademicClass")
    subject: Mapped[Subject] = relationship("Subject")
    chapter: Mapped[Chapter | None] = relationship("Chapter", back_populates="learning_materials")
    academic_session: Mapped[AcademicSession | None] = relationship("AcademicSession")
    uploader: Mapped[User] = relationship("User", foreign_keys=[uploaded_by])
    publisher_user: Mapped[User | None] = relationship("User", foreign_keys=[published_by])


class PastPaper(Base):
    __tablename__ = "past_papers"
    __table_args__ = (
        Index(
            "ix_past_papers_filter",
            "board_id",
            "class_id",
            "subject_id",
            "exam_year",
            "status",
        ),
        CheckConstraint("file_size > 0", name="past_papers_file_size_positive"),
        CheckConstraint("exam_year >= 1980 AND exam_year <= 2100", name="past_papers_year_range"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    board_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    exam_year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    exam_type: Mapped[ExamType] = mapped_column(
        _enum_col(ExamType, "exam_type"),
        default=ExamType.ANNUAL,
        nullable=False,
        index=True,
    )
    session: Mapped[str | None] = mapped_column(String(80), nullable=True)
    paper_type: Mapped[PaperType] = mapped_column(
        _enum_col(PaperType, "paper_type"),
        default=PaperType.COMBINED,
        nullable=False,
        index=True,
    )
    language: Mapped[ContentLanguage] = mapped_column(
        _enum_col(ContentLanguage, "content_language"),
        default=ContentLanguage.ENGLISH,
        nullable=False,
        index=True,
    )
    file_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False, default="application/pdf")
    total_marks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    copyright_status: Mapped[CopyrightStatus] = mapped_column(
        _enum_col(CopyrightStatus, "copyright_status"),
        default=CopyrightStatus.PENDING_VERIFICATION,
        nullable=False,
    )
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    download_allowed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[ContentStatus] = mapped_column(
        _enum_col(ContentStatus, "content_status"),
        default=ContentStatus.DRAFT,
        nullable=False,
        index=True,
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    published_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    board: Mapped[EducationBoard] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass] = relationship("AcademicClass")
    subject: Mapped[Subject] = relationship("Subject")
    uploader: Mapped[User] = relationship("User", foreign_keys=[uploaded_by])
    publisher_user: Mapped[User | None] = relationship("User", foreign_keys=[published_by])


class ModelPaper(Base):
    __tablename__ = "model_papers"
    __table_args__ = (
        Index("ix_model_papers_filter", "board_id", "class_id", "subject_id", "status"),
        CheckConstraint("file_size > 0", name="model_papers_file_size_positive"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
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
    paper_type: Mapped[PaperType] = mapped_column(
        _enum_col(PaperType, "paper_type"),
        default=PaperType.COMBINED,
        nullable=False,
    )
    language: Mapped[ContentLanguage] = mapped_column(
        _enum_col(ContentLanguage, "content_language"),
        default=ContentLanguage.ENGLISH,
        nullable=False,
        index=True,
    )
    total_marks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    file_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False, default="application/pdf")
    source_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    copyright_status: Mapped[CopyrightStatus] = mapped_column(
        _enum_col(CopyrightStatus, "copyright_status"),
        default=CopyrightStatus.PENDING_VERIFICATION,
        nullable=False,
    )
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    download_allowed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[ContentStatus] = mapped_column(
        _enum_col(ContentStatus, "content_status"),
        default=ContentStatus.DRAFT,
        nullable=False,
        index=True,
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    published_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    board: Mapped[EducationBoard] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass] = relationship("AcademicClass")
    subject: Mapped[Subject] = relationship("Subject")
    academic_session: Mapped[AcademicSession | None] = relationship("AcademicSession")
    uploader: Mapped[User] = relationship("User", foreign_keys=[uploaded_by])
    publisher_user: Mapped[User | None] = relationship("User", foreign_keys=[published_by])


class PairingScheme(Base):
    __tablename__ = "pairing_schemes"
    __table_args__ = (
        Index("ix_pairing_schemes_filter", "board_id", "class_id", "subject_id", "status"),
        CheckConstraint("file_size > 0", name="pairing_schemes_file_size_positive"),
        CheckConstraint(
            "scheme_year >= 2000 AND scheme_year <= 2100", name="pairing_schemes_year_range"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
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
    scheme_year: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    language: Mapped[ContentLanguage] = mapped_column(
        _enum_col(ContentLanguage, "content_language"),
        default=ContentLanguage.ENGLISH,
        nullable=False,
        index=True,
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    file_key: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_size: Mapped[int] = mapped_column(BigInteger, nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False, default="application/pdf")
    source_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    copyright_status: Mapped[CopyrightStatus] = mapped_column(
        _enum_col(CopyrightStatus, "copyright_status"),
        default=CopyrightStatus.PENDING_VERIFICATION,
        nullable=False,
    )
    attribution: Mapped[str | None] = mapped_column(Text, nullable=True)
    download_allowed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    status: Mapped[ContentStatus] = mapped_column(
        _enum_col(ContentStatus, "content_status"),
        default=ContentStatus.DRAFT,
        nullable=False,
        index=True,
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    published_by: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    board: Mapped[EducationBoard] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass] = relationship("AcademicClass")
    subject: Mapped[Subject] = relationship("Subject")
    academic_session: Mapped[AcademicSession | None] = relationship("AcademicSession")
    uploader: Mapped[User] = relationship("User", foreign_keys=[uploaded_by])
    publisher_user: Mapped[User | None] = relationship("User", foreign_keys=[published_by])


class StudentBookmark(Base):
    __tablename__ = "student_bookmarks"
    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "resource_type",
            "resource_id",
            name="uq_student_bookmarks_student_resource",
        ),
        Index("ix_student_bookmarks_lookup", "student_id", "resource_type"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    resource_type: Mapped[ResourceType] = mapped_column(
        _enum_col(ResourceType, "resource_type"),
        nullable=False,
    )
    resource_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship("StudentProfile")


class ContentAuditLog(Base):
    __tablename__ = "content_audit_logs"
    __table_args__ = (Index("ix_content_audit_resource", "resource_type", "resource_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    resource_type: Mapped[str] = mapped_column(String(50), nullable=False)
    resource_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    details: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )

    actor: Mapped[User] = relationship("User")
