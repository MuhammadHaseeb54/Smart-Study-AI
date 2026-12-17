from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.gamification import (
    AchievementCategory,
    AchievementCriteriaType,
    FlashcardMasteryStatus,
    FlashcardRating,
    FlashcardSourceType,
    FlashcardStatus,
    FlashcardVisibility,
    FunActivityStatus,
    FunActivityType,
    FunAttemptStatus,
    PointsTransactionType,
    RecommendationPriority,
    RecommendationStatus,
    RecommendationType,
)


# ---------------------------------------------------------------------------
# Gamification Rules, Points Ledger, Achievements & Streaks
# ---------------------------------------------------------------------------


class GamificationRuleCreateRequest(BaseModel):
    activity_type: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    points: int = Field(ge=0, le=5000)
    daily_limit: int | None = Field(default=None, ge=1, le=500)
    is_active: bool = True


class GamificationRuleUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, max_length=1000)
    points: int | None = Field(default=None, ge=0, le=5000)
    daily_limit: int | None = Field(default=None, ge=1, le=500)
    clear_daily_limit: bool = False
    is_active: bool | None = None


class GamificationRuleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    activity_type: str
    title: str
    description: str | None = None
    points: int
    daily_limit: int | None = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class PointsTransactionResponse(BaseModel):
    id: uuid.UUID
    student_id: uuid.UUID
    student_name: str | None = None
    points: int
    transaction_type: PointsTransactionType
    source_type: str
    source_id: str | None = None
    description: str
    reversed_transaction_id: uuid.UUID | None = None
    is_reversed: bool = False
    audit_reason: str | None = None
    created_at: datetime


class ReverseTransactionRequest(BaseModel):
    reason: str = Field(min_length=5, max_length=500)


class AchievementCreateRequest(BaseModel):
    code: str = Field(min_length=2, max_length=80)
    name: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=4, max_length=1000)
    icon: str = Field(default="award", max_length=60)
    category: AchievementCategory = AchievementCategory.LEARNING
    criteria_type: AchievementCriteriaType
    criteria_config: dict[str, int | str] = Field(default_factory=lambda: {"threshold": 1})
    points_reward: int = Field(default=20, ge=0, le=5000)
    is_active: bool = True


class AchievementUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    description: str | None = Field(default=None, min_length=4, max_length=1000)
    icon: str | None = Field(default=None, max_length=60)
    category: AchievementCategory | None = None
    criteria_type: AchievementCriteriaType | None = None
    criteria_config: dict[str, int | str] | None = None
    points_reward: int | None = Field(default=None, ge=0, le=5000)
    is_active: bool | None = None


class AchievementResponse(BaseModel):
    id: uuid.UUID
    code: str
    name: str
    description: str
    icon: str
    category: AchievementCategory
    criteria_type: AchievementCriteriaType
    criteria_config: dict[str, int | str]
    points_reward: int
    is_active: bool
    unlocked: bool = False
    unlocked_at: datetime | None = None
    points_awarded: int | None = None


class StreakDayPoint(BaseModel):
    date: str
    day_label: str
    events_count: int
    is_active: bool


class GamificationStreakResponse(BaseModel):
    current_streak: int
    longest_streak: int
    total_active_days: int
    last_activity_date: str | None = None
    timezone: str
    active_days_this_week: int
    weekly_calendar: list[StreakDayPoint]


class GamificationSummaryResponse(BaseModel):
    total_points: int
    points_today: int
    points_this_week: int
    points_this_month: int
    unlocked_achievements_count: int
    total_achievements_count: int
    flashcards_due_count: int
    pending_recommendations_count: int
    daily_challenge_completed_today: bool
    streak: GamificationStreakResponse
    recent_achievements: list[AchievementResponse]
    recent_transactions: list[PointsTransactionResponse]


# ---------------------------------------------------------------------------
# Fun Learning Activities & Daily Challenges
# ---------------------------------------------------------------------------


class FunActivityItemInput(BaseModel):
    item_id: str | None = None
    prompt: str = Field(min_length=3, max_length=2000)
    item_type: Literal["mcq", "true_false", "word", "match_pair", "formula"] = "mcq"
    options: list[str] = Field(default_factory=list)
    pairs: dict[str, str] | None = None  # For match_following: {left_term: correct_right_term}
    correct_answer: str | dict[str, str]
    explanation: str | None = Field(default=None, max_length=2000)
    hint: str | None = Field(default=None, max_length=400)


class FunActivityCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=220)
    description: str | None = Field(default=None, max_length=2000)
    activity_type: FunActivityType
    board_id: uuid.UUID | None = None
    class_id: uuid.UUID | None = None
    subject_id: uuid.UUID
    chapter_id: uuid.UUID | None = None
    topic_id: uuid.UUID | None = None
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    estimated_minutes: int = Field(default=5, ge=1, le=90)
    items: list[FunActivityItemInput] = Field(min_length=1, max_length=30)
    status: FunActivityStatus = FunActivityStatus.PUBLISHED
    is_daily_challenge: bool = False
    challenge_date: date | None = None


class FunActivityUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=220)
    description: str | None = Field(default=None, max_length=2000)
    difficulty: Literal["easy", "medium", "hard"] | None = None
    estimated_minutes: int | None = Field(default=None, ge=1, le=90)
    items: list[FunActivityItemInput] | None = None
    status: FunActivityStatus | None = None
    is_daily_challenge: bool | None = None
    challenge_date: date | None = None


class FunActivitySummaryResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None = None
    activity_type: FunActivityType
    subject_id: uuid.UUID
    subject_name: str
    class_id: uuid.UUID | None = None
    class_name: str | None = None
    topic_id: uuid.UUID | None = None
    topic_name: str | None = None
    difficulty: str
    question_count: int
    estimated_minutes: int
    source_type: str
    status: FunActivityStatus
    is_daily_challenge: bool
    challenge_date: date | None = None
    completed_by_student: bool = False


class FunActivityPublicItemResponse(BaseModel):
    """Active challenge item — NEVER leaks correct_answer or explanation prior to submission."""

    item_id: str
    prompt: str
    item_type: str
    options: list[str] = Field(default_factory=list)
    left_terms: list[str] = Field(default_factory=list)
    right_terms: list[str] = Field(default_factory=list)
    hint: str | None = None
    diagram_id: str | None = None


class FunActivityAttemptActiveResponse(BaseModel):
    attempt_id: uuid.UUID
    activity_id: uuid.UUID | None = None
    activity_type: FunActivityType
    title: str
    subject_id: uuid.UUID
    subject_name: str
    difficulty: str
    language: str = "english"
    total_items: int
    status: FunAttemptStatus
    started_at: datetime
    items: list[FunActivityPublicItemResponse]


class QuickChallengeStartRequest(BaseModel):
    subject_id: uuid.UUID | None = None
    difficulty: Literal["easy", "medium", "hard"] | None = None
    question_count: int = Field(default=5, ge=1, le=15)
    language: Literal["english", "urdu"] | None = None


class FunZoneStartRequest(BaseModel):
    mode: Literal[
        "brain_blast",
        "memory_match",
        "word_explorer",
        "science_explorer",
        "math_puzzle",
        "quick_quiz",
        "picture_learning",
    ]
    subject_id: uuid.UUID | None = None
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    language: Literal["english", "urdu"] | None = None


class FunActivitySubmitAnswerInput(BaseModel):
    item_id: str
    answer: str | dict[str, str] | None = None


class FunActivitySubmitRequest(BaseModel):
    attempt_id: uuid.UUID | None = None
    answers: list[FunActivitySubmitAnswerInput] = Field(default_factory=list)


class FunActivityFeedbackItemResponse(BaseModel):
    item_id: str
    prompt: str
    student_answer: str | dict[str, str] | None = None
    correct_answer: str | dict[str, str]
    is_correct: bool
    explanation: str | None = None


class FunActivitySubmitResponse(BaseModel):
    attempt_id: uuid.UUID
    activity_type: FunActivityType
    title: str
    subject_name: str
    total_items: int
    correct_items: int
    score_percentage: float
    points_awarded: int
    newly_unlocked_achievements: list[AchievementResponse]
    streak: GamificationStreakResponse
    feedback: list[FunActivityFeedbackItemResponse]
    completed_at: datetime


class FunActivityHistoryItemResponse(BaseModel):
    attempt_id: uuid.UUID
    activity_id: uuid.UUID | None = None
    activity_type: FunActivityType
    title: str
    subject_name: str
    difficulty: str
    total_items: int
    correct_items: int
    score_percentage: float
    points_awarded: int
    status: FunAttemptStatus
    started_at: datetime
    completed_at: datetime | None = None


class DailyChallengeSummaryResponse(BaseModel):
    challenge_date: date
    available: bool
    completed_today: bool
    title: str
    description: str
    language: str = "english"
    question_count: int
    reward_points: int
    activity_id: uuid.UUID | None = None
    message: str | None = None


# ---------------------------------------------------------------------------
# Interactive Flashcards & Spaced Repetition
# ---------------------------------------------------------------------------


class FlashcardCreateInput(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    answer: str = Field(min_length=1, max_length=3000)
    explanation: str | None = Field(default=None, max_length=2000)
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    source_reference: str | None = Field(default=None, max_length=255)
    source_book_id: uuid.UUID | None = None
    source_page: int | None = Field(default=None, ge=1, le=2000)


class FlashcardDeckCreateRequest(BaseModel):
    title: str = Field(min_length=3, max_length=220)
    description: str | None = Field(default=None, max_length=2000)
    class_id: uuid.UUID | None = None
    subject_id: uuid.UUID
    chapter_id: uuid.UUID | None = None
    topic_id: uuid.UUID | None = None
    visibility: FlashcardVisibility = FlashcardVisibility.SHARED
    status: FlashcardStatus = FlashcardStatus.PUBLISHED
    cards: list[FlashcardCreateInput] = Field(default_factory=list)


class FlashcardDeckGenerateAiRequest(BaseModel):
    subject_id: uuid.UUID
    chapter_id: uuid.UUID | None = None
    topic_id: uuid.UUID | None = None
    title: str | None = Field(default=None, max_length=220)
    card_count: int = Field(default=6, ge=1, le=15)
    visibility: FlashcardVisibility = FlashcardVisibility.PERSONAL


class FlashcardDeckUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=3, max_length=220)
    description: str | None = Field(default=None, max_length=2000)
    status: FlashcardStatus | None = None


