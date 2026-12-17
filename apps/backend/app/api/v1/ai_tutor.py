from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_student
from app.core.rate_limit import rate_limit
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.ai_tutor import (
    AiActionRequest,
    AiConversationCreateRequest,
    AiConversationDetailResponse,
    AiConversationSummaryResponse,
    AiConversationUpdateRequest,
    AiFollowUpRequest,
    AiMessageFeedbackRequest,
    AiMessageFeedbackResponse,
    AiMessageResponse,
    AiSendMessageRequest,
    AiSendMessageResponse,
    AiTutorContextResponse,
)
from app.services.tutor_service import TutorService

router = APIRouter(prefix="/ai-tutor", tags=["AI Tutor (RAG)"])

tutor_rate_limit = rate_limit("ai_tutor_query", max_requests=40, window_seconds=60)


@router.get("/context", response_model=AiTutorContextResponse)
def get_ai_tutor_context(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AiTutorContextResponse:
    return TutorService(db).get_tutor_context(current_user)


# -----------------------------------------------------------------------------
# Conversations
# -----------------------------------------------------------------------------
@router.post(
    "/conversations",
    response_model=AiConversationDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_conversation(
    payload: AiConversationCreateRequest | None = None,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AiConversationDetailResponse:
    return TutorService(db).create_conversation(
        current_user, payload or AiConversationCreateRequest()
    )


@router.get("/conversations", response_model=list[AiConversationSummaryResponse])
def list_conversations(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[AiConversationSummaryResponse]:
    return TutorService(db).list_conversations(current_user)


@router.get("/conversations/{conversation_id}", response_model=AiConversationDetailResponse)
def get_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AiConversationDetailResponse:
    return TutorService(db).get_conversation(current_user, conversation_id)


@router.patch("/conversations/{conversation_id}", response_model=AiConversationDetailResponse)
def update_conversation(
    conversation_id: uuid.UUID,
    payload: AiConversationUpdateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AiConversationDetailResponse:
    return TutorService(db).update_conversation(current_user, conversation_id, payload)


@router.delete("/conversations/{conversation_id}", response_model=MessageResponse)
def delete_conversation(
    conversation_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> MessageResponse:
    TutorService(db).delete_conversation(current_user, conversation_id)
    return MessageResponse(message="Conversation deleted successfully.")


# -----------------------------------------------------------------------------
# Messages
# -----------------------------------------------------------------------------
@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=AiSendMessageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(tutor_rate_limit)],
)
def send_conversation_message(
    conversation_id: uuid.UUID,
    payload: AiSendMessageRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AiSendMessageResponse:
    return TutorService(db).send_message(current_user, conversation_id, payload)


@router.get("/conversations/{conversation_id}/messages", response_model=list[AiMessageResponse])
def list_conversation_messages(
    conversation_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[AiMessageResponse]:
    return TutorService(db).list_messages(current_user, conversation_id)


# -----------------------------------------------------------------------------
# Special Educational Tutor Actions
# -----------------------------------------------------------------------------
@router.post(
    "/explain",
    response_model=AiSendMessageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(tutor_rate_limit)],
)
def explain_topic(
    payload: AiActionRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AiSendMessageResponse:
    return TutorService(db).run_explain_action(current_user, payload)


@router.post(
    "/summarize",
    response_model=AiSendMessageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(tutor_rate_limit)],
)
def summarize_chapter(
    payload: AiActionRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AiSendMessageResponse:
    return TutorService(db).run_summarize_action(current_user, payload)


@router.post(
    "/numerical-explanation",
    response_model=AiSendMessageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(tutor_rate_limit)],
)
def numerical_explanation(
    payload: AiActionRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AiSendMessageResponse:
    return TutorService(db).run_numerical_action(current_user, payload)


@router.post(
    "/follow-up",
    response_model=AiSendMessageResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(tutor_rate_limit)],
)
def follow_up_question(
    payload: AiFollowUpRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AiSendMessageResponse:
    return TutorService(db).run_follow_up_action(current_user, payload)


# -----------------------------------------------------------------------------
# Student Feedback
# -----------------------------------------------------------------------------
@router.post("/messages/{message_id}/feedback", response_model=AiMessageFeedbackResponse)
def submit_message_feedback(
    message_id: uuid.UUID,
    payload: AiMessageFeedbackRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AiMessageFeedbackResponse:
    return TutorService(db).submit_feedback(current_user, message_id, payload)
