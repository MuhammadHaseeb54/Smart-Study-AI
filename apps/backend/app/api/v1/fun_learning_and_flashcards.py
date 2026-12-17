from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin, require_student
from app.core.rate_limit import rate_limit
from app.models.gamification import (
    FlashcardStatus,
    FunActivityStatus,
    FunActivityType,
)
from app.models.user import User
from app.repositories.student_repository import StudentRepository
from app.schemas.auth import MessageResponse
from app.schemas.gamification import (
    DailyChallengeSummaryResponse,
    FlashcardCreateInput,
    FlashcardDeckCreateRequest,
    FlashcardDeckDetailResponse,
    FlashcardDeckGenerateAiRequest,
    FlashcardDeckSummaryResponse,
    FlashcardDeckUpdateRequest,
    FlashcardFavoriteRequest,
    FlashcardItemResponse,
    FlashcardProgressSummaryResponse,
    FlashcardReviewRequest,
    FlashcardReviewResponse,
    FunActivityAttemptActiveResponse,
    FunActivityCreateRequest,
    FunActivityHistoryItemResponse,
    FunActivitySubmitRequest,
    FunActivitySubmitResponse,
    FunActivitySummaryResponse,
    FunActivityUpdateRequest,
    FunZoneStartRequest,
    QuickChallengeStartRequest,
)
from app.services.flashcard_service import FlashcardService
from app.services.fun_learning_service import FunLearningService

router = APIRouter(tags=["Fun Learning & Interactive Flashcards"])

reward_submit_limit = rate_limit("phase6_reward_submit", max_requests=40, window_seconds=60)
ai_flashcard_limit = rate_limit("phase6_ai_flashcards", max_requests=15, window_seconds=60)


def _require_student_profile(db: Session, user: User):
    profile = StudentRepository(db).get_by_user_id(user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete academic onboarding before using fun learning or flashcards.",
        )
    return profile


# ---------------------------------------------------------------------------
# Student Fun Learning Activities & Daily Challenge
# ---------------------------------------------------------------------------


