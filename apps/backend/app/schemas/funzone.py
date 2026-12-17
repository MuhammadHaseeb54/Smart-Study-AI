from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, Field

from app.models.funzone import (
    FunZoneCategory,
    FunZonePackVerificationStatus,
    FunZoneSessionStatus,
)


class FunZoneActivityCardResponse(BaseModel):
    id: uuid.UUID
    slug: str
    category: FunZoneCategory
    title_en: str
    title_ur: str
    description_en: str
    description_ur: str
    instructions_en: str
    instructions_ur: str
    icon: str
    accent_color: str
    default_difficulty: str
    estimated_minutes: int
    supports_timer: bool
    supports_textbook_scope: bool
    supported_languages: list[str]
    completed_count: int = 0
    best_accuracy: float | None = None
    best_stars: int = 0
    in_progress_session_id: uuid.UUID | None = None


class FunZoneContinueItemResponse(BaseModel):
    session_id: uuid.UUID
    activity_slug: str
    title: str
    status: FunZoneSessionStatus
    current_stage: int
    total_stages: int
    score: int
    max_score: int
    content_language: str
    started_at: datetime


class FunZoneRecommendationItemResponse(BaseModel):
    id: str
    activity_slug: str
    title_en: str
    title_ur: str
    reason_en: str
    reason_ur: str
    cta_en: str
    cta_ur: str
    priority: Literal["high", "medium", "low"] = "medium"
    subject_id: uuid.UUID | None = None
    content_pack_id: uuid.UUID | None = None
    resume_session_id: uuid.UUID | None = None


class FunZoneAchievementSummaryItem(BaseModel):
    code: str
    name: str
    description: str
    icon: str
    unlocked_at: datetime
    points_awarded: int


class FunZoneDailyFeaturedResponse(BaseModel):
    activity_slug: str
    title_en: str
    title_ur: str
    description_en: str
    description_ur: str
    content_pack_id: uuid.UUID | None = None
    bonus_points: int = 25
    completed_today: bool = False


class FunZoneDashboardResponse(BaseModel):
    student_name: str
    student_medium: str
    interface_language: str
    content_language: str
    total_points: int
    total_stars: int
    current_streak: int
    longest_streak: int
    activities_completed: int
    average_accuracy: float
    activities: list[FunZoneActivityCardResponse]
    continue_playing: list[FunZoneContinueItemResponse]
    recommended: list[FunZoneRecommendationItemResponse]
    daily_featured: FunZoneDailyFeaturedResponse
    recent_achievements: list[FunZoneAchievementSummaryItem]


class FunZonePackOptionResponse(BaseModel):
    id: uuid.UUID
    code: str
    title_en: str
    title_ur: str
    description_en: str | None = None
    description_ur: str | None = None
    difficulty: str
    is_general_brain_game: bool
    subject_id: uuid.UUID | None = None
    book_id: uuid.UUID | None = None
    chapter_id: uuid.UUID | None = None
    source_reference: str | None = None
    source_page: int | None = None


class FunZoneBookOptionResponse(BaseModel):
    id: uuid.UUID
    title: str
    subject_id: uuid.UUID
    chapters: list[dict[str, Any]] = Field(default_factory=list)


class FunZoneActivityDetailResponse(BaseModel):
    activity: FunZoneActivityCardResponse
    student_medium: str
    interface_language: str
    content_language: str
    packs: list[FunZonePackOptionResponse]
    books: list[FunZoneBookOptionResponse]
    flashcard_decks: list[dict[str, Any]] = Field(default_factory=list)
    active_session_id: uuid.UUID | None = None


class FunZoneSessionCreateRequest(BaseModel):
    activity_slug: str = Field(min_length=2, max_length=64)
    content_pack_id: uuid.UUID | None = None
    subject_id: uuid.UUID | None = None
    book_id: uuid.UUID | None = None
    chapter_id: uuid.UUID | None = None
    deck_id: uuid.UUID | None = None
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    interface_language: Literal["english", "urdu", "roman_urdu"] | None = None
    content_language: Literal["english", "urdu"] | None = None
    is_timed: bool = False
    time_limit_seconds: int | None = Field(default=None, ge=30, le=3600)
    question_count: int = Field(default=6, ge=1, le=20)
    review_difficult_only: bool = False


class FunZoneSessionStateResponse(BaseModel):
    session_id: uuid.UUID
    activity_slug: str
    title: str
    status: FunZoneSessionStatus
    student_medium: str
    interface_language: str
    content_language: str
    difficulty: str
    is_timed: bool
    time_limit_seconds: int | None = None
    remaining_seconds: int | None = None
    time_taken_seconds: int = 0
    score: int
    max_score: int
    accuracy: float
    stars_earned: int
    points_awarded: int
    hints_used: int
    max_hints: int
    current_stage: int
    total_stages: int
    is_general_brain_game: bool = False
    source_reference: str | None = None
    source_book_id: uuid.UUID | None = None
    source_chapter_id: uuid.UUID | None = None
    source_page: int | None = None
    started_at: datetime
    ended_at: datetime | None = None
    game_state: dict[str, Any] = Field(default_factory=dict)
    progress_state: dict[str, Any] = Field(default_factory=dict)
    summary: dict[str, Any] | None = None


