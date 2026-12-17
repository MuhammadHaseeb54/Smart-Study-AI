from datetime import date, datetime
import uuid

from pydantic import BaseModel, Field, field_validator

from app.models.student import PreferredLanguage, StudyMedium
from app.schemas.academic import (
    AcademicClassResponse,
    AcademicSessionResponse,
    EducationBoardResponse,
    SubjectResponse,
)


class StudentOnboardingRequest(BaseModel):
    board_id: uuid.UUID
    class_id: uuid.UUID
    academic_session_id: uuid.UUID
    medium: StudyMedium
    preferred_language: PreferredLanguage
    subject_ids: list[uuid.UUID] = Field(..., min_length=1, max_length=20)
    daily_study_minutes: int = Field(..., ge=15, le=720)
    target_marks: int | None = Field(default=None, ge=1, le=1200)
    exam_date: date | None = None

    @field_validator("subject_ids")
    @classmethod
    def deduplicate_subjects(cls, value: list[uuid.UUID]) -> list[uuid.UUID]:
        unique_ids = list(dict.fromkeys(value))
        if not unique_ids:
            raise ValueError("Please select at least one subject.")
        return unique_ids


class StudentProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    board_id: uuid.UUID | None = None
    class_id: uuid.UUID | None = None
    academic_session_id: uuid.UUID | None = None
    medium: StudyMedium | None = None
    preferred_language: PreferredLanguage | None = None
    subject_ids: list[uuid.UUID] | None = Field(default=None, min_length=1, max_length=20)
    daily_study_minutes: int | None = Field(default=None, ge=15, le=720)
    target_marks: int | None = Field(default=None, ge=1, le=1200)
    exam_date: date | None = None

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Full name must contain at least 2 characters.")
        return cleaned

    @field_validator("subject_ids")
    @classmethod
    def deduplicate_subjects(cls, value: list[uuid.UUID] | None) -> list[uuid.UUID] | None:
        if value is None:
            return None
        return list(dict.fromkeys(value))


class StudentProfileResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    full_name: str
    email: str
    board_id: uuid.UUID
    class_id: uuid.UUID
    academic_session_id: uuid.UUID | None
    board: EducationBoardResponse
    academic_class: AcademicClassResponse
    academic_session: AcademicSessionResponse | None
    medium: StudyMedium
    preferred_language: PreferredLanguage
    target_marks: int | None
    daily_study_minutes: int | None
    exam_date: date | None
    onboarding_completed: bool
    subjects: list[SubjectResponse]
    created_at: datetime
    updated_at: datetime


class StudentDashboardResponse(BaseModel):
    first_name: str
    full_name: str
    email: str
    onboarding_completed: bool
    profile_completion_percentage: int
    academic_class: AcademicClassResponse
    board: EducationBoardResponse
    academic_session: AcademicSessionResponse | None
    medium: StudyMedium
    preferred_language: PreferredLanguage
    daily_study_minutes: int | None
    target_marks: int | None
    exam_date: date | None
    days_until_exam: int | None
    subjects: list[SubjectResponse]
