from datetime import datetime
from typing import Generic, TypeVar
import uuid

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.content import (
    ContentLanguage,
    ContentStatus,
    CopyrightStatus,
    ExamType,
    MaterialType,
    PaperType,
    ResourceType,
)
from app.schemas.academic import (
    AcademicClassResponse,
    AcademicSessionResponse,
    EducationBoardResponse,
)

T = TypeVar("T")


class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    total: int
    page: int
    page_size: int
    total_pages: int


class ContentBaseResponse(BaseModel):
    id: uuid.UUID
    title: str
    board_id: uuid.UUID
    class_id: uuid.UUID
    subject_id: uuid.UUID
    board_name: str
    class_name: str
    subject_name: str
    language: ContentLanguage
    original_filename: str
    file_size: int
    mime_type: str
    file_url: str
    source_name: str | None = None
    source_url: str | None = None
    copyright_status: CopyrightStatus
    attribution: str | None = None
    download_allowed: bool
    status: ContentStatus
    uploaded_by: uuid.UUID
    uploaded_by_name: str | None = None
    published_by: uuid.UUID | None = None
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    is_bookmarked: bool = False
    bookmark_id: uuid.UUID | None = None


class BookResponse(ContentBaseResponse):
    description: str | None = None
    academic_session_id: uuid.UUID | None = None
    session_name: str | None = None
    edition: str | None = None
    publisher: str | None = None
    author: str | None = None
    total_pages: int | None = None
    cover_url: str | None = None
    chapters_count: int = 0


class ChapterCreate(BaseModel):
    book_id: uuid.UUID
    title: str = Field(..., min_length=1, max_length=255)
    chapter_number: str = Field(..., min_length=1, max_length=32)
    description: str | None = None
    start_page: int | None = Field(default=None, ge=1)
    end_page: int | None = Field(default=None, ge=1)
    display_order: int = Field(default=0, ge=0)
    is_active: bool = True

    @field_validator("title", "chapter_number")
    @classmethod
    def clean_str(cls, v: str) -> str:
        cleaned = " ".join(v.strip().split())
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned

    @model_validator(mode="after")
    def validate_pages(self) -> "ChapterCreate":
        if self.start_page is not None and self.end_page is not None:
            if self.end_page < self.start_page:
                raise ValueError("End page cannot be less than start page.")
        return self


class ChapterUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    chapter_number: str | None = Field(default=None, min_length=1, max_length=32)
    description: str | None = None
    start_page: int | None = Field(default=None, ge=1)
    end_page: int | None = Field(default=None, ge=1)
    display_order: int | None = Field(default=None, ge=0)
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_pages(self) -> "ChapterUpdate":
        if self.start_page is not None and self.end_page is not None:
            if self.end_page < self.start_page:
                raise ValueError("End page cannot be less than start page.")
        return self


class ChapterReorderItem(BaseModel):
    chapter_id: uuid.UUID
    display_order: int = Field(..., ge=0)


class ChapterReorderRequest(BaseModel):
    book_id: uuid.UUID
    items: list[ChapterReorderItem] = Field(..., min_length=1)


class ChapterResponse(BaseModel):
    id: uuid.UUID
    book_id: uuid.UUID
    book_title: str | None = None
    title: str
    chapter_number: str
    description: str | None = None
    start_page: int | None = None
    end_page: int | None = None
    display_order: int
    is_active: bool
    materials_count: int = 0
    created_at: datetime
    updated_at: datetime


class LearningMaterialResponse(ContentBaseResponse):
    description: str | None = None
    material_type: MaterialType
    chapter_id: uuid.UUID | None = None
    chapter_title: str | None = None
    chapter_number: str | None = None
    book_id: uuid.UUID | None = None
    academic_session_id: uuid.UUID | None = None
    session_name: str | None = None


class PastPaperResponse(ContentBaseResponse):
    exam_year: int
    exam_type: ExamType
    session: str | None = None
    paper_type: PaperType
    total_marks: int | None = None
    duration_minutes: int | None = None


class ModelPaperResponse(ContentBaseResponse):
    academic_session_id: uuid.UUID | None = None
    session_name: str | None = None
    paper_type: PaperType
    total_marks: int | None = None
    duration_minutes: int | None = None


class PairingSchemeResponse(ContentBaseResponse):
    academic_session_id: uuid.UUID | None = None
    session_name: str | None = None
    scheme_year: int
    description: str | None = None
    is_verified: bool = False
    cover_url: str | None = None