class FlashcardItemResponse(BaseModel):
    id: uuid.UUID
    deck_id: uuid.UUID
    question: str
    answer: str
    explanation: str | None = None
    difficulty: str
    source_reference: str | None = None
    source_book_id: uuid.UUID | None = None
    source_page: int | None = None
    source_type: FlashcardSourceType
    status: FlashcardStatus
    review_count: int = 0
    difficulty_rating: FlashcardRating | None = None
    is_favorite: bool = False
    last_reviewed_at: datetime | None = None
    next_review_at: datetime | None = None
    mastery_status: FlashcardMasteryStatus = FlashcardMasteryStatus.NEW
    is_due: bool = True


class FlashcardDeckSummaryResponse(BaseModel):
    id: uuid.UUID
    title: str
    description: str | None = None
    class_id: uuid.UUID
    class_name: str
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: uuid.UUID | None = None
    chapter_title: str | None = None
    topic_id: uuid.UUID | None = None
    topic_name: str | None = None
    visibility: FlashcardVisibility
    source_type: FlashcardSourceType
    status: FlashcardStatus
    total_cards: int
    due_cards: int
    mastered_cards: int
    created_at: datetime


class FlashcardDeckDetailResponse(FlashcardDeckSummaryResponse):
    cards: list[FlashcardItemResponse] = Field(default_factory=list)


class FlashcardReviewRequest(BaseModel):
    rating: FlashcardRating


class FlashcardReviewResponse(BaseModel):
    flashcard_id: uuid.UUID
    review_count: int
    difficulty_rating: FlashcardRating
    interval_days: float
    last_reviewed_at: datetime
    next_review_at: datetime
    mastery_status: FlashcardMasteryStatus
    points_awarded: int
    newly_unlocked_achievements: list[AchievementResponse]


class FlashcardFavoriteRequest(BaseModel):
    is_favorite: bool


class FlashcardProgressSummaryResponse(BaseModel):
    total_cards_tracked: int
    due_now: int
    mastered_count: int
    learning_count: int
    favorites_count: int
    total_reviews: int


# ---------------------------------------------------------------------------
# Leaderboards & Privacy Settings
# ---------------------------------------------------------------------------


class LeaderboardEntryResponse(BaseModel):
    rank: int
    student_id: uuid.UUID
    display_name: str
    points: int
    achievements_count: int
    current_streak: int
    is_current_student: bool


class LeaderboardPreferenceUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, max_length=80)
    is_visible: bool = True


class LeaderboardPreferenceResponse(BaseModel):
    display_name: str | None = None
    is_visible: bool


class LeaderboardResponse(BaseModel):
    period: Literal["weekly", "monthly", "all_time"]
    board_name: str
    class_name: str
    session_name: str | None = None
    leaderboard_enabled: bool
    total_participants: int
    entries: list[LeaderboardEntryResponse]
    current_student_entry: LeaderboardEntryResponse | None = None
    current_student_preference: LeaderboardPreferenceResponse
    notice: str | None = None


class AdminLeaderboardSettingsSchema(BaseModel):
    leaderboard_enabled: bool = True
    weekly_enabled: bool = True
    monthly_enabled: bool = True
    all_time_enabled: bool = True
    min_participants_to_display: int = Field(default=1, ge=1, le=50)


# ---------------------------------------------------------------------------
# Personalized Recommendations
# ---------------------------------------------------------------------------


class StudentRecommendationResponse(BaseModel):
    id: uuid.UUID
    recommendation_type: RecommendationType
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: uuid.UUID | None = None
    chapter_title: str | None = None
    topic_id: uuid.UUID | None = None
    topic_name: str | None = None
    title: str
    explanation: str
    reason: str
    priority: RecommendationPriority
    suggested_action: str
    related_resource_url: str | None = None
    status: RecommendationStatus
    created_at: datetime
    completed_at: datetime | None = None


class RecommendationAddToPlanResponse(BaseModel):
    created: bool
    task_id: uuid.UUID
    task_title: str
    scheduled_date: str
    message: str


class AdminGamificationOverviewResponse(BaseModel):
    total_points_awarded: int
    total_points_reversed: int
    active_rules_count: int
    active_achievements_count: int
    total_unlocks: int
    published_activities_count: int
    published_flashcard_decks_count: int
    pending_ai_decks_count: int
    recent_transactions: list[PointsTransactionResponse]
    extra_meta: dict[str, Any] = Field(default_factory=dict)
