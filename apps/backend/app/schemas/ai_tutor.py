from __future__ import annotations

from datetime import datetime
import uuid

from pydantic import BaseModel, Field, field_validator

from app.models.ai_tutor import (
    AiFeedbackType,
    AiGroundingStatus,
    AiMessageRole,
    AiResponseStatus,
    AiTutorMode,
    DocumentProcessingStatus,
)
from app.models.student import PreferredLanguage
from app.schemas.academic import AcademicClassResponse, EducationBoardResponse, SubjectResponse


# -----------------------------------------------------------------------------
# AI Tutor — Student Context, Conversations, Messages & Feedback
# -----------------------------------------------------------------------------
class AiTutorContextResponse(BaseModel):
    student_name: str
    first_name: str
    board: EducationBoardResponse
    academic_class: AcademicClassResponse
    preferred_language: PreferredLanguage
    subjects: list[SubjectResponse]
    indexed_books_count: int
    indexed_chunks_count: int
    suggested_questions: list[str]


class AiConversationCreateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    subject_id: uuid.UUID | None = None
    chapter_id: uuid.UUID | None = None
    preferred_language: PreferredLanguage | None = None


class AiConversationUpdateRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    subject_id: uuid.UUID | None = None
    chapter_id: uuid.UUID | None = None
    clear_chapter: bool = False
    preferred_language: PreferredLanguage | None = None


class AiMessageSourceResponse(BaseModel):
    id: uuid.UUID
    resource_type: str
    resource_id: uuid.UUID
    resource_title: str
    book_id: uuid.UUID | None
    chapter_id: uuid.UUID | None
    chapter_title: str | None
    page_start: int | None
    page_end: int | None
    relevance_score: float
    snippet: str | None
    open_url: str | None


class AiMessageFeedbackRequest(BaseModel):
    feedback_type: AiFeedbackType
    optional_comment: str | None = Field(default=None, max_length=1000)


class AiMessageFeedbackResponse(BaseModel):
    id: uuid.UUID
    message_id: uuid.UUID
    feedback_type: AiFeedbackType
    optional_comment: str | None
    created_at: datetime
    updated_at: datetime


class AiMessageResponse(BaseModel):
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: AiMessageRole
    content: str
    tutor_mode: AiTutorMode
    response_language: PreferredLanguage
    grounding_status: AiGroundingStatus
    response_status: AiResponseStatus
    follow_up_suggestions: list[str]
    token_usage: int | None
    model_name: str | None
    sources: list[AiMessageSourceResponse]
    student_feedback: AiMessageFeedbackResponse | None = None
    created_at: datetime


class AiConversationSummaryResponse(BaseModel):
    id: uuid.UUID
    title: str
    subject_id: uuid.UUID | None
    subject_name: str | None
    chapter_id: uuid.UUID | None
    chapter_title: str | None
    preferred_language: PreferredLanguage
    message_count: int
    last_message_preview: str | None
    last_message_at: datetime
    created_at: datetime


class AiConversationDetailResponse(BaseModel):
    id: uuid.UUID
    title: str
    board_id: uuid.UUID
    class_id: uuid.UUID
    subject_id: uuid.UUID | None
    subject_name: str | None
    chapter_id: uuid.UUID | None
    chapter_title: str | None
    preferred_language: PreferredLanguage
    messages: list[AiMessageResponse]
    created_at: datetime
    updated_at: datetime
    last_message_at: datetime


class AiSendMessageRequest(BaseModel):
    content: str = Field(..., min_length=2, max_length=2000)
    tutor_mode: AiTutorMode = AiTutorMode.EXPLAIN
    language: PreferredLanguage | None = None
    subject_id: uuid.UUID | None = None
    chapter_id: uuid.UUID | None = None

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Please enter a valid study question.")
        return cleaned


class AiSendMessageResponse(BaseModel):
    conversation_id: uuid.UUID
    user_message: AiMessageResponse
    assistant_message: AiMessageResponse


class AiActionRequest(BaseModel):
    question: str | None = Field(default=None, max_length=2000)
    conversation_id: uuid.UUID | None = None
    subject_id: uuid.UUID | None = None
    chapter_id: uuid.UUID | None = None
    language: PreferredLanguage | None = None
    beginner: bool = False


class AiFollowUpRequest(BaseModel):
    conversation_id: uuid.UUID
    question: str = Field(..., min_length=2, max_length=2000)
    tutor_mode: AiTutorMode = AiTutorMode.EXPLAIN
    language: PreferredLanguage | None = None


# -----------------------------------------------------------------------------
# Admin AI Knowledge Base Schemas
# -----------------------------------------------------------------------------
class AdminKbStatisticsResponse(BaseModel):
    total_published_resources: int
    indexed_resources: int
    pending_resources: int
    processing_resources: int
    failed_resources: int
    needs_review_resources: int
    disabled_resources: int
    total_chunks: int
    last_indexing_activity: datetime | None
    embedding_provider: str
    embedding_model: str
    llm_provider: str
    llm_model: str
    feedback_summary: dict[str, int]


class AdminKbResourceItemResponse(BaseModel):
    resource_id: uuid.UUID
    resource_type: str
    title: str
    board_name: str
    class_name: str
    subject_name: str
    session_name: str | None
    content_status: str
    processing_status: DocumentProcessingStatus
    ai_enabled: bool
    current_version: int
    chunk_count: int
    total_pages: int
    extracted_pages: int
    ocr_pages: int
    last_indexed_at: datetime | None
    last_error: str | None
    quality_notes: str | None


class AdminKbJobResponse(BaseModel):
    id: uuid.UUID
    document_version: int
    job_status: DocumentProcessingStatus
    error_message: str | None
    retry_count: int
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class AdminKbChapterMappingResponse(BaseModel):
    chapter_id: uuid.UUID | None
    chapter_title: str
    page_start: int | None
    page_end: int | None
    chunk_count: int


class AdminKbResourceDetailResponse(AdminKbResourceItemResponse):
    embedding_model: str | None
    file_sha256: str | None
    extracted_preview: str | None
    chapter_mapping: list[AdminKbChapterMappingResponse]
    recent_jobs: list[AdminKbJobResponse]


class AdminKbTriggerResponse(BaseModel):
    resource_id: uuid.UUID
    resource_type: str
    job_id: uuid.UUID
    processing_status: DocumentProcessingStatus
    message: str


class AdminKbToggleRequest(BaseModel):
    ai_enabled: bool
    resource_type: str | None = None


class AdminAiFeedbackItemResponse(BaseModel):
    id: uuid.UUID
    message_id: uuid.UUID
    conversation_id: uuid.UUID
    feedback_type: AiFeedbackType
    optional_comment: str | None
    response_language: PreferredLanguage
    tutor_mode: AiTutorMode
    grounding_status: AiGroundingStatus
    assistant_preview: str
    created_at: datetime