class FunZoneEventRequest(BaseModel):
    event_key: str = Field(min_length=2, max_length=120)
    event_type: Literal[
        "answer",
        "card_match",
        "word_found",
        "diagram_label",
        "diagram_check",
        "flashcard_review",
        "flashcard_favorite",
        "checkpoint",
        "simulation_step",
        "hint",
        "pause",
        "resume",
    ]
    payload: dict[str, Any] = Field(default_factory=dict)


class FunZoneEventResponse(BaseModel):
    session_id: uuid.UUID
    event_key: str
    duplicate: bool = False
    is_correct: bool | None = None
    points_delta: int = 0
    feedback: dict[str, Any] = Field(default_factory=dict)
    session: FunZoneSessionStateResponse


class FunZoneCompleteRequest(BaseModel):
    time_taken_seconds: int | None = Field(default=None, ge=0, le=7200)


class FunZoneCompleteResponse(BaseModel):
    session: FunZoneSessionStateResponse
    already_completed: bool = False
    newly_unlocked_achievements: list[str] = Field(default_factory=list)
    total_student_points: int = 0
    current_streak: int = 0


class FunZoneHistoryItemResponse(BaseModel):
    session_id: uuid.UUID
    activity_slug: str
    title: str
    status: FunZoneSessionStatus
    difficulty: str
    content_language: str
    score: int
    max_score: int
    accuracy: float
    stars_earned: int
    points_awarded: int
    time_taken_seconds: int
    started_at: datetime
    ended_at: datetime | None = None


class FunZoneHistoryPageResponse(BaseModel):
    items: list[FunZoneHistoryItemResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


class FunZoneActivityStatItem(BaseModel):
    activity_slug: str
    title_en: str
    title_ur: str
    sessions_played: int
    sessions_completed: int
    best_accuracy: float
    total_stars: int
    total_points: int


class FunZoneStudentStatsResponse(BaseModel):
    total_sessions: int
    completed_sessions: int
    total_stars: int
    total_funzone_points: int
    average_accuracy: float
    by_activity: list[FunZoneActivityStatItem]


# ---------------------------------------------------------------------------
# Admin FunZone Content Pack Schemas
# ---------------------------------------------------------------------------


class AdminFunZonePackCreateRequest(BaseModel):
    activity_slug: str = Field(min_length=2, max_length=64)
    code: str = Field(min_length=3, max_length=120)
    title_en: str = Field(min_length=3, max_length=220)
    title_ur: str = Field(min_length=2, max_length=240)
    description_en: str | None = None
    description_ur: str | None = None
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    is_general_brain_game: bool = False
    board_id: uuid.UUID | None = None
    class_id: uuid.UUID | None = None
    subject_id: uuid.UUID | None = None
    book_id: uuid.UUID | None = None
    chapter_id: uuid.UUID | None = None
    source_reference: str | None = Field(default=None, max_length=260)
    source_page: int | None = Field(default=None, ge=1)
    asset_url: str | None = Field(default=None, max_length=300)
    content: dict[str, Any] = Field(default_factory=dict)
    verification_status: FunZonePackVerificationStatus = FunZonePackVerificationStatus.DRAFT
    is_published: bool = False


class AdminFunZonePackUpdateRequest(BaseModel):
    title_en: str | None = Field(default=None, min_length=3, max_length=220)
    title_ur: str | None = Field(default=None, min_length=2, max_length=240)
    description_en: str | None = None
    description_ur: str | None = None
    difficulty: Literal["easy", "medium", "hard"] | None = None
    is_general_brain_game: bool | None = None
    subject_id: uuid.UUID | None = None
    book_id: uuid.UUID | None = None
    chapter_id: uuid.UUID | None = None
    source_reference: str | None = Field(default=None, max_length=260)
    source_page: int | None = Field(default=None, ge=1)
    asset_url: str | None = Field(default=None, max_length=300)
    content: dict[str, Any] | None = None
    verification_status: FunZonePackVerificationStatus | None = None
    is_published: bool | None = None


class AdminFunZonePackResponse(BaseModel):
    id: uuid.UUID
    activity_slug: str
    code: str
    title_en: str
    title_ur: str
    description_en: str | None = None
    description_ur: str | None = None
    difficulty: str
    is_general_brain_game: bool
    board_id: uuid.UUID | None = None
    class_id: uuid.UUID | None = None
    subject_id: uuid.UUID | None = None
    book_id: uuid.UUID | None = None
    chapter_id: uuid.UUID | None = None
    source_reference: str | None = None
    source_page: int | None = None
    asset_url: str | None = None
    content: dict[str, Any]
    verification_status: FunZonePackVerificationStatus
    is_published: bool
    verified_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class AdminFunZoneAnalyticsResponse(BaseModel):
    total_packs: int
    verified_published_packs: int
    total_sessions: int
    completed_sessions: int
    average_accuracy: float
    activity_breakdown: list[dict[str, Any]]
