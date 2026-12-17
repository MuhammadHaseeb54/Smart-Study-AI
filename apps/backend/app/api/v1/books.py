from collections.abc import Iterator
import uuid

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import RedirectResponse, Response, StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.core.rate_limit import rate_limit
from app.models.content import (
    ContentLanguage,
    ContentStatus,
    CopyrightStatus,
    ResourceType,
)
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.content import (
    BookResponse,
    ChapterCreate,
    ChapterReorderRequest,
    ChapterResponse,
    ChapterUpdate,
    PaginatedResponse,
)
from app.services.content_service import ContentService

router = APIRouter(tags=["Books & Chapters"])


def build_file_stream_response(
    stream: Iterator[bytes] | None,
    size: int,
    mime_type: str,
    filename: str,
    signed_url: str | None,
    *,
    download: bool = False,
) -> Response:
    if signed_url:
        return RedirectResponse(url=signed_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)

    assert stream is not None
    disposition = "attachment" if download else "inline"
    headers = {
        "Content-Disposition": f'{disposition}; filename="{filename}"',
        "Content-Length": str(size),
        "Cache-Control": "private, max-age=300",
        "X-Content-Type-Options": "nosniff",
    }
    return StreamingResponse(stream, media_type=mime_type, headers=headers)


# -----------------------------------------------------------------------------
# Student / Authenticated Books & Chapters Read Endpoints
# -----------------------------------------------------------------------------
@router.get("/books", response_model=PaginatedResponse[BookResponse])
def list_books(
    search: str | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    academic_session_id: uuid.UUID | None = Query(default=None),
    language: ContentLanguage | None = Query(default=None),
    status_filter: ContentStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[BookResponse]:
    return ContentService(db).list_books(
        current_user,
        search=search,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        language=language,
        status_filter=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get("/books/{book_id}", response_model=BookResponse)
def get_book(
    book_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BookResponse:
    return ContentService(db).get_book(current_user, book_id)


@router.get("/books/{book_id}/chapters", response_model=list[ChapterResponse])
def list_book_chapters(
    book_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChapterResponse]:
    return ContentService(db).list_book_chapters(current_user, book_id)


@router.get(
    "/books/{book_id}/file",
    dependencies=[Depends(rate_limit("file_download", max_requests=120, window_seconds=60))],
)
def get_book_file(
    book_id: uuid.UUID,
    download: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    stream, size, mime, filename, signed_url = ContentService(db).open_resource_file(
        current_user, ResourceType.BOOK, book_id, download=download
    )
    return build_file_stream_response(
        stream, size, mime, filename, signed_url, download=download
    )


@router.get("/books/{book_id}/cover")
def get_book_cover(
    book_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Response:
    stream, size, mime, signed_url = ContentService(db).open_book_cover(None, book_id)
    if signed_url:
        return RedirectResponse(url=signed_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
    assert stream is not None
    return StreamingResponse(
        stream,
        media_type=mime,
        headers={"Content-Length": str(size), "Cache-Control": "public, max-age=3600"},
    )


@router.get("/chapters", response_model=list[ChapterResponse])
def list_chapters(
    book_id: uuid.UUID | None = Query(default=None),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChapterResponse]:
    return ContentService(db).list_chapters(current_user, book_id=book_id, search=search)


# -----------------------------------------------------------------------------
# Admin Books & Chapters Management Endpoints
# -----------------------------------------------------------------------------
@router.post(
    "/admin/books",
    response_model=BookResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("admin_upload", max_requests=60, window_seconds=60))],
)
async def admin_create_book(
    title: str = Form(...),
    board_id: uuid.UUID = Form(...),
    class_id: uuid.UUID = Form(...),
    subject_id: uuid.UUID = Form(...),
    description: str | None = Form(default=None),
    academic_session_id: uuid.UUID | None = Form(default=None),
    language: ContentLanguage = Form(default=ContentLanguage.ENGLISH),
    edition: str | None = Form(default=None),
    publisher: str | None = Form(default=None),
    author: str | None = Form(default=None),
    source_name: str | None = Form(default=None),
    source_url: str | None = Form(default=None),
    copyright_status: CopyrightStatus = Form(default=CopyrightStatus.PENDING_VERIFICATION),
    attribution: str | None = Form(default=None),
    download_allowed: bool = Form(default=True),
    initial_status: ContentStatus = Form(default=ContentStatus.DRAFT),
    file: UploadFile = File(...),
    cover_image: UploadFile | None = File(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> BookResponse:
    return await ContentService(db).create_book(
        admin,
        title=title,
        description=description,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        language=language,
        edition=edition,
        publisher=publisher,
        author=author,
        source_name=source_name,
        source_url=source_url,
        copyright_status=copyright_status,
        attribution=attribution,
        download_allowed=download_allowed,
        initial_status=initial_status,
        pdf_file=file,
        cover_image=cover_image,
    )


@router.patch("/admin/books/{book_id}", response_model=BookResponse)
async def admin_update_book(
    book_id: uuid.UUID,
    title: str | None = Form(default=None),
    description: str | None = Form(default=None),
    board_id: uuid.UUID | None = Form(default=None),
    class_id: uuid.UUID | None = Form(default=None),
    subject_id: uuid.UUID | None = Form(default=None),
    academic_session_id: uuid.UUID | None = Form(default=None),
    clear_session: bool = Form(default=False),
    language: ContentLanguage | None = Form(default=None),
    edition: str | None = Form(default=None),
    publisher: str | None = Form(default=None),
    author: str | None = Form(default=None),
    source_name: str | None = Form(default=None),
    source_url: str | None = Form(default=None),
    copyright_status: CopyrightStatus | None = Form(default=None),
    attribution: str | None = Form(default=None),
    download_allowed: bool | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    cover_image: UploadFile | None = File(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> BookResponse:
    return await ContentService(db).update_book(
        admin,
        book_id,
        title=title,
        description=description,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        clear_session=clear_session,
        language=language,
        edition=edition,
        publisher=publisher,
        author=author,
        source_name=source_name,
        source_url=source_url,
        copyright_status=copyright_status,
        attribution=attribution,
        download_allowed=download_allowed,
        pdf_file=file,
        cover_image=cover_image,
    )


@router.post("/admin/books/{book_id}/submit-review", response_model=BookResponse)
def admin_submit_book_for_review(
    book_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> BookResponse:
    return ContentService(db).transition_book_status(admin, book_id, ContentStatus.PENDING_REVIEW)


@router.post("/admin/books/{book_id}/publish", response_model=BookResponse)
def admin_publish_book(
    book_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> BookResponse:
    return ContentService(db).transition_book_status(admin, book_id, ContentStatus.PUBLISHED)


@router.post("/admin/books/{book_id}/archive", response_model=BookResponse)
def admin_archive_book(
    book_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> BookResponse:
    return ContentService(db).transition_book_status(admin, book_id, ContentStatus.ARCHIVED)


@router.delete("/admin/books/{book_id}", response_model=MessageResponse)
def admin_delete_book(
    book_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ContentService(db).delete_book(admin, book_id)
    return MessageResponse(message="Textbook deleted successfully.")


@router.post(
    "/admin/chapters",
    response_model=ChapterResponse,
    status_code=status.HTTP_201_CREATED,
)
def admin_create_chapter(
    payload: ChapterCreate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ChapterResponse:
    return ContentService(db).create_chapter(admin, payload)


@router.patch("/admin/chapters/reorder", response_model=list[ChapterResponse])
def admin_reorder_chapters(
    payload: ChapterReorderRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[ChapterResponse]:
    return ContentService(db).reorder_chapters(admin, payload)


@router.patch("/admin/chapters/{chapter_id}", response_model=ChapterResponse)
def admin_update_chapter(
    chapter_id: uuid.UUID,
    payload: ChapterUpdate,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ChapterResponse:
    return ContentService(db).update_chapter(admin, chapter_id, payload)


@router.delete("/admin/chapters/{chapter_id}", response_model=MessageResponse)
def admin_delete_chapter(
    chapter_id: uuid.UUID,
    force: bool = Query(default=False),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ContentService(db).delete_chapter(admin, chapter_id, force=force)
    return MessageResponse(message="Chapter deleted successfully.")