@router.get("/activities", response_model=list[FunActivitySummaryResponse])
def list_student_activities(
    subject_id: uuid.UUID | None = Query(default=None),
    activity_type: FunActivityType | None = Query(default=None),
    difficulty: str | None = Query(default=None),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[FunActivitySummaryResponse]:
    profile = _require_student_profile(db, current_user)
    return FunLearningService(db).list_activities_student(
        profile=profile,
        subject_id=subject_id,
        activity_type=activity_type,
        difficulty=difficulty,
    )


@router.get("/activities/daily-challenge", response_model=DailyChallengeSummaryResponse)
def get_daily_challenge(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> DailyChallengeSummaryResponse:
    profile = _require_student_profile(db, current_user)
    return FunLearningService(db).get_daily_challenge(profile)


@router.post(
    "/activities/daily-challenge/start",
    response_model=FunActivityAttemptActiveResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_daily_challenge(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunActivityAttemptActiveResponse:
    profile = _require_student_profile(db, current_user)
    return FunLearningService(db).start_daily_challenge(profile)


@router.post(
    "/activities/quick-challenge/start",
    response_model=FunActivityAttemptActiveResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_quick_quiz_challenge(
    payload: QuickChallengeStartRequest | None = None,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunActivityAttemptActiveResponse:
    profile = _require_student_profile(db, current_user)
    return FunLearningService(db).start_quick_quiz_challenge(
        profile, payload or QuickChallengeStartRequest()
    )


@router.post(
    "/activities/funzone/start",
    response_model=FunActivityAttemptActiveResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_funzone_activity(
    payload: FunZoneStartRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunActivityAttemptActiveResponse:
    profile = _require_student_profile(db, current_user)
    return FunLearningService(db).start_funzone_activity(profile, payload)


@router.get("/activities/history", response_model=list[FunActivityHistoryItemResponse])
def get_activities_history(
    limit: int = Query(default=40, ge=1, le=100),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[FunActivityHistoryItemResponse]:
    profile = _require_student_profile(db, current_user)
    return FunLearningService(db).get_history(profile, limit=limit)


@router.post(
    "/activities/{activity_id}/start",
    response_model=FunActivityAttemptActiveResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_activity(
    activity_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunActivityAttemptActiveResponse:
    profile = _require_student_profile(db, current_user)
    return FunLearningService(db).start_activity(profile=profile, activity_id=activity_id)


@router.post(
    "/activities/{activity_id}/submit",
    response_model=FunActivitySubmitResponse,
    dependencies=[Depends(reward_submit_limit)],
)
def submit_activity(
    activity_id: uuid.UUID,
    payload: FunActivitySubmitRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunActivitySubmitResponse:
    profile = _require_student_profile(db, current_user)
    return FunLearningService(db).submit_activity(
        profile=profile, activity_or_attempt_id=activity_id, payload=payload
    )


# ---------------------------------------------------------------------------
# Student Flashcards & Spaced Repetition
# ---------------------------------------------------------------------------


@router.get("/flashcards/decks", response_model=list[FlashcardDeckSummaryResponse])
def list_student_flashcard_decks(
    subject_id: uuid.UUID | None = Query(default=None),
    chapter_id: uuid.UUID | None = Query(default=None),
    topic_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[FlashcardDeckSummaryResponse]:
    profile = _require_student_profile(db, current_user)
    return FlashcardService(db).list_decks_student(
        profile=profile, subject_id=subject_id, chapter_id=chapter_id, topic_id=topic_id
    )


@router.post(
    "/flashcards/decks",
    response_model=FlashcardDeckDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_personal_flashcard_deck(
    payload: FlashcardDeckCreateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FlashcardDeckDetailResponse:
    profile = _require_student_profile(db, current_user)
    return FlashcardService(db).create_personal_deck(
        profile=profile, actor=current_user, payload=payload
    )


@router.post(
    "/flashcards/decks/generate-ai",
    response_model=FlashcardDeckDetailResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(ai_flashcard_limit)],
)
def generate_ai_flashcard_deck(
    payload: FlashcardDeckGenerateAiRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FlashcardDeckDetailResponse:
    profile = _require_student_profile(db, current_user)
    return FlashcardService(db).generate_ai_deck(
        profile=profile, actor=current_user, payload=payload
    )


@router.get("/flashcards/decks/{deck_id}", response_model=FlashcardDeckDetailResponse)
def get_student_flashcard_deck(
    deck_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FlashcardDeckDetailResponse:
    profile = _require_student_profile(db, current_user)
    return FlashcardService(db).get_deck_student(profile=profile, deck_id=deck_id)


@router.get("/flashcards/due", response_model=list[FlashcardItemResponse])
def list_due_flashcards(
    limit: int = Query(default=30, ge=1, le=100),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[FlashcardItemResponse]:
    profile = _require_student_profile(db, current_user)
    return FlashcardService(db).list_due_flashcards(profile=profile, limit=limit)


@router.get("/flashcards/progress", response_model=FlashcardProgressSummaryResponse)
def get_flashcard_progress(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FlashcardProgressSummaryResponse:
    profile = _require_student_profile(db, current_user)
    return FlashcardService(db).get_progress_summary(profile)


@router.post(
    "/flashcards/{flashcard_id}/review",
    response_model=FlashcardReviewResponse,
    dependencies=[Depends(reward_submit_limit)],
)
def review_flashcard(
    flashcard_id: uuid.UUID,
    payload: FlashcardReviewRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FlashcardReviewResponse:
    profile = _require_student_profile(db, current_user)
    return FlashcardService(db).review_flashcard(
        profile=profile, flashcard_id=flashcard_id, payload=payload
    )


@router.post("/flashcards/{flashcard_id}/favorite", response_model=FlashcardItemResponse)
def toggle_flashcard_favorite(
    flashcard_id: uuid.UUID,
    payload: FlashcardFavoriteRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FlashcardItemResponse:
    profile = _require_student_profile(db, current_user)
    return FlashcardService(db).toggle_favorite(
        profile=profile, flashcard_id=flashcard_id, is_favorite=payload.is_favorite
    )


# ---------------------------------------------------------------------------
# Admin Fun Learning Activities & Flashcard Deck Management
# ---------------------------------------------------------------------------


@router.get("/admin/activities", response_model=list[FunActivitySummaryResponse])
def list_admin_activities(
    subject_id: uuid.UUID | None = Query(default=None),
    activity_type: FunActivityType | None = Query(default=None),
    status_filter: FunActivityStatus | None = Query(default=None, alias="status"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[FunActivitySummaryResponse]:
    return FunLearningService(db).list_activities_admin(
        subject_id=subject_id, activity_type=activity_type, status_filter=status_filter
    )


@router.post(
    "/admin/activities",
    response_model=FunActivitySummaryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_activity(
    payload: FunActivityCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> FunActivitySummaryResponse:
    return FunLearningService(db).create_activity(payload, current_user)


@router.put("/admin/activities/{activity_id}", response_model=FunActivitySummaryResponse)
def update_admin_activity(
    activity_id: uuid.UUID,
    payload: FunActivityUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> FunActivitySummaryResponse:
    return FunLearningService(db).update_activity(activity_id, payload, current_user)


@router.delete("/admin/activities/{activity_id}", response_model=MessageResponse)
def delete_admin_activity(
    activity_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    FunLearningService(db).delete_activity(activity_id, current_user)
    return MessageResponse(message="Activity deleted.")


@router.get("/admin/flashcards/decks", response_model=list[FlashcardDeckSummaryResponse])
def list_admin_flashcard_decks(
    status_filter: FlashcardStatus | None = Query(default=None, alias="status"),
    subject_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[FlashcardDeckSummaryResponse]:
    return FlashcardService(db).list_decks_admin(
        status_filter=status_filter, subject_id=subject_id
    )


@router.post(
    "/admin/flashcards/decks",
    response_model=FlashcardDeckDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_flashcard_deck(
    payload: FlashcardDeckCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> FlashcardDeckDetailResponse:
    return FlashcardService(db).create_deck_admin(payload, current_user)


@router.put("/admin/flashcards/decks/{deck_id}", response_model=FlashcardDeckSummaryResponse)
def update_admin_flashcard_deck(
    deck_id: uuid.UUID,
    payload: FlashcardDeckUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> FlashcardDeckSummaryResponse:
    return FlashcardService(db).update_deck_admin(deck_id, payload, current_user)


@router.post(
    "/admin/flashcards/decks/{deck_id}/cards",
    response_model=FlashcardItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_admin_flashcard(
    deck_id: uuid.UUID,
    payload: FlashcardCreateInput,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> FlashcardItemResponse:
    return FlashcardService(db).add_card_to_deck_admin(deck_id, payload, current_user)
