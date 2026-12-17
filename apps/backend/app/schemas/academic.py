from datetime import date, datetime
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class EducationBoardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    code: str
    authority_type: str
    is_active: bool


class EducationBoardCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    code: str = Field(..., min_length=2, max_length=50)
    authority_type: str = Field(default="BISE", min_length=2, max_length=100)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper().replace(" ", "_")

    @field_validator("name", "authority_type")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return " ".join(value.strip().split())


class EducationBoardUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=150)
    code: str | None = Field(default=None, min_length=2, max_length=50)
    authority_type: str | None = Field(default=None, min_length=2, max_length=100)
    is_active: bool | None = None

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str | None) -> str | None:
        return value.strip().upper().replace(" ", "_") if value is not None else None


class AcademicSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    start_date: date | None
    end_date: date | None
    is_active: bool


class AcademicSessionCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    start_date: date | None = None
    end_date: date | None = None
    is_active: bool = True

    @model_validator(mode="after")
    def validate_dates(self) -> "AcademicSessionCreate":
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("End date cannot be earlier than start date.")
        return self


class AcademicSessionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    start_date: date | None = None
    end_date: date | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "AcademicSessionUpdate":
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("End date cannot be earlier than start date.")
        return self


class AcademicClassResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    grade_number: int
    is_active: bool


class AcademicClassCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    grade_number: int = Field(..., ge=1, le=12)
    is_active: bool = True


class AcademicClassUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    grade_number: int | None = Field(default=None, ge=1, le=12)
    is_active: bool | None = None


class SubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    class_id: uuid.UUID
    board_id: uuid.UUID | None
    name: str
    code: str | None
    is_active: bool


class SubjectCreate(BaseModel):
    class_id: uuid.UUID
    board_id: uuid.UUID | None = None
    name: str = Field(..., min_length=2, max_length=150)
    code: str | None = Field(default=None, max_length=50)
    is_active: bool = True

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return " ".join(value.strip().split())

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        return cleaned or None


class SubjectUpdate(BaseModel):
    class_id: uuid.UUID | None = None
    board_id: uuid.UUID | None = None
    clear_board_id: bool = False
    name: str | None = Field(default=None, min_length=2, max_length=150)
    code: str | None = Field(default=None, max_length=50)
    is_active: bool | None = None


class ClassStudentCount(BaseModel):
    class_id: uuid.UUID
    class_name: str
    grade_number: int
    student_count: int


class AdminStudentSummary(BaseModel):
    id: uuid.UUID
    full_name: str
    email: str
    is_active: bool
    is_verified: bool
    onboarding_completed: bool
    class_name: str | None = None
    board_name: str | None = None
    session_name: str | None = None
    subjects_count: int = 0
    created_at: datetime


class AdminDashboardStats(BaseModel):
    total_students: int
    active_students: int
    onboarded_students: int
    total_boards: int
    active_boards: int
    total_classes: int
    total_sessions: int
    total_subjects: int
    students_by_class: list[ClassStudentCount]
    recent_students: list[AdminStudentSummary]