class BookmarkCreateRequest(BaseModel):
    resource_type: ResourceType
    resource_id: uuid.UUID


class BookmarkResponse(BaseModel):
    id: uuid.UUID
    resource_type: ResourceType
    resource_id: uuid.UUID
    title: str
    subtitle: str
    subject_name: str
    board_name: str
    class_name: str
    language: ContentLanguage
    file_url: str
    cover_url: str | None = None
    download_allowed: bool
    created_at: datetime


class LibrarySubjectCardResponse(BaseModel):
    subject_id: uuid.UUID
    subject_name: str
    subject_code: str | None = None
    books_count: int
    materials_count: int
    past_papers_count: int
    model_papers_count: int
    pairing_schemes_count: int


class LibraryResourceSummaryResponse(BaseModel):
    resource_type: ResourceType
    id: uuid.UUID
    title: str
    subtitle: str
    board_id: uuid.UUID
    board_name: str
    class_id: uuid.UUID
    class_name: str
    subject_id: uuid.UUID
    subject_name: str
    language: ContentLanguage
    file_url: str
    cover_url: str | None = None
    download_allowed: bool
    published_at: datetime | None = None
    is_bookmarked: bool = False
    bookmark_id: uuid.UUID | None = None


class StudentLibraryOverviewResponse(BaseModel):
    student_first_name: str
    board: EducationBoardResponse
    academic_class: AcademicClassResponse
    academic_session: AcademicSessionResponse | None = None
    subject_cards: list[LibrarySubjectCardResponse]
    featured_books: list[BookResponse]
    recent_resources: list[LibraryResourceSummaryResponse]
    bookmarks_count: int


class ContentDistributionResponse(BaseModel):
    id: uuid.UUID
    name: str
    total_count: int
    published_count: int


class AdminContentStatisticsResponse(BaseModel):
    total_books: int
    total_chapters: int
    total_learning_materials: int
    total_past_papers: int
    total_model_papers: int
    total_pairing_schemes: int
    published_count: int
    draft_count: int
    pending_review_count: int
    archived_count: int
    storage_provider: str
    max_upload_size_mb: int
    distribution_by_class: list[ContentDistributionResponse]
    distribution_by_subject: list[ContentDistributionResponse]


class AdminContentSummaryItemResponse(BaseModel):
    resource_type: ResourceType
    id: uuid.UUID
    title: str
    board_name: str
    class_name: str
    subject_name: str
    session_name: str | None = None
    language: ContentLanguage
    status: ContentStatus
    source_name: str | None = None
    copyright_status: CopyrightStatus
    attribution: str | None = None
    file_url: str
    uploaded_by_name: str | None = None
    created_at: datetime
    updated_at: datetime
    published_at: datetime | None = None


class ContentAuditLogResponse(BaseModel):
    id: uuid.UUID
    resource_type: str
    resource_id: uuid.UUID
    action: str
    actor_name: str | None = None
    details: str | None = None
    created_at: datetime


class AdminRecentContentResponse(BaseModel):
    recently_uploaded: list[AdminContentSummaryItemResponse]
    recently_updated: list[AdminContentSummaryItemResponse]
    recent_audit_logs: list[ContentAuditLogResponse]


class BulkImportRowResultResponse(BaseModel):
    row_number: int
    content_type: str
    title: str
    document_filename: str
    outcome: str  # "imported" | "duplicate" | "failed"
    resource_id: uuid.UUID | None = None
    publication_status: str | None = None
    message: str


class BulkImportResponse(BaseModel):
    total_rows: int
    imported_count: int
    duplicate_count: int
    failed_count: int
    rows: list[BulkImportRowResultResponse]


class ContentCoverageGapItem(BaseModel):
    board_id: uuid.UUID
    board_name: str
    class_id: uuid.UUID
    class_name: str
    subject_id: uuid.UUID
    subject_name: str
    textbooks_count: int
    past_papers_count: int
    model_papers_count: int
    pairing_schemes_count: int
    missing_types: list[str]


class AdminContentCoverageAnalyticsResponse(BaseModel):
    total_textbooks: int
    published_textbooks: int
    pending_verification: int
    total_past_papers: int
    total_model_papers: int
    total_pairing_schemes: int
    failed_processing_jobs: int
    indexed_resources_count: int
    pending_indexing_count: int
    total_syllabus_slots: int
    slots_missing_textbooks: int
    slots_missing_past_papers: int
    coverage_gaps: list[ContentCoverageGapItem]
