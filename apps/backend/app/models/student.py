from __future__ import annotations

from datetime import date, datetime
import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.security import utc_now

if TYPE_CHECKING:
    from app.models.academic import AcademicClass, AcademicSession, EducationBoard, Subject
    from app.models.user import User


class StudyMedium(str, enum.Enum):
    ENGLISH = "english"
    URDU = "urdu"


class PreferredLanguage(str, enum.Enum):
    ENGLISH = "english"
    URDU = "urdu"
    ROMAN_URDU = "roman_urdu"


class StudentProfile(Base):
    __tablename__ = "student_profiles"
    __table_args__ = (
        Index("ix_student_profiles_cohort", "board_id", "class_id", "academic_session_id"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True
    )
    board_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("education_boards.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    class_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("classes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    academic_session_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid, ForeignKey("academic_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    medium: Mapped[StudyMedium] = mapped_column(
        Enum(
            StudyMedium,
            name="study_medium",
            native_enum=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    preferred_language: Mapped[PreferredLanguage] = mapped_column(
        Enum(
            PreferredLanguage,
            name="preferred_language",
            native_enum=False,
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
        ),
        nullable=False,
    )
    target_marks: Mapped[int | None] = mapped_column(Integer, nullable=True)
    daily_study_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    exam_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    onboarding_completed: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    user: Mapped[User] = relationship("User", back_populates="student_profile")
    board: Mapped[EducationBoard] = relationship("EducationBoard")
    academic_class: Mapped[AcademicClass] = relationship("AcademicClass")
    academic_session: Mapped[AcademicSession | None] = relationship("AcademicSession")
    student_subjects: Mapped[list[StudentSubject]] = relationship(
        "StudentSubject",
        back_populates="student_profile",
        cascade="all, delete-orphan",
    )


class StudentSubject(Base):
    __tablename__ = "student_subjects"
    __table_args__ = (
        UniqueConstraint("student_id", "subject_id", name="uq_student_subjects_student_subject"),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("student_profiles.id", ondelete="CASCADE"), nullable=False, index=True
    )
    subject_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("subjects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )

    student_profile: Mapped[StudentProfile] = relationship(
        "StudentProfile", back_populates="student_subjects"
    )
    subject: Mapped[Subject] = relationship("Subject")
