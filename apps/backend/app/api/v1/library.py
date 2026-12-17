import uuid

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin, require_student
from app.core.rate_limit import rate_limit
from app.models.content import ContentLanguage, ResourceType
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.content import (
    AdminContentCoverageAnalyticsResponse,
    AdminContentStatisticsResponse,
    AdminContentSummaryItemResponse,
    AdminRecentContentResponse,
    BookmarkCreateRequest,
    BookmarkResponse,
    BulkImportResponse,
    LibraryResourceSummaryResponse,
    PaginatedResponse,
    StudentLibraryOverviewResponse,
)
from app.services.content_import_service import (
    ContentImportService,
    generate_bulk_import_csv_template,
)
from app.services.content_service import ContentService

router = APIRouter(tags=["Digital Library, Bookmarks & CMS Analytics"])


# -----------------------------------------------------------------------------
# Student Digital Library & Bookmarks
# -----------------------------------------------------------------------------
@router.get("/library/overview", response_model=StudentLibraryOverviewResponse)
def get_library_overview(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudentLibraryOverviewResponse:
    return ContentService(db).get_student_library_overview(current_user)


@router.get("/library/search", response_model=PaginatedResponse[LibraryResourceSummaryResponse])
def search_library(
    search: str | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    academic_session_id: uuid.UUID | None = Query(default=None),
    language: ContentLanguage | None = Query(default=None),
    resource_type: ResourceType | None = Query(default=None),
    exam_year: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[LibraryResourceSummaryResponse]:
    return ContentService(db).search_library(
        current_user,
        search=search,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        language=language,
        resource_type=resource_type,
        exam_year=exam_year,
        page=page,
        page_size=page_size,
    )


@router.get("/bookmarks", response_model=list[BookmarkResponse])
def list_bookmarks(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[BookmarkResponse]:
    return ContentService(db).list_bookmarks(current_user)


@router.post("/bookmarks", response_model=BookmarkResponse, status_code=status.HTTP_201_CREATED)
def create_bookmark(
    payload: BookmarkCreateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> BookmarkResponse:
    return ContentService(db).create_bookmark(current_user, payload)


@router.delete("/bookmarks/{bookmark_id}", response_model=MessageResponse)
def delete_bookmark(
    bookmark_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ContentService(db).delete_bookmark(current_user, bookmark_id)
    return MessageResponse(message="Bookmark removed.")


# -----------------------------------------------------------------------------
# Admin Content Statistics, Recent Activity & Pending Review
# -----------------------------------------------------------------------------
@router.get("/admin/content/statistics", response_model=AdminContentStatisticsResponse)
def get_admin_content_statistics(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminContentStatisticsResponse:
    return ContentService(db).get_admin_content_statistics()


@router.get("/admin/content/recent", response_model=AdminRecentContentResponse)
def get_admin_recent_content(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminRecentContentResponse:
    return ContentService(db).get_admin_recent_content()


@router.get("/admin/content/pending-review", response_model=list[AdminContentSummaryItemResponse])
def get_admin_pending_review(
    include_drafts: bool = Query(default=True),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminContentSummaryItemResponse]:
    return ContentService(db).get_admin_pending_review(include_drafts=include_drafts)


@router.get("/admin/content/import-template")
def download_content_import_template(
    _admin: User = Depends(require_admin),
) -> Response:
    csv_body = generate_bulk_import_csv_template()
    return Response(
        content=csv_body,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="smartstudy_content_import_template.csv"'
        },
    )


@router.post(
    "/admin/content/bulk-import",
    response_model=BulkImportResponse,
    dependencies=[Depends(rate_limit("admin_bulk_import", max_requests=20, window_seconds=60))],
)
async def bulk_import_educational_content(
    metadata_csv: UploadFile = File(...),
    files: list[UploadFile] = File(...),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> BulkImportResponse:
    return await ContentImportService(db).bulk_import(
        admin, metadata_csv=metadata_csv, pdf_files=files
    )


@router.get(
    "/admin/content/coverage-analytics",
    response_model=AdminContentCoverageAnalyticsResponse,
)
def get_admin_content_coverage_analytics(
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminContentCoverageAnalyticsResponse:
    return ContentImportService(db).get_coverage_analytics(board_id=board_id, class_id=class_id)
