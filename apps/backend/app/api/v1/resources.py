import uuid

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.v1.books import build_file_stream_response
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.core.rate_limit import rate_limit
from app.models.content import (
    ContentLanguage,
    ContentStatus,
    CopyrightStatus,
    ExamType,
    MaterialType,
    PaperType,
    ResourceType,
)
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.content import (
    LearningMaterialResponse,
    ModelPaperResponse,
    PaginatedResponse,
    PairingSchemeResponse,
    PastPaperResponse,
)
from app.services.content_service import ContentService

router = APIRouter(tags=["Learning Resources"])


# =============================================================================
# Learning Materials
# =============================================================================
@router.get("/learning-materials", response_model=PaginatedResponse[LearningMaterialResponse])
def list_learning_materials(
    search: str | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    chapter_id: uuid.UUID | None = Query(default=None),
    book_id: uuid.UUID | None = Query(default=None),
    academic_session_id: uuid.UUID | None = Query(default=None),
    material_type: MaterialType | None = Query(default=None),
    language: ContentLanguage | None = Query(default=None),
    status_filter: ContentStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[LearningMaterialResponse]:
    return ContentService(db).list_learning_materials(
        current_user,
        search=search,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        chapter_id=chapter_id,
        book_id=book_id,
        academic_session_id=academic_session_id,
        material_type=material_type,
        language=language,
        status_filter=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get("/learning-materials/{material_id}", response_model=LearningMaterialResponse)
def get_learning_material(
    material_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> LearningMaterialResponse:
    return ContentService(db).get_learning_material(current_user, material_id)


@router.get(
    "/learning-materials/{material_id}/file",
    dependencies=[Depends(rate_limit("file_download", max_requests=120, window_seconds=60))],
)
def get_learning_material_file(
    material_id: uuid.UUID,
    download: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    stream, size, mime, filename, signed_url = ContentService(db).open_resource_file(
        current_user, ResourceType.LEARNING_MATERIAL, material_id, download=download
    )
    return build_file_stream_response(
        stream, size, mime, filename, signed_url, download=download
    )


@router.post(
    "/admin/learning-materials",
    response_model=LearningMaterialResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("admin_upload", max_requests=60, window_seconds=60))],
)
async def admin_create_learning_material(
    title: str = Form(...),
    board_id: uuid.UUID = Form(...),
    class_id: uuid.UUID = Form(...),
    subject_id: uuid.UUID = Form(...),
    description: str | None = Form(default=None),
    material_type: MaterialType = Form(default=MaterialType.CHAPTER_NOTES),
    chapter_id: uuid.UUID | None = Form(default=None),
    academic_session_id: uuid.UUID | None = Form(default=None),
    language: ContentLanguage = Form(default=ContentLanguage.ENGLISH),
    source_name: str | None = Form(default=None),
    source_url: str | None = Form(default=None),
    copyright_status: CopyrightStatus = Form(default=CopyrightStatus.PENDING_VERIFICATION),
    attribution: str | None = Form(default=None),
    download_allowed: bool = Form(default=True),
    initial_status: ContentStatus = Form(default=ContentStatus.DRAFT),
    file: UploadFile = File(...),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LearningMaterialResponse:
    return await ContentService(db).create_learning_material(
        admin,
        title=title,
        description=description,
        material_type=material_type,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        chapter_id=chapter_id,
        academic_session_id=academic_session_id,
        language=language,
        source_name=source_name,
        source_url=source_url,
        copyright_status=copyright_status,
        attribution=attribution,
        download_allowed=download_allowed,
        initial_status=initial_status,
        pdf_file=file,
    )


@router.patch("/admin/learning-materials/{material_id}", response_model=LearningMaterialResponse)
async def admin_update_learning_material(
    material_id: uuid.UUID,
    title: str | None = Form(default=None),
    description: str | None = Form(default=None),
    material_type: MaterialType | None = Form(default=None),
    board_id: uuid.UUID | None = Form(default=None),
    class_id: uuid.UUID | None = Form(default=None),
    subject_id: uuid.UUID | None = Form(default=None),
    chapter_id: uuid.UUID | None = Form(default=None),
    clear_chapter: bool = Form(default=False),
    academic_session_id: uuid.UUID | None = Form(default=None),
    clear_session: bool = Form(default=False),
    language: ContentLanguage | None = Form(default=None),
    source_name: str | None = Form(default=None),
    source_url: str | None = Form(default=None),
    copyright_status: CopyrightStatus | None = Form(default=None),
    attribution: str | None = Form(default=None),
    download_allowed: bool | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LearningMaterialResponse:
    return await ContentService(db).update_learning_material(
        admin,
        material_id,
        title=title,
        description=description,
        material_type=material_type,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        chapter_id=chapter_id,
        clear_chapter=clear_chapter,
        academic_session_id=academic_session_id,
        clear_session=clear_session,
        language=language,
        source_name=source_name,
        source_url=source_url,
        copyright_status=copyright_status,
        attribution=attribution,
        download_allowed=download_allowed,
        pdf_file=file,
    )


@router.post(
    "/admin/learning-materials/{material_id}/submit-review",
    response_model=LearningMaterialResponse,
)
def admin_submit_material_review(
    material_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LearningMaterialResponse:
    return ContentService(db).transition_learning_material_status(
        admin, material_id, ContentStatus.PENDING_REVIEW
    )


@router.post(
    "/admin/learning-materials/{material_id}/publish",
    response_model=LearningMaterialResponse,
)
def admin_publish_material(
    material_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LearningMaterialResponse:
    return ContentService(db).transition_learning_material_status(
        admin, material_id, ContentStatus.PUBLISHED
    )


@router.post(
    "/admin/learning-materials/{material_id}/archive",
    response_model=LearningMaterialResponse,
)
def admin_archive_material(
    material_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> LearningMaterialResponse:
    return ContentService(db).transition_learning_material_status(
        admin, material_id, ContentStatus.ARCHIVED
    )


@router.delete("/admin/learning-materials/{material_id}", response_model=MessageResponse)
def admin_delete_material(
    material_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ContentService(db).delete_learning_material(admin, material_id)
    return MessageResponse(message="Learning material deleted successfully.")


# =============================================================================
# Past Papers
# =============================================================================
@router.get("/past-papers", response_model=PaginatedResponse[PastPaperResponse])
def list_past_papers(
    search: str | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    exam_year: int | None = Query(default=None),
    exam_type: ExamType | None = Query(default=None),
    paper_type: PaperType | None = Query(default=None),
    language: ContentLanguage | None = Query(default=None),
    status_filter: ContentStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PastPaperResponse]:
    return ContentService(db).list_past_papers(
        current_user,
        search=search,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        exam_year=exam_year,
        exam_type=exam_type,
        paper_type=paper_type,
        language=language,
        status_filter=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get("/past-papers/{paper_id}", response_model=PastPaperResponse)
def get_past_paper(
    paper_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PastPaperResponse:
    return ContentService(db).get_past_paper(current_user, paper_id)


@router.get(
    "/past-papers/{paper_id}/file",
    dependencies=[Depends(rate_limit("file_download", max_requests=120, window_seconds=60))],
)
def get_past_paper_file(
    paper_id: uuid.UUID,
    download: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    stream, size, mime, filename, signed_url = ContentService(db).open_resource_file(
        current_user, ResourceType.PAST_PAPER, paper_id, download=download
    )
    return build_file_stream_response(
        stream, size, mime, filename, signed_url, download=download
    )


@router.post(
    "/admin/past-papers",
    response_model=PastPaperResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("admin_upload", max_requests=60, window_seconds=60))],
)
async def admin_create_past_paper(
    title: str = Form(...),
    board_id: uuid.UUID = Form(...),
    class_id: uuid.UUID = Form(...),
    subject_id: uuid.UUID = Form(...),
    exam_year: int = Form(...),
    exam_type: ExamType = Form(default=ExamType.ANNUAL),
    session: str | None = Form(default=None),
    paper_type: PaperType = Form(default=PaperType.COMBINED),
    language: ContentLanguage = Form(default=ContentLanguage.ENGLISH),
    total_marks: int | None = Form(default=None),
    duration_minutes: int | None = Form(default=None),
    source_name: str | None = Form(default=None),
    source_url: str | None = Form(default=None),
    copyright_status: CopyrightStatus = Form(default=CopyrightStatus.PENDING_VERIFICATION),
    attribution: str | None = Form(default=None),
    download_allowed: bool = Form(default=True),
    initial_status: ContentStatus = Form(default=ContentStatus.DRAFT),
    file: UploadFile = File(...),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PastPaperResponse:
    return await ContentService(db).create_past_paper(
        admin,
        title=title,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        exam_year=exam_year,
        exam_type=exam_type,
        session=session,
        paper_type=paper_type,
        language=language,
        total_marks=total_marks,
        duration_minutes=duration_minutes,
        source_name=source_name,
        source_url=source_url,
        copyright_status=copyright_status,
        attribution=attribution,
        download_allowed=download_allowed,
        initial_status=initial_status,
        pdf_file=file,
    )


@router.patch("/admin/past-papers/{paper_id}", response_model=PastPaperResponse)
async def admin_update_past_paper(
    paper_id: uuid.UUID,
    title: str | None = Form(default=None),
    board_id: uuid.UUID | None = Form(default=None),
    class_id: uuid.UUID | None = Form(default=None),
    subject_id: uuid.UUID | None = Form(default=None),
    exam_year: int | None = Form(default=None),
    exam_type: ExamType | None = Form(default=None),
    session: str | None = Form(default=None),
    paper_type: PaperType | None = Form(default=None),
    language: ContentLanguage | None = Form(default=None),
    total_marks: int | None = Form(default=None),
    duration_minutes: int | None = Form(default=None),
    source_name: str | None = Form(default=None),
    source_url: str | None = Form(default=None),
    copyright_status: CopyrightStatus | None = Form(default=None),
    attribution: str | None = Form(default=None),
    download_allowed: bool | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PastPaperResponse:
    return await ContentService(db).update_past_paper(
        admin,
        paper_id,
        title=title,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        exam_year=exam_year,
        exam_type=exam_type,
        session=session,
        paper_type=paper_type,
        language=language,
        total_marks=total_marks,
        duration_minutes=duration_minutes,
        source_name=source_name,
        source_url=source_url,
        copyright_status=copyright_status,
        attribution=attribution,
        download_allowed=download_allowed,
        pdf_file=file,
    )


@router.post("/admin/past-papers/{paper_id}/submit-review", response_model=PastPaperResponse)
def admin_submit_past_paper_review(
    paper_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PastPaperResponse:
    return ContentService(db).transition_past_paper_status(
        admin, paper_id, ContentStatus.PENDING_REVIEW
    )


@router.post("/admin/past-papers/{paper_id}/publish", response_model=PastPaperResponse)
def admin_publish_past_paper(
    paper_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PastPaperResponse:
    return ContentService(db).transition_past_paper_status(admin, paper_id, ContentStatus.PUBLISHED)


@router.post("/admin/past-papers/{paper_id}/archive", response_model=PastPaperResponse)
def admin_archive_past_paper(
    paper_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PastPaperResponse:
    return ContentService(db).transition_past_paper_status(admin, paper_id, ContentStatus.ARCHIVED)


@router.delete("/admin/past-papers/{paper_id}", response_model=MessageResponse)
def admin_delete_past_paper(
    paper_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ContentService(db).delete_past_paper(admin, paper_id)
    return MessageResponse(message="Past paper deleted successfully.")


# =============================================================================
# Model Papers
# =============================================================================
@router.get("/model-papers", response_model=PaginatedResponse[ModelPaperResponse])
def list_model_papers(
    search: str | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    academic_session_id: uuid.UUID | None = Query(default=None),
    paper_type: PaperType | None = Query(default=None),
    language: ContentLanguage | None = Query(default=None),
    status_filter: ContentStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ModelPaperResponse]:
    return ContentService(db).list_model_papers(
        current_user,
        search=search,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        paper_type=paper_type,
        language=language,
        status_filter=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get("/model-papers/{paper_id}", response_model=ModelPaperResponse)
def get_model_paper(
    paper_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ModelPaperResponse:
    return ContentService(db).get_model_paper(current_user, paper_id)


@router.get(
    "/model-papers/{paper_id}/file",
    dependencies=[Depends(rate_limit("file_download", max_requests=120, window_seconds=60))],
)
def get_model_paper_file(
    paper_id: uuid.UUID,
    download: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    stream, size, mime, filename, signed_url = ContentService(db).open_resource_file(
        current_user, ResourceType.MODEL_PAPER, paper_id, download=download
    )
    return build_file_stream_response(
        stream, size, mime, filename, signed_url, download=download
    )


@router.post(
    "/admin/model-papers",
    response_model=ModelPaperResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("admin_upload", max_requests=60, window_seconds=60))],
)
async def admin_create_model_paper(
    title: str = Form(...),
    board_id: uuid.UUID = Form(...),
    class_id: uuid.UUID = Form(...),
    subject_id: uuid.UUID = Form(...),
    academic_session_id: uuid.UUID | None = Form(default=None),
    paper_type: PaperType = Form(default=PaperType.COMBINED),
    language: ContentLanguage = Form(default=ContentLanguage.ENGLISH),
    total_marks: int | None = Form(default=None),
    duration_minutes: int | None = Form(default=None),
    source_name: str | None = Form(default=None),
    source_url: str | None = Form(default=None),
    copyright_status: CopyrightStatus = Form(default=CopyrightStatus.PENDING_VERIFICATION),
    attribution: str | None = Form(default=None),
    download_allowed: bool = Form(default=True),
    initial_status: ContentStatus = Form(default=ContentStatus.DRAFT),
    file: UploadFile = File(...),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ModelPaperResponse:
    return await ContentService(db).create_model_paper(
        admin,
        title=title,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        paper_type=paper_type,
        language=language,
        total_marks=total_marks,
        duration_minutes=duration_minutes,
        source_name=source_name,
        source_url=source_url,
        copyright_status=copyright_status,
        attribution=attribution,
        download_allowed=download_allowed,
        initial_status=initial_status,
        pdf_file=file,
    )


@router.patch("/admin/model-papers/{paper_id}", response_model=ModelPaperResponse)
async def admin_update_model_paper(
    paper_id: uuid.UUID,
    title: str | None = Form(default=None),
    board_id: uuid.UUID | None = Form(default=None),
    class_id: uuid.UUID | None = Form(default=None),
    subject_id: uuid.UUID | None = Form(default=None),
    academic_session_id: uuid.UUID | None = Form(default=None),
    clear_session: bool = Form(default=False),
    paper_type: PaperType | None = Form(default=None),
    language: ContentLanguage | None = Form(default=None),
    total_marks: int | None = Form(default=None),
    duration_minutes: int | None = Form(default=None),
    source_name: str | None = Form(default=None),
    source_url: str | None = Form(default=None),
    copyright_status: CopyrightStatus | None = Form(default=None),
    attribution: str | None = Form(default=None),
    download_allowed: bool | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ModelPaperResponse:
    return await ContentService(db).update_model_paper(
        admin,
        paper_id,
        title=title,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        clear_session=clear_session,
        paper_type=paper_type,
        language=language,
        total_marks=total_marks,
        duration_minutes=duration_minutes,
        source_name=source_name,
        source_url=source_url,
        copyright_status=copyright_status,
        attribution=attribution,
        download_allowed=download_allowed,
        pdf_file=file,
    )


@router.post("/admin/model-papers/{paper_id}/submit-review", response_model=ModelPaperResponse)
def admin_submit_model_paper_review(
    paper_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ModelPaperResponse:
    return ContentService(db).transition_model_paper_status(
        admin, paper_id, ContentStatus.PENDING_REVIEW
    )


@router.post("/admin/model-papers/{paper_id}/publish", response_model=ModelPaperResponse)
def admin_publish_model_paper(
    paper_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ModelPaperResponse:
    return ContentService(db).transition_model_paper_status(admin, paper_id, ContentStatus.PUBLISHED)


@router.post("/admin/model-papers/{paper_id}/archive", response_model=ModelPaperResponse)
def admin_archive_model_paper(
    paper_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ModelPaperResponse:
    return ContentService(db).transition_model_paper_status(admin, paper_id, ContentStatus.ARCHIVED)


@router.delete("/admin/model-papers/{paper_id}", response_model=MessageResponse)
def admin_delete_model_paper(
    paper_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ContentService(db).delete_model_paper(admin, paper_id)
    return MessageResponse(message="Model paper deleted successfully.")


# =============================================================================
# Pairing Schemes
# =============================================================================
@router.get("/pairing-schemes", response_model=PaginatedResponse[PairingSchemeResponse])
def list_pairing_schemes(
    search: str | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    academic_session_id: uuid.UUID | None = Query(default=None),
    scheme_year: int | None = Query(default=None),
    language: ContentLanguage | None = Query(default=None),
    status_filter: ContentStatus | None = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PairingSchemeResponse]:
    return ContentService(db).list_pairing_schemes(
        current_user,
        search=search,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        scheme_year=scheme_year,
        language=language,
        status_filter=status_filter,
        page=page,
        page_size=page_size,
    )


@router.get("/pairing-schemes/{scheme_id}", response_model=PairingSchemeResponse)
def get_pairing_scheme(
    scheme_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PairingSchemeResponse:
    return ContentService(db).get_pairing_scheme(current_user, scheme_id)


@router.get(
    "/pairing-schemes/{scheme_id}/file",
    dependencies=[Depends(rate_limit("file_download", max_requests=120, window_seconds=60))],
)
def get_pairing_scheme_file(
    scheme_id: uuid.UUID,
    download: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    stream, size, mime, filename, signed_url = ContentService(db).open_resource_file(
        current_user, ResourceType.PAIRING_SCHEME, scheme_id, download=download
    )
    return build_file_stream_response(
        stream, size, mime, filename, signed_url, download=download
    )


@router.get("/pairing-schemes/{scheme_id}/cover")
def get_pairing_scheme_cover(
    scheme_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> Response:
    from fastapi.responses import RedirectResponse, StreamingResponse

    stream, size, mime, signed_url = ContentService(db).open_pairing_scheme_cover(None, scheme_id)
    if signed_url:
        return RedirectResponse(url=signed_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)
    assert stream is not None
    return StreamingResponse(
        stream,
        media_type=mime,
        headers={"Content-Length": str(size), "Cache-Control": "public, max-age=3600"},
    )


@router.post(
    "/admin/pairing-schemes",
    response_model=PairingSchemeResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("admin_upload", max_requests=60, window_seconds=60))],
)
async def admin_create_pairing_scheme(
    title: str = Form(...),
    board_id: uuid.UUID = Form(...),
    class_id: uuid.UUID = Form(...),
    subject_id: uuid.UUID = Form(...),
    scheme_year: int = Form(...),
    academic_session_id: uuid.UUID | None = Form(default=None),
    language: ContentLanguage = Form(default=ContentLanguage.ENGLISH),
    description: str | None = Form(default=None),
    is_verified: bool = Form(default=False),
    source_name: str | None = Form(default=None),
    source_url: str | None = Form(default=None),
    copyright_status: CopyrightStatus = Form(default=CopyrightStatus.PENDING_VERIFICATION),
    attribution: str | None = Form(default=None),
    download_allowed: bool = Form(default=True),
    initial_status: ContentStatus = Form(default=ContentStatus.DRAFT),
    file: UploadFile = File(...),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PairingSchemeResponse:
    return await ContentService(db).create_pairing_scheme(
        admin,
        title=title,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        scheme_year=scheme_year,
        language=language,
        description=description,
        is_verified=is_verified,
        source_name=source_name,
        source_url=source_url,
        copyright_status=copyright_status,
        attribution=attribution,
        download_allowed=download_allowed,
        initial_status=initial_status,
        pdf_file=file,
    )


@router.patch("/admin/pairing-schemes/{scheme_id}", response_model=PairingSchemeResponse)
async def admin_update_pairing_scheme(
    scheme_id: uuid.UUID,
    title: str | None = Form(default=None),
    board_id: uuid.UUID | None = Form(default=None),
    class_id: uuid.UUID | None = Form(default=None),
    subject_id: uuid.UUID | None = Form(default=None),
    academic_session_id: uuid.UUID | None = Form(default=None),
    clear_session: bool = Form(default=False),
    scheme_year: int | None = Form(default=None),
    language: ContentLanguage | None = Form(default=None),
    description: str | None = Form(default=None),
    is_verified: bool | None = Form(default=None),
    source_name: str | None = Form(default=None),
    source_url: str | None = Form(default=None),
    copyright_status: CopyrightStatus | None = Form(default=None),
    attribution: str | None = Form(default=None),
    download_allowed: bool | None = Form(default=None),
    file: UploadFile | None = File(default=None),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PairingSchemeResponse:
    return await ContentService(db).update_pairing_scheme(
        admin,
        scheme_id,
        title=title,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        academic_session_id=academic_session_id,
        clear_session=clear_session,
        scheme_year=scheme_year,
        language=language,
        description=description,
        is_verified=is_verified,
        source_name=source_name,
        source_url=source_url,
        copyright_status=copyright_status,
        attribution=attribution,
        download_allowed=download_allowed,
        pdf_file=file,
    )


@router.post("/admin/pairing-schemes/{scheme_id}/submit-review", response_model=PairingSchemeResponse)
def admin_submit_pairing_scheme_review(
    scheme_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PairingSchemeResponse:
    return ContentService(db).transition_pairing_scheme_status(
        admin, scheme_id, ContentStatus.PENDING_REVIEW
    )


@router.post("/admin/pairing-schemes/{scheme_id}/publish", response_model=PairingSchemeResponse)
def admin_publish_pairing_scheme(
    scheme_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PairingSchemeResponse:
    return ContentService(db).transition_pairing_scheme_status(
        admin, scheme_id, ContentStatus.PUBLISHED
    )


@router.post("/admin/pairing-schemes/{scheme_id}/archive", response_model=PairingSchemeResponse)
def admin_archive_pairing_scheme(
    scheme_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PairingSchemeResponse:
    return ContentService(db).transition_pairing_scheme_status(
        admin, scheme_id, ContentStatus.ARCHIVED
    )


@router.delete("/admin/pairing-schemes/{scheme_id}", response_model=MessageResponse)
def admin_delete_pairing_scheme(
    scheme_id: uuid.UUID,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ContentService(db).delete_pairing_scheme(admin, scheme_id)
    return MessageResponse(message="Pairing scheme deleted successfully.")
