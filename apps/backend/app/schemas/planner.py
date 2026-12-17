from __future__ import annotations

from datetime import date, datetime, time
from typing import Literal
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.planner import (
    ChapterProgressStatus,
    DailyGoalStatus,
    NotificationType,
    RevisionFrequency,
    StudyPlanStatus,
    StudySessionStatus,
    StudyTaskStatus,
    StudyTaskType,
)
from app.models.student import PreferredLanguage, StudyMedium
from app.schemas.academic import (
    AcademicClassResponse,
    AcademicSessionResponse,
    EducationBoardResponse,
    SubjectResponse,
)

WeekdayKey = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
WEEKDAY_ORDER: tuple[WeekdayKey, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def _time_to_minutes(value: time) -> int:
    return value.hour * 60 + value.minute


# -----------------------------------------------------------------------------
# Study Preferences
# -----------------------------------------------------------------------------
class PrioritySubjectConfigSchema(BaseModel):
    subject_id: uuid.UUID
    subject_name: str | None = None
    priority_level: int = Field(default=1, ge=1, le=3)
    self_estimated_difficulty: int = Field(default=3, ge=1, le=5)


class PrioritySubjectInput(BaseModel):
    subject_id: uuid.UUID
    priority_level: int = Field(default=1, ge=1, le=3)
    self_estimated_difficulty: int = Field(default=3, ge=1, le=5)


class StudyPreferencesResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    daily_target_minutes: int
    preferred_start_time: time
    preferred_end_time: time
    preferred_session_minutes: int
    break_duration_minutes: int
    study_days: list[WeekdayKey]
    revision_frequency: RevisionFrequency
    timezone: str
    exam_date: date | None
    min_streak_minutes: int
    notifications_enabled: bool
    priority_subjects: list[PrioritySubjectConfigSchema]
    created_at: datetime
    updated_at: datetime


class StudyPreferencesUpdateRequest(BaseModel):
    daily_target_minutes: int = Field(..., ge=15, le=720)
    preferred_start_time: time
    preferred_end_time: time
    preferred_session_minutes: int = Field(..., ge=15, le=180)
    break_duration_minutes: int = Field(..., ge=0, le=60)
    study_days: list[WeekdayKey] = Field(..., min_length=1)
    revision_frequency: RevisionFrequency = RevisionFrequency.SPACED_1_3_7
    timezone: str = Field(default="Asia/Karachi", min_length=2, max_length=64)
    exam_date: date | None = None
    min_streak_minutes: int = Field(default=15, ge=5, le=180)
    notifications_enabled: bool = True
    priority_subjects: list[PrioritySubjectInput] = Field(default_factory=list)

    @field_validator("study_days")
    @classmethod
    def normalize_study_days(cls, value: list[WeekdayKey]) -> list[WeekdayKey]:
        seen = set(value)
        ordered = [day for day in WEEKDAY_ORDER if day in seen]
        if not ordered:
            raise ValueError("Select at least one study day.")
        return ordered

    @field_validator("timezone")
    @classmethod
    def validate_timezone(cls, value: str) -> str:
        cleaned = value.strip()
        try:
            ZoneInfo(cleaned)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Unsupported IANA timezone: '{cleaned}'.") from exc
        return cleaned

    @model_validator(mode="after")
    def validate_schedule_window(self) -> StudyPreferencesUpdateRequest:
        start_mins = _time_to_minutes(self.preferred_start_time)
        end_mins = _time_to_minutes(self.preferred_end_time)
        if end_mins <= start_mins:
            raise ValueError("Preferred end time must be later than preferred start time.")
        window_mins = end_mins - start_mins
        if self.preferred_session_minutes > window_mins:
            raise ValueError(
                "Preferred session length cannot exceed the available study time window."
            )
        if self.daily_target_minutes > window_mins:
            raise ValueError(
                f"Daily study target ({self.daily_target_minutes} min) exceeds your study window "
                f"({window_mins} min). Extend your study window or lower the daily target."
            )
        subject_ids = [item.subject_id for item in self.priority_subjects]
        if len(subject_ids) != len(set(subject_ids)):
            raise ValueError("Duplicate subject entries found in priority_subjects.")
        return self


# -----------------------------------------------------------------------------
# Study Plans & Tasks
# -----------------------------------------------------------------------------
class SubjectPriorityBreakdownResponse(BaseModel):
    subject_id: uuid.UUID
    subject_name: str
    priority_score: float
    weakness_score: float
    difficulty_score: float
    urgency_score: float
    revision_score: float
    is_initial_estimate: bool
    explanation: str


class StudyPlanTaskResponse(BaseModel):
    id: uuid.UUID
    study_plan_id: uuid.UUID
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: uuid.UUID | None
    chapter_title: str | None
    chapter_number: str | None
    book_id: uuid.UUID | None
    related_materials_count: int = 0
    task_title: str
    task_description: str | None
    task_type: StudyTaskType
    scheduled_date: date
    start_time: time | None
    end_time: time | None
    estimated_duration_minutes: int
    actual_duration_minutes: int
    priority_score: float
    priority_reason: str | None
    status: StudyTaskStatus
    completed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class StudyPlanSummaryResponse(BaseModel):
    id: uuid.UUID
    title: str
    start_date: date
    end_date: date
    exam_date: date | None
    daily_target_minutes: int
    status: StudyPlanStatus
    total_tasks: int
    completed_tasks: int
    feasibility_warning: str | None
    created_at: datetime


class StudyPlanResponse(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    title: str
    start_date: date
    end_date: date
    exam_date: date | None
    daily_target_minutes: int
    preferred_session_minutes: int
    break_duration_minutes: int
    generation_method: str
    status: StudyPlanStatus
    feasibility_warning: str | None
    plan_summary: str | None
    total_tasks: int
    completed_tasks: int
    priority_breakdown: list[SubjectPriorityBreakdownResponse]
    tasks: list[StudyPlanTaskResponse]
    created_at: datetime
    updated_at: datetime


class StudyPlanGenerateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=200)
    start_date: date | None = None
    end_date: date | None = None
    days_count: int = Field(default=7, ge=1, le=30)
    exam_date: date | None = None
    daily_target_minutes: int | None = Field(default=None, ge=15, le=720)
    include_revisions: bool = True

    @model_validator(mode="after")
    def validate_dates(self) -> StudyPlanGenerateRequest:
        if self.start_date and self.end_date:
            if self.end_date < self.start_date:
                raise ValueError("Plan end date cannot be earlier than start date.")
            if (self.end_date - self.start_date).days > 60:
                raise ValueError("Study plan duration cannot exceed 60 days.")
        return self


class StudyPlanRegenerateDayRequest(BaseModel):
    target_date: date | None = None


class StudyTaskCreateRequest(BaseModel):
    subject_id: uuid.UUID
    chapter_id: uuid.UUID | None = None
    task_title: str = Field(min_length=2, max_length=255)
    task_description: str | None = Field(default=None, max_length=2000)
    task_type: StudyTaskType = StudyTaskType.LEARNING
    scheduled_date: date
    start_time: time | None = None
    end_time: time | None = None
    estimated_duration_minutes: int | None = Field(default=None, ge=10, le=300)


class StudyTaskUpdateRequest(BaseModel):
    task_title: str | None = Field(default=None, min_length=2, max_length=255)
    task_description: str | None = Field(default=None, max_length=2000)
    scheduled_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    estimated_duration_minutes: int | None = Field(default=None, ge=10, le=360)
    status: StudyTaskStatus | None = None

    @model_validator(mode="after")
    def validate_times(self) -> StudyTaskUpdateRequest:
        if self.start_time is not None and self.end_time is not None:
            if _time_to_minutes(self.end_time) <= _time_to_minutes(self.start_time):
                raise ValueError("Task end time must be later than start time.")
        return self


class StudyTaskRescheduleRequest(BaseModel):
    scheduled_date: date
    start_time: time | None = None
    end_time: time | None = None
    estimated_duration_minutes: int | None = Field(default=None, ge=10, le=360)

    @model_validator(mode="after")
    def validate_times(self) -> StudyTaskRescheduleRequest:
        if self.start_time is not None and self.end_time is not None:
            if _time_to_minutes(self.end_time) <= _time_to_minutes(self.start_time):
                raise ValueError("Task end time must be later than start time.")
        return self


class StudyTaskCompleteRequest(BaseModel):
    actual_duration_minutes: int | None = Field(default=None, ge=0, le=720)
    notes: str | None = Field(default=None, max_length=1000)


# -----------------------------------------------------------------------------
# Study Sessions
# -----------------------------------------------------------------------------
class StudySessionStartRequest(BaseModel):
    study_plan_task_id: uuid.UUID | None = None
    subject_id: uuid.UUID | None = None
    chapter_id: uuid.UUID | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @model_validator(mode="after")
    def validate_target(self) -> StudySessionStartRequest:
        if self.study_plan_task_id is None and self.subject_id is None:
            raise ValueError("Provide either study_plan_task_id or subject_id to start a session.")
        return self


class StudySessionFinishRequest(BaseModel):
    notes: str | None = Field(default=None, max_length=2000)
    mark_task_completed: bool = False
    interrupted: bool = False


class StudySessionResponse(BaseModel):
    id: uuid.UUID
    study_plan_task_id: uuid.UUID | None
    task_title: str | None
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: uuid.UUID | None
    chapter_title: str | None
    chapter_number: str | None
    started_at: datetime
    last_resumed_at: datetime | None
    paused_at: datetime | None
    ended_at: datetime | None
    elapsed_active_seconds: int
    duration_seconds: int
    status: StudySessionStatus
    notes: str | None
    created_at: datetime


# -----------------------------------------------------------------------------
# Daily Goals & Streaks
# -----------------------------------------------------------------------------
class DailyGoalResponse(BaseModel):
    id: uuid.UUID | None
    goal_date: date
    target_minutes: int
    completed_minutes: int
    remaining_minutes: int
    target_tasks: int
    completed_tasks: int
    remaining_tasks: int
    completion_percentage: int
    status: DailyGoalStatus


class DailyGoalUpdateRequest(BaseModel):
    target_minutes: int = Field(..., ge=15, le=720)


class StreakSummaryResponse(BaseModel):
    current_streak: int
    longest_streak: int
    total_active_days: int
    qualifying_threshold_minutes: int
    timezone: str
    studied_today: bool


# -----------------------------------------------------------------------------
# Chapter & Subject Progress
# -----------------------------------------------------------------------------
class SubjectProgressResponse(BaseModel):
    subject_id: uuid.UUID
    subject_name: str
    subject_code: str | None
    canonical_book_id: uuid.UUID | None
    canonical_book_title: str | None
    total_chapters: int
    completed_chapters: int
    in_progress_chapters: int
    pending_chapters: int
    completion_percentage: float
    total_study_minutes: int
    last_studied_at: datetime | None
    needs_attention: bool
    attention_reason: str | None


class ChapterProgressResponse(BaseModel):
    chapter_id: uuid.UUID
    book_id: uuid.UUID
    book_title: str
    subject_id: uuid.UUID
    subject_name: str
    chapter_number: str
    chapter_title: str
    start_page: int | None
    end_page: int | None
    status: ChapterProgressStatus
    completion_percentage: int
    total_study_minutes: int
    completed_manually: bool
    estimated_minutes_override: int | None
    last_studied_at: datetime | None
    completed_at: datetime | None


class ChapterProgressUpdateRequest(BaseModel):
    status: ChapterProgressStatus | None = None
    completion_percentage: int | None = Field(default=None, ge=0, le=100)
    estimated_minutes_override: int | None = Field(default=None, ge=15, le=600)
    clear_estimated_override: bool = False


class ChapterCompleteRequest(BaseModel):
    schedule_revisions: bool = True


# -----------------------------------------------------------------------------
# Analytics
# -----------------------------------------------------------------------------
class DailyStudyPointResponse(BaseModel):
    date: date
    label: str
    minutes: int
    target_minutes: int
    sessions_count: int


class SubjectStudyTimeItemResponse(BaseModel):
    subject_id: uuid.UUID
    subject_name: str
    total_minutes: int
    share_percentage: float


class StudyTimeAnalyticsResponse(BaseModel):
    last_7_days: list[DailyStudyPointResponse]
    weekly_total_minutes: int
    monthly_total_minutes: int
    average_daily_minutes_7d: float
    subject_study_time: list[SubjectStudyTimeItemResponse]


class TaskAnalyticsResponse(BaseModel):
    total_tasks: int
    completed_tasks: int
    pending_tasks: int
    in_progress_tasks: int
    skipped_tasks: int
    rescheduled_tasks: int
    completion_rate_percentage: float


class SubjectAnalyticsResponse(BaseModel):
    subjects: list[SubjectProgressResponse]
    most_studied_subject: str | None
    least_studied_subject: str | None
    subjects_requiring_attention: list[SubjectProgressResponse]
    methodology_note: str


# -----------------------------------------------------------------------------
# Notifications & Personalized Dashboard
# -----------------------------------------------------------------------------
class StudentNotificationResponse(BaseModel):
    id: uuid.UUID
    title: str
    message: str
    notification_type: NotificationType
    related_task_id: uuid.UUID | None
    scheduled_at: datetime
    read_at: datetime | None
    created_at: datetime


class PersonalizedDashboardResponse(BaseModel):
    greeting: str
    first_name: str
    full_name: str
    current_local_date: date
    academic_class: AcademicClassResponse
    board: EducationBoardResponse
    academic_session: AcademicSessionResponse | None
    medium: StudyMedium
    preferred_language: PreferredLanguage
    selected_subjects: list[SubjectResponse]
    exam_date: date | None
    days_until_exam: int | None
    daily_goal: DailyGoalResponse
    streak: StreakSummaryResponse
    active_plan: StudyPlanSummaryResponse | None
    active_session: StudySessionResponse | None
    today_tasks: list[StudyPlanTaskResponse]
    upcoming_tasks: list[StudyPlanTaskResponse]
    overdue_tasks: list[StudyPlanTaskResponse]
    revision_tasks: list[StudyPlanTaskResponse]
    subject_progress: list[SubjectProgressResponse]
    unread_notifications_count: int
    recent_notifications: list[StudentNotificationResponse]
