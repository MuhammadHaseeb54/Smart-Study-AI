from collections.abc import Iterator
import math
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import ensure_utc, utc_now
from app.models.content import (
    Book,
    Chapter,
    ContentLanguage,
    ContentStatus,
    CopyrightStatus,
    ExamType,
    LearningMaterial,
    MaterialType,
    ModelPaper,
    PairingScheme,
    PaperType,
    PastPaper,
    ResourceType,
)
from app.models.student import StudentProfile
from app.models.user import User, UserRole
from app.repositories.academic_repository import AcademicRepository
from app.repositories.content_repository import ContentRepository
from app.repositories.student_repository import StudentRepository
from app.schemas.academic import (
    AcademicClassResponse,
    AcademicSessionResponse,
    EducationBoardResponse,
)
from app.schemas.content import (
    AdminContentStatisticsResponse,
    AdminContentSummaryItemResponse,
    AdminRecentContentResponse,
    BookResponse,
    BookmarkCreateRequest,
    BookmarkResponse,
    ChapterCreate,
    ChapterReorderRequest,
    ChapterResponse,
    ChapterUpdate,
    ContentAuditLogResponse,
    ContentDistributionResponse,
    LearningMaterialResponse,
    LibraryResourceSummaryResponse,
    LibrarySubjectCardResponse,
    ModelPaperResponse,
    PaginatedResponse,
    PairingSchemeResponse,
    PastPaperResponse,
    StudentLibraryOverviewResponse,
)
from app.storage.base import StorageObjectNotFoundError, StorageProvider
from app.storage.factory import get_storage_provider
from app.storage.validation import (
    ValidatedUpload,
    validate_cover_image_upload,
    validate_pdf_upload,
)


def _paginate_meta(total: int, page: int, page_size: int) -> int:
    return max(1, math.ceil(total / page_size)) if total > 0 else 1


class ContentService:
    def __init__(self, db: Session, storage: StorageProvider | None = None) -> None:
        self.db = db
        self.repo = ContentRepository(db)
        self.academic_repo = AcademicRepository(db)
        self.student_repo = StudentRepository(db)
        self.storage = storage or get_storage_provider()
        self.settings = get_settings()

    # -------------------------------------------------------------------------
    # Helpers & Validation
    # -------------------------------------------------------------------------
    def _is_admin(self, user: User) -> bool:
        return user.role == UserRole.ADMIN

    def _get_student_profile_optional(self, user: User) -> StudentProfile | None:
        if user.role != UserRole.STUDENT:
            return None
        return self.student_repo.get_by_user_id(user.id)

    def _require_student_profile(self, user: User) -> StudentProfile:
        profile = self.student_repo.get_by_user_id(user.id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please complete your academic onboarding before using this feature.",
            )
        return profile

    def _validate_academic_refs(
        self,
        *,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
        academic_session_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
    ) -> None:
        if self.academic_repo.get_board(board_id) is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected education board does not exist.",
            )
        if self.academic_repo.get_class(class_id) is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected class does not exist.",
            )
        subject = self.academic_repo.get_subject(subject_id)
        if subject is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected subject does not exist.",
            )
        if subject.class_id != class_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Subject '{subject.name}' does not belong to the selected class.",
            )
        if subject.board_id is not None and subject.board_id != board_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Subject '{subject.name}' is not configured for the selected board.",
            )
        if academic_session_id is not None:
            if self.academic_repo.get_session(academic_session_id) is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected academic session does not exist.",
                )
        if chapter_id is not None:
            chapter = self.repo.get_chapter(chapter_id)
            if chapter is None:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected chapter does not exist.",
                )
            if chapter.book.class_id != class_id or chapter.book.subject_id != subject_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected chapter does not match the chosen class and subject.",
                )

    def _effective_status_filter(
        self, user: User, requested_status: ContentStatus | None
    ) -> ContentStatus | None:
        if self._is_admin(user):
            return requested_status
        return ContentStatus.PUBLISHED

    def _assert_resource_accessible(self, user: User, status_value: ContentStatus) -> None:
        if not self._is_admin(user) and status_value != ContentStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Resource not found.",
            )

    def _store_files_safely(
        self,
        uploads: list[ValidatedUpload],
    ) -> list[str]:
        stored_keys: list[str] = []
        try:
            for item in uploads:
                key = self.storage.save_file(item.storage_key, item.data, item.mime_type)
                stored_keys.append(key)
            return stored_keys
        except Exception as exc:
            for key in stored_keys:
                self.storage.delete_file(key)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to store uploaded file. Please try again.",
            ) from exc

    def _cleanup_keys(self, keys: list[str | None]) -> None:
        for key in keys:
            if key:
                self.storage.delete_file(key)

    def _prefix(self) -> str:
        return self.settings.API_V1_PREFIX

    # -------------------------------------------------------------------------
    # Serializers (Never expose raw internal storage keys)
    # -------------------------------------------------------------------------
    def _to_book_response(
        self,
        book: Book,
        bookmark_map: dict[tuple[ResourceType, uuid.UUID], uuid.UUID] | None = None,
    ) -> BookResponse:
        bm_id = (bookmark_map or {}).get((ResourceType.BOOK, book.id))
        active_chapters = [c for c in book.chapters if c.is_active]
        return BookResponse(
            id=book.id,
            title=book.title,
            description=book.description,
            board_id=book.board_id,
            class_id=book.class_id,
            subject_id=book.subject_id,
            academic_session_id=book.academic_session_id,
            board_name=book.board.name,
            class_name=book.academic_class.name,
            subject_name=book.subject.name,
            session_name=book.academic_session.name if book.academic_session else None,
            language=book.language,
            edition=book.edition,
            publisher=book.publisher,
            author=book.author,
            total_pages=book.total_pages,
            original_filename=book.original_filename,
            file_size=book.file_size,
            mime_type=book.mime_type,
            file_url=f"{self._prefix()}/books/{book.id}/file",
            cover_url=(
                f"{self._prefix()}/books/{book.id}/cover" if book.cover_image_key else None
            ),
            chapters_count=len(active_chapters),
            source_name=book.source_name,
            source_url=book.source_url,
            copyright_status=book.copyright_status,
            attribution=book.attribution,
            download_allowed=book.download_allowed,
            status=book.status,
            uploaded_by=book.uploaded_by,
            uploaded_by_name=book.uploader.full_name if book.uploader else None,
            published_by=book.published_by,
            published_at=ensure_utc(book.published_at) if book.published_at else None,
            created_at=ensure_utc(book.created_at),
            updated_at=ensure_utc(book.updated_at),
            is_bookmarked=bm_id is not None,
            bookmark_id=bm_id,
        )

    def _to_chapter_response(self, chapter: Chapter) -> ChapterResponse:
        return ChapterResponse(
            id=chapter.id,
            book_id=chapter.book_id,
            book_title=chapter.book.title if chapter.book else None,
            title=chapter.title,
            chapter_number=chapter.chapter_number,
            description=chapter.description,
            start_page=chapter.start_page,
            end_page=chapter.end_page,
            display_order=chapter.display_order,
            is_active=chapter.is_active,
            materials_count=len(chapter.learning_materials),
            created_at=ensure_utc(chapter.created_at),
            updated_at=ensure_utc(chapter.updated_at),
        )

    def _to_material_response(
        self,
        item: LearningMaterial,
        bookmark_map: dict[tuple[ResourceType, uuid.UUID], uuid.UUID] | None = None,
    ) -> LearningMaterialResponse:
        bm_id = (bookmark_map or {}).get((ResourceType.LEARNING_MATERIAL, item.id))
        return LearningMaterialResponse(
            id=item.id,
            title=item.title,
            description=item.description,
            material_type=item.material_type,
            board_id=item.board_id,
            class_id=item.class_id,
            subject_id=item.subject_id,
            chapter_id=item.chapter_id,
            chapter_title=item.chapter.title if item.chapter else None,
            chapter_number=item.chapter.chapter_number if item.chapter else None,
            book_id=item.chapter.book_id if item.chapter else None,
            academic_session_id=item.academic_session_id,
            board_name=item.board.name,
            class_name=item.academic_class.name,
            subject_name=item.subject.name,
            session_name=item.academic_session.name if item.academic_session else None,
            language=item.language,
            original_filename=item.original_filename,
            file_size=item.file_size,
            mime_type=item.mime_type,
            file_url=f"{self._prefix()}/learning-materials/{item.id}/file",
            source_name=item.source_name,
            source_url=item.source_url,
            copyright_status=item.copyright_status,
            attribution=item.attribution,
            download_allowed=item.download_allowed,
            status=item.status,
            uploaded_by=item.uploaded_by,
            uploaded_by_name=item.uploader.full_name if item.uploader else None,
            published_by=item.published_by,
            published_at=ensure_utc(item.published_at) if item.published_at else None,
            created_at=ensure_utc(item.created_at),
            updated_at=ensure_utc(item.updated_at),
            is_bookmarked=bm_id is not None,
            bookmark_id=bm_id,
        )

    def _to_past_paper_response(
        self,
        item: PastPaper,
        bookmark_map: dict[tuple[ResourceType, uuid.UUID], uuid.UUID] | None = None,
    ) -> PastPaperResponse:
        bm_id = (bookmark_map or {}).get((ResourceType.PAST_PAPER, item.id))
        return PastPaperResponse(
            id=item.id,
            title=item.title,
            board_id=item.board_id,
            class_id=item.class_id,
            subject_id=item.subject_id,
            board_name=item.board.name,
            class_name=item.academic_class.name,
            subject_name=item.subject.name,
            exam_year=item.exam_year,
            exam_type=item.exam_type,
            session=item.session,
            paper_type=item.paper_type,
            language=item.language,
            total_marks=item.total_marks,
            duration_minutes=item.duration_minutes,
            original_filename=item.original_filename,
            file_size=item.file_size,
            mime_type=item.mime_type,
            file_url=f"{self._prefix()}/past-papers/{item.id}/file",
            source_name=item.source_name,
            source_url=item.source_url,
            copyright_status=item.copyright_status,
            attribution=item.attribution,
            download_allowed=item.download_allowed,
            status=item.status,
            uploaded_by=item.uploaded_by,
            uploaded_by_name=item.uploader.full_name if item.uploader else None,
            published_by=item.published_by,
            published_at=ensure_utc(item.published_at) if item.published_at else None,
            created_at=ensure_utc(item.created_at),
            updated_at=ensure_utc(item.updated_at),
            is_bookmarked=bm_id is not None,
            bookmark_id=bm_id,
        )

    def _to_model_paper_response(
        self,
        item: ModelPaper,
        bookmark_map: dict[tuple[ResourceType, uuid.UUID], uuid.UUID] | None = None,
    ) -> ModelPaperResponse:
        bm_id = (bookmark_map or {}).get((ResourceType.MODEL_PAPER, item.id))
        return ModelPaperResponse(
            id=item.id,
            title=item.title,
            board_id=item.board_id,
            class_id=item.class_id,
            subject_id=item.subject_id,
            academic_session_id=item.academic_session_id,
            board_name=item.board.name,
            class_name=item.academic_class.name,
            subject_name=item.subject.name,
            session_name=item.academic_session.name if item.academic_session else None,
            paper_type=item.paper_type,
            language=item.language,
            total_marks=item.total_marks,
            duration_minutes=item.duration_minutes,
            original_filename=item.original_filename,
            file_size=item.file_size,
            mime_type=item.mime_type,
            file_url=f"{self._prefix()}/model-papers/{item.id}/file",
            source_name=item.source_name,
            source_url=item.source_url,
            copyright_status=item.copyright_status,
            attribution=item.attribution,
            download_allowed=item.download_allowed,
            status=item.status,
            uploaded_by=item.uploaded_by,
            uploaded_by_name=item.uploader.full_name if item.uploader else None,
            published_by=item.published_by,
            published_at=ensure_utc(item.published_at) if item.published_at else None,
            created_at=ensure_utc(item.created_at),
            updated_at=ensure_utc(item.updated_at),
            is_bookmarked=bm_id is not None,
            bookmark_id=bm_id,
        )

    def _to_pairing_scheme_response(
        self,
        item: PairingScheme,
        bookmark_map: dict[tuple[ResourceType, uuid.UUID], uuid.UUID] | None = None,
    ) -> PairingSchemeResponse:
        bm_id = (bookmark_map or {}).get((ResourceType.PAIRING_SCHEME, item.id))
        return PairingSchemeResponse(
            id=item.id,
            title=item.title,
            board_id=item.board_id,
            class_id=item.class_id,
            subject_id=item.subject_id,
            academic_session_id=item.academic_session_id,
            board_name=item.board.name,
            class_name=item.academic_class.name,
            subject_name=item.subject.name,
            session_name=item.academic_session.name if item.academic_session else None,
            scheme_year=item.scheme_year,
            language=item.language,
            description=item.description,
            is_verified=item.is_verified,
            original_filename=item.original_filename,
            file_size=item.file_size,
            mime_type=item.mime_type,
            file_url=f"{self._prefix()}/pairing-schemes/{item.id}/file",
            cover_url=f"{self._prefix()}/pairing-schemes/{item.id}/cover",
            source_name=item.source_name,
            source_url=item.source_url,
            copyright_status=item.copyright_status,
            attribution=item.attribution,
            download_allowed=item.download_allowed,
            status=item.status,
            uploaded_by=item.uploaded_by,
            uploaded_by_name=item.uploader.full_name if item.uploader else None,
            published_by=item.published_by,
            published_at=ensure_utc(item.published_at) if item.published_at else None,
            created_at=ensure_utc(item.created_at),
            updated_at=ensure_utc(item.updated_at),
            is_bookmarked=bm_id is not None,
            bookmark_id=bm_id,
        )

    def _bookmark_map_for_user(
        self, user: User, resource_type: ResourceType | None = None
    ) -> dict[tuple[ResourceType, uuid.UUID], uuid.UUID]:
        profile = self._get_student_profile_optional(user)
        if profile is None:
            return {}
        return self.repo.get_bookmark_map(profile.id, resource_type=resource_type)

    # -------------------------------------------------------------------------
    # Books
    # -------------------------------------------------------------------------
    def list_books(
        self,
        user: User,
        *,
        search: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        language: ContentLanguage | None = None,
        status_filter: ContentStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[BookResponse]:
        eff_status = self._effective_status_filter(user, status_filter)
        items, total = self.repo.list_books(
            search=search,
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            academic_session_id=academic_session_id,
            language=language,
            status=eff_status,
            page=page,
            page_size=page_size,
        )
        bmap = self._bookmark_map_for_user(user, ResourceType.BOOK)
        return PaginatedResponse(
            items=[self._to_book_response(b, bmap) for b in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_paginate_meta(total, page, page_size),
        )

    def get_book(self, user: User, book_id: uuid.UUID) -> BookResponse:
        book = self.repo.get_book(book_id)
        if book is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Textbook not found.")
        self._assert_resource_accessible(user, book.status)
        bmap = self._bookmark_map_for_user(user, ResourceType.BOOK)
        return self._to_book_response(book, bmap)

    async def create_book(
        self,
        admin: User,
        *,
        title: str,
        description: str | None,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
        academic_session_id: uuid.UUID | None,
        language: ContentLanguage,
        edition: str | None,
        publisher: str | None,
        author: str | None,
        source_name: str | None,
        source_url: str | None,
        copyright_status: CopyrightStatus,
        attribution: str | None,
        download_allowed: bool,
        initial_status: ContentStatus,
        pdf_file: UploadFile,
        cover_image: UploadFile | None = None,
    ) -> BookResponse:
        clean_title = " ".join(title.strip().split())
        if len(clean_title) < 2:
            raise HTTPException(status_code=422, detail="Book title must be at least 2 characters.")
        if initial_status not in {ContentStatus.DRAFT, ContentStatus.PENDING_REVIEW}:
            initial_status = ContentStatus.DRAFT

        self._validate_academic_refs(
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            academic_session_id=academic_session_id,
        )

        validated_pdf = await validate_pdf_upload(pdf_file, folder="books")
        validated_cover: ValidatedUpload | None = None
        if cover_image is not None and cover_image.filename:
            validated_cover = await validate_cover_image_upload(cover_image)

        uploads = [validated_pdf] + ([validated_cover] if validated_cover else [])
        stored_keys = self._store_files_safely(uploads)

        try:
            book = Book(
                title=clean_title,
                description=description.strip() if description else None,
                board_id=board_id,
                class_id=class_id,
                subject_id=subject_id,
                academic_session_id=academic_session_id,
                language=language,
                edition=edition.strip() if edition else None,
                publisher=publisher.strip() if publisher else None,
                author=author.strip() if author else None,
                cover_image_key=validated_cover.storage_key if validated_cover else None,
                file_key=validated_pdf.storage_key,
                original_filename=validated_pdf.safe_original_filename,
                file_size=validated_pdf.file_size,
                mime_type=validated_pdf.mime_type,
                total_pages=validated_pdf.total_pages,
                source_name=source_name.strip() if source_name else None,
                source_url=source_url.strip() if source_url else None,
                copyright_status=copyright_status,
                attribution=attribution.strip() if attribution else None,
                download_allowed=download_allowed,
                status=initial_status,
                uploaded_by=admin.id,
            )
            self.repo.save_book(book)
            self.repo.add_audit_log(
                resource_type=ResourceType.BOOK.value,
                resource_id=book.id,
                action="uploaded",
                actor_id=admin.id,
                details=f"Uploaded textbook '{book.title}' ({book.status.value})",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self._cleanup_keys(stored_keys)
            raise

        refreshed = self.repo.get_book(book.id)
        assert refreshed is not None
        return self._to_book_response(refreshed)

    async def update_book(
        self,
        admin: User,
        book_id: uuid.UUID,
        *,
        title: str | None = None,
        description: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        clear_session: bool = False,
        language: ContentLanguage | None = None,
        edition: str | None = None,
        publisher: str | None = None,
        author: str | None = None,
        source_name: str | None = None,
        source_url: str | None = None,
        copyright_status: CopyrightStatus | None = None,
        attribution: str | None = None,
        download_allowed: bool | None = None,
        pdf_file: UploadFile | None = None,
        cover_image: UploadFile | None = None,
    ) -> BookResponse:
        book = self.repo.get_book(book_id)
        if book is None:
            raise HTTPException(status_code=404, detail="Textbook not found.")

        new_board = board_id or book.board_id
        new_class = class_id or book.class_id
        new_subject = subject_id or book.subject_id
        new_session = None if clear_session else (academic_session_id or book.academic_session_id)
        self._validate_academic_refs(
            board_id=new_board,
            class_id=new_class,
            subject_id=new_subject,
            academic_session_id=new_session,
        )

        new_uploads: list[ValidatedUpload] = []
        validated_pdf: ValidatedUpload | None = None
        validated_cover: ValidatedUpload | None = None
        if pdf_file is not None and pdf_file.filename:
            validated_pdf = await validate_pdf_upload(pdf_file, folder="books")
            new_uploads.append(validated_pdf)
        if cover_image is not None and cover_image.filename:
            validated_cover = await validate_cover_image_upload(cover_image)
            new_uploads.append(validated_cover)

        stored_new_keys = self._store_files_safely(new_uploads) if new_uploads else []
        old_keys_to_delete: list[str | None] = []

        try:
            if title is not None:
                cleaned = " ".join(title.strip().split())
                if len(cleaned) < 2:
                    raise HTTPException(status_code=422, detail="Title must be at least 2 characters.")
                book.title = cleaned
            if description is not None:
                book.description = description.strip() or None
            book.board_id = new_board
            book.class_id = new_class
            book.subject_id = new_subject
            book.academic_session_id = new_session
            if language is not None:
                book.language = language
            if edition is not None:
                book.edition = edition.strip() or None
            if publisher is not None:
                book.publisher = publisher.strip() or None
            if author is not None:
                book.author = author.strip() or None
            if source_name is not None:
                book.source_name = source_name.strip() or None
            if source_url is not None:
                book.source_url = source_url.strip() or None
            if copyright_status is not None:
                book.copyright_status = copyright_status
            if attribution is not None:
                book.attribution = attribution.strip() or None
            if download_allowed is not None:
                book.download_allowed = download_allowed

            if validated_pdf is not None:
                old_keys_to_delete.append(book.file_key)
                book.file_key = validated_pdf.storage_key
                book.original_filename = validated_pdf.safe_original_filename
                book.file_size = validated_pdf.file_size
                book.mime_type = validated_pdf.mime_type
                book.total_pages = validated_pdf.total_pages
            if validated_cover is not None:
                old_keys_to_delete.append(book.cover_image_key)
                book.cover_image_key = validated_cover.storage_key

            self.repo.save_book(book)
            self.repo.add_audit_log(
                resource_type=ResourceType.BOOK.value,
                resource_id=book.id,
                action="updated",
                actor_id=admin.id,
                details=f"Updated textbook '{book.title}'",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self._cleanup_keys(stored_new_keys)
            raise

        self._cleanup_keys(old_keys_to_delete)
        self.db.expire_all()
        refreshed = self.repo.get_book(book.id)
        assert refreshed is not None
        return self._to_book_response(refreshed)

    def transition_book_status(
        self, admin: User, book_id: uuid.UUID, target_status: ContentStatus
    ) -> BookResponse:
        book = self.repo.get_book(book_id)
        if book is None:
            raise HTTPException(status_code=404, detail="Textbook not found.")
        book.status = target_status
        if target_status == ContentStatus.PUBLISHED:
            book.published_by = admin.id
            book.published_at = utc_now()
        self.repo.save_book(book)
        self.repo.add_audit_log(
            resource_type=ResourceType.BOOK.value,
            resource_id=book.id,
            action=target_status.value,
            actor_id=admin.id,
            details=f"Changed textbook '{book.title}' status to {target_status.value}",
        )
        self.db.commit()
        refreshed = self.repo.get_book(book.id)
        assert refreshed is not None
        return self._to_book_response(refreshed)

    def delete_book(self, admin: User, book_id: uuid.UUID) -> None:
        book = self.repo.get_book(book_id)
        if book is None:
            raise HTTPException(status_code=404, detail="Textbook not found.")
        if book.status == ContentStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Archive a published textbook before deleting it.",
            )
        keys = [book.file_key, book.cover_image_key]
        title = book.title
        self.repo.delete_book(book)
        self.repo.add_audit_log(
            resource_type=ResourceType.BOOK.value,
            resource_id=book_id,
            action="deleted",
            actor_id=admin.id,
            details=f"Deleted textbook '{title}'",
        )
        self.db.commit()
        self._cleanup_keys(keys)

    # -------------------------------------------------------------------------
    # Chapters
    # -------------------------------------------------------------------------
    def list_book_chapters(self, user: User, book_id: uuid.UUID) -> list[ChapterResponse]:
        book = self.repo.get_book(book_id)
        if book is None:
            raise HTTPException(status_code=404, detail="Textbook not found.")
        self._assert_resource_accessible(user, book.status)
        chapters = self.repo.list_chapters(
            book_id=book_id,
            active_only=not self._is_admin(user),
        )
        return [self._to_chapter_response(c) for c in chapters]

    def list_chapters(
        self,
        user: User,
        *,
        book_id: uuid.UUID | None = None,
        search: str | None = None,
    ) -> list[ChapterResponse]:
        is_admin = self._is_admin(user)
        chapters = self.repo.list_chapters(
            book_id=book_id,
            search=search,
            active_only=not is_admin,
            published_books_only=not is_admin,
        )
        return [self._to_chapter_response(c) for c in chapters]

    def create_chapter(self, admin: User, payload: ChapterCreate) -> ChapterResponse:
        book = self.repo.get_book(payload.book_id)
        if book is None:
            raise HTTPException(status_code=404, detail="Textbook not found.")
        if (
            book.total_pages
            and payload.end_page
            and payload.end_page > book.total_pages
        ):
            raise HTTPException(
                status_code=422,
                detail=f"End page ({payload.end_page}) exceeds book page count ({book.total_pages}).",
            )
        next_order = payload.display_order or (len(book.chapters) + 1)
        chapter = Chapter(
            book_id=payload.book_id,
            title=payload.title,
            chapter_number=payload.chapter_number,
            description=payload.description.strip() if payload.description else None,
            start_page=payload.start_page,
            end_page=payload.end_page,
            display_order=next_order,
            is_active=payload.is_active,
        )
        self.repo.save_chapter(chapter)
        self.repo.add_audit_log(
            resource_type="chapter",
            resource_id=chapter.id,
            action="chapter_added",
            actor_id=admin.id,
            details=f"Added chapter '{chapter.chapter_number}: {chapter.title}' to '{book.title}'",
        )
        self.db.commit()
        refreshed = self.repo.get_chapter(chapter.id)
        assert refreshed is not None
        return self._to_chapter_response(refreshed)

    def update_chapter(
        self, admin: User, chapter_id: uuid.UUID, payload: ChapterUpdate
    ) -> ChapterResponse:
        chapter = self.repo.get_chapter(chapter_id)
        if chapter is None:
            raise HTTPException(status_code=404, detail="Chapter not found.")
        updates = payload.model_dump(exclude_unset=True)
        new_start = updates.get("start_page", chapter.start_page)
        new_end = updates.get("end_page", chapter.end_page)
        if new_start is not None and new_end is not None and new_end < new_start:
            raise HTTPException(status_code=422, detail="End page cannot be less than start page.")
        for field, value in updates.items():
            setattr(chapter, field, value)
        self.repo.save_chapter(chapter)
        self.repo.add_audit_log(
            resource_type="chapter",
            resource_id=chapter.id,
            action="chapter_updated",
            actor_id=admin.id,
            details=f"Updated chapter '{chapter.title}'",
        )
        self.db.commit()
        refreshed = self.repo.get_chapter(chapter.id)
        assert refreshed is not None
        return self._to_chapter_response(refreshed)

    def reorder_chapters(self, admin: User, payload: ChapterReorderRequest) -> list[ChapterResponse]:
        book = self.repo.get_book(payload.book_id)
        if book is None:
            raise HTTPException(status_code=404, detail="Textbook not found.")
        chapter_map = {c.id: c for c in book.chapters}
        for item in payload.items:
            chapter = chapter_map.get(item.chapter_id)
            if chapter is None:
                raise HTTPException(
                    status_code=400,
                    detail=f"Chapter {item.chapter_id} does not belong to this textbook.",
                )
            chapter.display_order = item.display_order
            self.repo.save_chapter(chapter)
        self.repo.add_audit_log(
            resource_type=ResourceType.BOOK.value,
            resource_id=book.id,
            action="chapters_reordered",
            actor_id=admin.id,
            details=f"Reordered chapters for '{book.title}'",
        )
        self.db.commit()
        return self.list_book_chapters(admin, payload.book_id)

    def delete_chapter(self, admin: User, chapter_id: uuid.UUID, *, force: bool = False) -> None:
        chapter = self.repo.get_chapter(chapter_id)
        if chapter is None:
            raise HTTPException(status_code=404, detail="Chapter not found.")
        linked_count = self.repo.count_chapter_materials(chapter_id)
        if linked_count > 0 and not force:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"This chapter is linked to {linked_count} learning material(s). "
                    "Confirm deletion with force=true to unlink them and delete the chapter."
                ),
            )
        title = chapter.title
        self.repo.delete_chapter(chapter)
        self.repo.add_audit_log(
            resource_type="chapter",
            resource_id=chapter_id,
            action="chapter_deleted",
            actor_id=admin.id,
            details=f"Deleted chapter '{title}' (force={force})",
        )
        self.db.commit()

    # -------------------------------------------------------------------------
    # Learning Materials
    # -------------------------------------------------------------------------
    def list_learning_materials(
        self,
        user: User,
        *,
        search: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        book_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        material_type: MaterialType | None = None,
        language: ContentLanguage | None = None,
        status_filter: ContentStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[LearningMaterialResponse]:
        eff_status = self._effective_status_filter(user, status_filter)
        items, total = self.repo.list_learning_materials(
            search=search,
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            chapter_id=chapter_id,
            book_id=book_id,
            academic_session_id=academic_session_id,
            material_type=material_type,
            language=language,
            status=eff_status,
            page=page,
            page_size=page_size,
        )
        bmap = self._bookmark_map_for_user(user, ResourceType.LEARNING_MATERIAL)
        return PaginatedResponse(
            items=[self._to_material_response(i, bmap) for i in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_paginate_meta(total, page, page_size),
        )

    def get_learning_material(self, user: User, material_id: uuid.UUID) -> LearningMaterialResponse:
        item = self.repo.get_learning_material(material_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Learning material not found.")
        self._assert_resource_accessible(user, item.status)
        bmap = self._bookmark_map_for_user(user, ResourceType.LEARNING_MATERIAL)
        return self._to_material_response(item, bmap)

    async def create_learning_material(
        self,
        admin: User,
        *,
        title: str,
        description: str | None,
        material_type: MaterialType,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
        chapter_id: uuid.UUID | None,
        academic_session_id: uuid.UUID | None,
        language: ContentLanguage,
        source_name: str | None,
        source_url: str | None,
        copyright_status: CopyrightStatus,
        attribution: str | None,
        download_allowed: bool,
        initial_status: ContentStatus,
        pdf_file: UploadFile,
    ) -> LearningMaterialResponse:
        clean_title = " ".join(title.strip().split())
        if len(clean_title) < 2:
            raise HTTPException(status_code=422, detail="Title must be at least 2 characters.")
        if initial_status not in {ContentStatus.DRAFT, ContentStatus.PENDING_REVIEW}:
            initial_status = ContentStatus.DRAFT

        self._validate_academic_refs(
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            academic_session_id=academic_session_id,
            chapter_id=chapter_id,
        )
        validated_pdf = await validate_pdf_upload(pdf_file, folder="materials")
        stored_keys = self._store_files_safely([validated_pdf])

        try:
            item = LearningMaterial(
                title=clean_title,
                description=description.strip() if description else None,
                material_type=material_type,
                board_id=board_id,
                class_id=class_id,
                subject_id=subject_id,
                chapter_id=chapter_id,
                academic_session_id=academic_session_id,
                language=language,
                file_key=validated_pdf.storage_key,
                original_filename=validated_pdf.safe_original_filename,
                file_size=validated_pdf.file_size,
                mime_type=validated_pdf.mime_type,
                source_name=source_name.strip() if source_name else None,
                source_url=source_url.strip() if source_url else None,
                copyright_status=copyright_status,
                attribution=attribution.strip() if attribution else None,
                download_allowed=download_allowed,
                status=initial_status,
                uploaded_by=admin.id,
            )
            self.repo.save_learning_material(item)
            self.repo.add_audit_log(
                resource_type=ResourceType.LEARNING_MATERIAL.value,
                resource_id=item.id,
                action="uploaded",
                actor_id=admin.id,
                details=f"Uploaded {material_type.value}: '{item.title}'",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self._cleanup_keys(stored_keys)
            raise

        refreshed = self.repo.get_learning_material(item.id)
        assert refreshed is not None
        return self._to_material_response(refreshed)

    async def update_learning_material(
        self,
        admin: User,
        material_id: uuid.UUID,
        *,
        title: str | None = None,
        description: str | None = None,
        material_type: MaterialType | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        clear_chapter: bool = False,
        academic_session_id: uuid.UUID | None = None,
        clear_session: bool = False,
        language: ContentLanguage | None = None,
        source_name: str | None = None,
        source_url: str | None = None,
        copyright_status: CopyrightStatus | None = None,
        attribution: str | None = None,
        download_allowed: bool | None = None,
        pdf_file: UploadFile | None = None,
    ) -> LearningMaterialResponse:
        item = self.repo.get_learning_material(material_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Learning material not found.")

        new_board = board_id or item.board_id
        new_class = class_id or item.class_id
        new_subject = subject_id or item.subject_id
        new_chapter = None if clear_chapter else (chapter_id or item.chapter_id)
        new_session = None if clear_session else (academic_session_id or item.academic_session_id)
        self._validate_academic_refs(
            board_id=new_board,
            class_id=new_class,
            subject_id=new_subject,
            academic_session_id=new_session,
            chapter_id=new_chapter,
        )

        validated_pdf: ValidatedUpload | None = None
        stored_new_keys: list[str] = []
        old_keys: list[str | None] = []
        if pdf_file is not None and pdf_file.filename:
            validated_pdf = await validate_pdf_upload(pdf_file, folder="materials")
            stored_new_keys = self._store_files_safely([validated_pdf])

        try:
            if title is not None:
                item.title = " ".join(title.strip().split())
            if description is not None:
                item.description = description.strip() or None
            if material_type is not None:
                item.material_type = material_type
            item.board_id = new_board
            item.class_id = new_class
            item.subject_id = new_subject
            item.chapter_id = new_chapter
            item.academic_session_id = new_session
            if language is not None:
                item.language = language
            if source_name is not None:
                item.source_name = source_name.strip() or None
            if source_url is not None:
                item.source_url = source_url.strip() or None
            if copyright_status is not None:
                item.copyright_status = copyright_status
            if attribution is not None:
                item.attribution = attribution.strip() or None
            if download_allowed is not None:
                item.download_allowed = download_allowed
            if validated_pdf is not None:
                old_keys.append(item.file_key)
                item.file_key = validated_pdf.storage_key
                item.original_filename = validated_pdf.safe_original_filename
                item.file_size = validated_pdf.file_size
                item.mime_type = validated_pdf.mime_type

            self.repo.save_learning_material(item)
            self.repo.add_audit_log(
                resource_type=ResourceType.LEARNING_MATERIAL.value,
                resource_id=item.id,
                action="updated",
                actor_id=admin.id,
                details=f"Updated learning material '{item.title}'",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self._cleanup_keys(stored_new_keys)
            raise

        self._cleanup_keys(old_keys)
        self.db.expire_all()
        refreshed = self.repo.get_learning_material(item.id)
        assert refreshed is not None
        return self._to_material_response(refreshed)

    def transition_learning_material_status(
        self, admin: User, material_id: uuid.UUID, target_status: ContentStatus
    ) -> LearningMaterialResponse:
        item = self.repo.get_learning_material(material_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Learning material not found.")
        item.status = target_status
        if target_status == ContentStatus.PUBLISHED:
            item.published_by = admin.id
            item.published_at = utc_now()
        self.repo.save_learning_material(item)
        self.repo.add_audit_log(
            resource_type=ResourceType.LEARNING_MATERIAL.value,
            resource_id=item.id,
            action=target_status.value,
            actor_id=admin.id,
            details=f"Changed learning material '{item.title}' status to {target_status.value}",
        )
        self.db.commit()
        refreshed = self.repo.get_learning_material(item.id)
        assert refreshed is not None
        return self._to_material_response(refreshed)

    def delete_learning_material(self, admin: User, material_id: uuid.UUID) -> None:
        item = self.repo.get_learning_material(material_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Learning material not found.")
        if item.status == ContentStatus.PUBLISHED:
            raise HTTPException(
                status_code=409,
                detail="Archive a published learning material before deleting it.",
            )
        file_key = item.file_key
        title = item.title
        self.repo.delete_learning_material(item)
        self.repo.add_audit_log(
            resource_type=ResourceType.LEARNING_MATERIAL.value,
            resource_id=material_id,
            action="deleted",
            actor_id=admin.id,
            details=f"Deleted learning material '{title}'",
        )
        self.db.commit()
        self._cleanup_keys([file_key])

    # -------------------------------------------------------------------------
    # Past Papers
    # -------------------------------------------------------------------------
    def list_past_papers(
        self,
        user: User,
        *,
        search: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        exam_year: int | None = None,
        exam_type: ExamType | None = None,
        paper_type: PaperType | None = None,
        language: ContentLanguage | None = None,
        status_filter: ContentStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[PastPaperResponse]:
        eff_status = self._effective_status_filter(user, status_filter)
        items, total = self.repo.list_past_papers(
            search=search,
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            exam_year=exam_year,
            exam_type=exam_type,
            paper_type=paper_type,
            language=language,
            status=eff_status,
            page=page,
            page_size=page_size,
        )
        bmap = self._bookmark_map_for_user(user, ResourceType.PAST_PAPER)
        return PaginatedResponse(
            items=[self._to_past_paper_response(i, bmap) for i in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_paginate_meta(total, page, page_size),
        )

    def get_past_paper(self, user: User, paper_id: uuid.UUID) -> PastPaperResponse:
        item = self.repo.get_past_paper(paper_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Past paper not found.")
        self._assert_resource_accessible(user, item.status)
        bmap = self._bookmark_map_for_user(user, ResourceType.PAST_PAPER)
        return self._to_past_paper_response(item, bmap)

    async def create_past_paper(
        self,
        admin: User,
        *,
        title: str,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
        exam_year: int,
        exam_type: ExamType,
        session: str | None,
        paper_type: PaperType,
        language: ContentLanguage,
        total_marks: int | None,
        duration_minutes: int | None,
        source_name: str | None,
        source_url: str | None,
        copyright_status: CopyrightStatus,
        attribution: str | None,
        download_allowed: bool,
        initial_status: ContentStatus,
        pdf_file: UploadFile,
    ) -> PastPaperResponse:
        if exam_year < 1980 or exam_year > 2100:
            raise HTTPException(status_code=422, detail="Exam year must be between 1980 and 2100.")
        if initial_status not in {ContentStatus.DRAFT, ContentStatus.PENDING_REVIEW}:
            initial_status = ContentStatus.DRAFT

        self._validate_academic_refs(board_id=board_id, class_id=class_id, subject_id=subject_id)
        validated_pdf = await validate_pdf_upload(pdf_file, folder="past-papers")
        stored_keys = self._store_files_safely([validated_pdf])

        try:
            item = PastPaper(
                title=" ".join(title.strip().split()),
                board_id=board_id,
                class_id=class_id,
                subject_id=subject_id,
                exam_year=exam_year,
                exam_type=exam_type,
                session=session.strip() if session else None,
                paper_type=paper_type,
                language=language,
                file_key=validated_pdf.storage_key,
                original_filename=validated_pdf.safe_original_filename,
                file_size=validated_pdf.file_size,
                mime_type=validated_pdf.mime_type,
                total_marks=total_marks,
                duration_minutes=duration_minutes,
                source_name=source_name.strip() if source_name else None,
                source_url=source_url.strip() if source_url else None,
                copyright_status=copyright_status,
                attribution=attribution.strip() if attribution else None,
                download_allowed=download_allowed,
                status=initial_status,
                uploaded_by=admin.id,
            )
            self.repo.save_past_paper(item)
            self.repo.add_audit_log(
                resource_type=ResourceType.PAST_PAPER.value,
                resource_id=item.id,
                action="uploaded",
                actor_id=admin.id,
                details=f"Uploaded past paper '{item.title}' ({item.exam_year})",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self._cleanup_keys(stored_keys)
            raise

        refreshed = self.repo.get_past_paper(item.id)
        assert refreshed is not None
        return self._to_past_paper_response(refreshed)

    async def update_past_paper(
        self,
        admin: User,
        paper_id: uuid.UUID,
        *,
        title: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        exam_year: int | None = None,
        exam_type: ExamType | None = None,
        session: str | None = None,
        paper_type: PaperType | None = None,
        language: ContentLanguage | None = None,
        total_marks: int | None = None,
        duration_minutes: int | None = None,
        source_name: str | None = None,
        source_url: str | None = None,
        copyright_status: CopyrightStatus | None = None,
        attribution: str | None = None,
        download_allowed: bool | None = None,
        pdf_file: UploadFile | None = None,
    ) -> PastPaperResponse:
        item = self.repo.get_past_paper(paper_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Past paper not found.")

        new_board = board_id or item.board_id
        new_class = class_id or item.class_id
        new_subject = subject_id or item.subject_id
        self._validate_academic_refs(
            board_id=new_board, class_id=new_class, subject_id=new_subject
        )

        validated_pdf: ValidatedUpload | None = None
        stored_new_keys: list[str] = []
        old_keys: list[str | None] = []
        if pdf_file is not None and pdf_file.filename:
            validated_pdf = await validate_pdf_upload(pdf_file, folder="past-papers")
            stored_new_keys = self._store_files_safely([validated_pdf])

        try:
            if title is not None:
                item.title = " ".join(title.strip().split())
            item.board_id = new_board
            item.class_id = new_class
            item.subject_id = new_subject
            if exam_year is not None:
                item.exam_year = exam_year
            if exam_type is not None:
                item.exam_type = exam_type
            if session is not None:
                item.session = session.strip() or None
            if paper_type is not None:
                item.paper_type = paper_type
            if language is not None:
                item.language = language
            if total_marks is not None:
                item.total_marks = total_marks
            if duration_minutes is not None:
                item.duration_minutes = duration_minutes
            if source_name is not None:
                item.source_name = source_name.strip() or None
            if source_url is not None:
                item.source_url = source_url.strip() or None
            if copyright_status is not None:
                item.copyright_status = copyright_status
            if attribution is not None:
                item.attribution = attribution.strip() or None
            if download_allowed is not None:
                item.download_allowed = download_allowed
            if validated_pdf is not None:
                old_keys.append(item.file_key)
                item.file_key = validated_pdf.storage_key
                item.original_filename = validated_pdf.safe_original_filename
                item.file_size = validated_pdf.file_size
                item.mime_type = validated_pdf.mime_type

            self.repo.save_past_paper(item)
            self.repo.add_audit_log(
                resource_type=ResourceType.PAST_PAPER.value,
                resource_id=item.id,
                action="updated",
                actor_id=admin.id,
                details=f"Updated past paper '{item.title}'",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self._cleanup_keys(stored_new_keys)
            raise

        self._cleanup_keys(old_keys)
        self.db.expire_all()
        refreshed = self.repo.get_past_paper(item.id)
        assert refreshed is not None
        return self._to_past_paper_response(refreshed)

    def transition_past_paper_status(
        self, admin: User, paper_id: uuid.UUID, target_status: ContentStatus
    ) -> PastPaperResponse:
        item = self.repo.get_past_paper(paper_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Past paper not found.")
        item.status = target_status
        if target_status == ContentStatus.PUBLISHED:
            item.published_by = admin.id
            item.published_at = utc_now()
        self.repo.save_past_paper(item)
        self.repo.add_audit_log(
            resource_type=ResourceType.PAST_PAPER.value,
            resource_id=item.id,
            action=target_status.value,
            actor_id=admin.id,
            details=f"Changed past paper '{item.title}' status to {target_status.value}",
        )
        self.db.commit()
        refreshed = self.repo.get_past_paper(item.id)
        assert refreshed is not None
        return self._to_past_paper_response(refreshed)

    def delete_past_paper(self, admin: User, paper_id: uuid.UUID) -> None:
        item = self.repo.get_past_paper(paper_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Past paper not found.")
        if item.status == ContentStatus.PUBLISHED:
            raise HTTPException(status_code=409, detail="Archive a published past paper before deleting it.")
        file_key = item.file_key
        title = item.title
        self.repo.delete_past_paper(item)
        self.repo.add_audit_log(
            resource_type=ResourceType.PAST_PAPER.value,
            resource_id=paper_id,
            action="deleted",
            actor_id=admin.id,
            details=f"Deleted past paper '{title}'",
        )
        self.db.commit()
        self._cleanup_keys([file_key])

    # -------------------------------------------------------------------------
    # Model Papers
    # -------------------------------------------------------------------------
    def list_model_papers(
        self,
        user: User,
        *,
        search: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        paper_type: PaperType | None = None,
        language: ContentLanguage | None = None,
        status_filter: ContentStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[ModelPaperResponse]:
        eff_status = self._effective_status_filter(user, status_filter)
        items, total = self.repo.list_model_papers(
            search=search,
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            academic_session_id=academic_session_id,
            paper_type=paper_type,
            language=language,
            status=eff_status,
            page=page,
            page_size=page_size,
        )
        bmap = self._bookmark_map_for_user(user, ResourceType.MODEL_PAPER)
        return PaginatedResponse(
            items=[self._to_model_paper_response(i, bmap) for i in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_paginate_meta(total, page, page_size),
        )

    def get_model_paper(self, user: User, paper_id: uuid.UUID) -> ModelPaperResponse:
        item = self.repo.get_model_paper(paper_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Model paper not found.")
        self._assert_resource_accessible(user, item.status)
        bmap = self._bookmark_map_for_user(user, ResourceType.MODEL_PAPER)
        return self._to_model_paper_response(item, bmap)

    async def create_model_paper(
        self,
        admin: User,
        *,
        title: str,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
        academic_session_id: uuid.UUID | None,
        paper_type: PaperType,
        language: ContentLanguage,
        total_marks: int | None,
        duration_minutes: int | None,
        source_name: str | None,
        source_url: str | None,
        copyright_status: CopyrightStatus,
        attribution: str | None,
        download_allowed: bool,
        initial_status: ContentStatus,
        pdf_file: UploadFile,
    ) -> ModelPaperResponse:
        if initial_status not in {ContentStatus.DRAFT, ContentStatus.PENDING_REVIEW}:
            initial_status = ContentStatus.DRAFT

        self._validate_academic_refs(
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            academic_session_id=academic_session_id,
        )
        validated_pdf = await validate_pdf_upload(pdf_file, folder="model-papers")
        stored_keys = self._store_files_safely([validated_pdf])

        try:
            item = ModelPaper(
                title=" ".join(title.strip().split()),
                board_id=board_id,
                class_id=class_id,
                subject_id=subject_id,
                academic_session_id=academic_session_id,
                paper_type=paper_type,
                language=language,
                total_marks=total_marks,
                duration_minutes=duration_minutes,
                file_key=validated_pdf.storage_key,
                original_filename=validated_pdf.safe_original_filename,
                file_size=validated_pdf.file_size,
                mime_type=validated_pdf.mime_type,
                source_name=source_name.strip() if source_name else None,
                source_url=source_url.strip() if source_url else None,
                copyright_status=copyright_status,
                attribution=attribution.strip() if attribution else None,
                download_allowed=download_allowed,
                status=initial_status,
                uploaded_by=admin.id,
            )
            self.repo.save_model_paper(item)
            self.repo.add_audit_log(
                resource_type=ResourceType.MODEL_PAPER.value,
                resource_id=item.id,
                action="uploaded",
                actor_id=admin.id,
                details=f"Uploaded model paper '{item.title}'",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self._cleanup_keys(stored_keys)
            raise

        refreshed = self.repo.get_model_paper(item.id)
        assert refreshed is not None
        return self._to_model_paper_response(refreshed)

    async def update_model_paper(
        self,
        admin: User,
        paper_id: uuid.UUID,
        *,
        title: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        clear_session: bool = False,
        paper_type: PaperType | None = None,
        language: ContentLanguage | None = None,
        total_marks: int | None = None,
        duration_minutes: int | None = None,
        source_name: str | None = None,
        source_url: str | None = None,
        copyright_status: CopyrightStatus | None = None,
        attribution: str | None = None,
        download_allowed: bool | None = None,
        pdf_file: UploadFile | None = None,
    ) -> ModelPaperResponse:
        item = self.repo.get_model_paper(paper_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Model paper not found.")

        new_board = board_id or item.board_id
        new_class = class_id or item.class_id
        new_subject = subject_id or item.subject_id
        new_session = None if clear_session else (academic_session_id or item.academic_session_id)
        self._validate_academic_refs(
            board_id=new_board,
            class_id=new_class,
            subject_id=new_subject,
            academic_session_id=new_session,
        )

        validated_pdf: ValidatedUpload | None = None
        stored_new_keys: list[str] = []
        old_keys: list[str | None] = []
        if pdf_file is not None and pdf_file.filename:
            validated_pdf = await validate_pdf_upload(pdf_file, folder="model-papers")
            stored_new_keys = self._store_files_safely([validated_pdf])

        try:
            if title is not None:
                item.title = " ".join(title.strip().split())
            item.board_id = new_board
            item.class_id = new_class
            item.subject_id = new_subject
            item.academic_session_id = new_session
            if paper_type is not None:
                item.paper_type = paper_type
            if language is not None:
                item.language = language
            if total_marks is not None:
                item.total_marks = total_marks
            if duration_minutes is not None:
                item.duration_minutes = duration_minutes
            if source_name is not None:
                item.source_name = source_name.strip() or None
            if source_url is not None:
                item.source_url = source_url.strip() or None
            if copyright_status is not None:
                item.copyright_status = copyright_status
            if attribution is not None:
                item.attribution = attribution.strip() or None
            if download_allowed is not None:
                item.download_allowed = download_allowed
            if validated_pdf is not None:
                old_keys.append(item.file_key)
                item.file_key = validated_pdf.storage_key
                item.original_filename = validated_pdf.safe_original_filename
                item.file_size = validated_pdf.file_size
                item.mime_type = validated_pdf.mime_type

            self.repo.save_model_paper(item)
            self.repo.add_audit_log(
                resource_type=ResourceType.MODEL_PAPER.value,
                resource_id=item.id,
                action="updated",
                actor_id=admin.id,
                details=f"Updated model paper '{item.title}'",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self._cleanup_keys(stored_new_keys)
            raise

        self._cleanup_keys(old_keys)
        self.db.expire_all()
        refreshed = self.repo.get_model_paper(item.id)
        assert refreshed is not None
        return self._to_model_paper_response(refreshed)

    def transition_model_paper_status(
        self, admin: User, paper_id: uuid.UUID, target_status: ContentStatus
    ) -> ModelPaperResponse:
        item = self.repo.get_model_paper(paper_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Model paper not found.")
        item.status = target_status
        if target_status == ContentStatus.PUBLISHED:
            item.published_by = admin.id
            item.published_at = utc_now()
        self.repo.save_model_paper(item)
        self.repo.add_audit_log(
            resource_type=ResourceType.MODEL_PAPER.value,
            resource_id=item.id,
            action=target_status.value,
            actor_id=admin.id,
            details=f"Changed model paper '{item.title}' status to {target_status.value}",
        )
        self.db.commit()
        refreshed = self.repo.get_model_paper(item.id)
        assert refreshed is not None
        return self._to_model_paper_response(refreshed)

    def delete_model_paper(self, admin: User, paper_id: uuid.UUID) -> None:
        item = self.repo.get_model_paper(paper_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Model paper not found.")
        if item.status == ContentStatus.PUBLISHED:
            raise HTTPException(status_code=409, detail="Archive a published model paper before deleting it.")
        file_key = item.file_key
        title = item.title
        self.repo.delete_model_paper(item)
        self.repo.add_audit_log(
            resource_type=ResourceType.MODEL_PAPER.value,
            resource_id=paper_id,
            action="deleted",
            actor_id=admin.id,
            details=f"Deleted model paper '{title}'",
        )
        self.db.commit()
        self._cleanup_keys([file_key])

    # -------------------------------------------------------------------------
    # Pairing Schemes
    # -------------------------------------------------------------------------
    def list_pairing_schemes(
        self,
        user: User,
        *,
        search: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        scheme_year: int | None = None,
        language: ContentLanguage | None = None,
        status_filter: ContentStatus | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[PairingSchemeResponse]:
        eff_status = self._effective_status_filter(user, status_filter)
        items, total = self.repo.list_pairing_schemes(
            search=search,
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            academic_session_id=academic_session_id,
            scheme_year=scheme_year,
            language=language,
            status=eff_status,
            page=page,
            page_size=page_size,
        )
        bmap = self._bookmark_map_for_user(user, ResourceType.PAIRING_SCHEME)
        return PaginatedResponse(
            items=[self._to_pairing_scheme_response(i, bmap) for i in items],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_paginate_meta(total, page, page_size),
        )

    def get_pairing_scheme(self, user: User, scheme_id: uuid.UUID) -> PairingSchemeResponse:
        item = self.repo.get_pairing_scheme(scheme_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Pairing scheme not found.")
        self._assert_resource_accessible(user, item.status)
        bmap = self._bookmark_map_for_user(user, ResourceType.PAIRING_SCHEME)
        return self._to_pairing_scheme_response(item, bmap)

    async def create_pairing_scheme(
        self,
        admin: User,
        *,
        title: str,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
        academic_session_id: uuid.UUID | None,
        scheme_year: int,
        language: ContentLanguage,
        description: str | None,
        is_verified: bool,
        source_name: str | None,
        source_url: str | None,
        copyright_status: CopyrightStatus,
        attribution: str | None,
        download_allowed: bool,
        initial_status: ContentStatus,
        pdf_file: UploadFile,
    ) -> PairingSchemeResponse:
        if scheme_year < 2000 or scheme_year > 2100:
            raise HTTPException(status_code=422, detail="Scheme year must be between 2000 and 2100.")
        if initial_status not in {ContentStatus.DRAFT, ContentStatus.PENDING_REVIEW}:
            initial_status = ContentStatus.DRAFT

        self._validate_academic_refs(
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            academic_session_id=academic_session_id,
        )
        validated_pdf = await validate_pdf_upload(pdf_file, folder="pairing-schemes")
        stored_keys = self._store_files_safely([validated_pdf])

        try:
            item = PairingScheme(
                title=" ".join(title.strip().split()),
                board_id=board_id,
                class_id=class_id,
                subject_id=subject_id,
                academic_session_id=academic_session_id,
                scheme_year=scheme_year,
                language=language,
                description=description.strip() if description else None,
                is_verified=is_verified,
                file_key=validated_pdf.storage_key,
                original_filename=validated_pdf.safe_original_filename,
                file_size=validated_pdf.file_size,
                mime_type=validated_pdf.mime_type,
                source_name=source_name.strip() if source_name else None,
                source_url=source_url.strip() if source_url else None,
                copyright_status=copyright_status,
                attribution=attribution.strip() if attribution else None,
                download_allowed=download_allowed,
                status=initial_status,
                uploaded_by=admin.id,
            )
            self.repo.save_pairing_scheme(item)
            self.repo.add_audit_log(
                resource_type=ResourceType.PAIRING_SCHEME.value,
                resource_id=item.id,
                action="uploaded",
                actor_id=admin.id,
                details=f"Uploaded pairing scheme '{item.title}' ({item.scheme_year})",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self._cleanup_keys(stored_keys)
            raise

        refreshed = self.repo.get_pairing_scheme(item.id)
        assert refreshed is not None
        return self._to_pairing_scheme_response(refreshed)

    async def update_pairing_scheme(
        self,
        admin: User,
        scheme_id: uuid.UUID,
        *,
        title: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        clear_session: bool = False,
        scheme_year: int | None = None,
        language: ContentLanguage | None = None,
        description: str | None = None,
        is_verified: bool | None = None,
        source_name: str | None = None,
        source_url: str | None = None,
        copyright_status: CopyrightStatus | None = None,
        attribution: str | None = None,
        download_allowed: bool | None = None,
        pdf_file: UploadFile | None = None,
    ) -> PairingSchemeResponse:
        item = self.repo.get_pairing_scheme(scheme_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Pairing scheme not found.")

        new_board = board_id or item.board_id
        new_class = class_id or item.class_id
        new_subject = subject_id or item.subject_id
        new_session = None if clear_session else (academic_session_id or item.academic_session_id)
        self._validate_academic_refs(
            board_id=new_board,
            class_id=new_class,
            subject_id=new_subject,
            academic_session_id=new_session,
        )

        validated_pdf: ValidatedUpload | None = None
        stored_new_keys: list[str] = []
        old_keys: list[str | None] = []
        if pdf_file is not None and pdf_file.filename:
            validated_pdf = await validate_pdf_upload(pdf_file, folder="pairing-schemes")
            stored_new_keys = self._store_files_safely([validated_pdf])

        try:
            if title is not None:
                item.title = " ".join(title.strip().split())
            item.board_id = new_board
            item.class_id = new_class
            item.subject_id = new_subject
            item.academic_session_id = new_session
            if scheme_year is not None:
                item.scheme_year = scheme_year
            if language is not None:
                item.language = language
            if description is not None:
                item.description = description.strip() or None
            if is_verified is not None:
                item.is_verified = is_verified
            if source_name is not None:
                item.source_name = source_name.strip() or None
            if source_url is not None:
                item.source_url = source_url.strip() or None
            if copyright_status is not None:
                item.copyright_status = copyright_status
            if attribution is not None:
                item.attribution = attribution.strip() or None
            if download_allowed is not None:
                item.download_allowed = download_allowed
            if validated_pdf is not None:
                old_keys.append(item.file_key)
                item.file_key = validated_pdf.storage_key
                item.original_filename = validated_pdf.safe_original_filename
                item.file_size = validated_pdf.file_size
                item.mime_type = validated_pdf.mime_type

            self.repo.save_pairing_scheme(item)
            self.repo.add_audit_log(
                resource_type=ResourceType.PAIRING_SCHEME.value,
                resource_id=item.id,
                action="updated",
                actor_id=admin.id,
                details=f"Updated pairing scheme '{item.title}'",
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            self._cleanup_keys(stored_new_keys)
            raise

        self._cleanup_keys(old_keys)
        self.db.expire_all()
        refreshed = self.repo.get_pairing_scheme(item.id)
        assert refreshed is not None
        return self._to_pairing_scheme_response(refreshed)

    def transition_pairing_scheme_status(
        self, admin: User, scheme_id: uuid.UUID, target_status: ContentStatus
    ) -> PairingSchemeResponse:
        item = self.repo.get_pairing_scheme(scheme_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Pairing scheme not found.")
        item.status = target_status
        if target_status == ContentStatus.PUBLISHED:
            item.published_by = admin.id
            item.published_at = utc_now()
        self.repo.save_pairing_scheme(item)
        self.repo.add_audit_log(
            resource_type=ResourceType.PAIRING_SCHEME.value,
            resource_id=item.id,
            action=target_status.value,
            actor_id=admin.id,
            details=f"Changed pairing scheme '{item.title}' status to {target_status.value}",
        )
        self.db.commit()
        refreshed = self.repo.get_pairing_scheme(item.id)
        assert refreshed is not None
        return self._to_pairing_scheme_response(refreshed)

    def delete_pairing_scheme(self, admin: User, scheme_id: uuid.UUID) -> None:
        item = self.repo.get_pairing_scheme(scheme_id)
        if item is None:
            raise HTTPException(status_code=404, detail="Pairing scheme not found.")
        if item.status == ContentStatus.PUBLISHED:
            raise HTTPException(
                status_code=409,
                detail="Archive a published pairing scheme before deleting it.",
            )
        file_key = item.file_key
        title = item.title
        self.repo.delete_pairing_scheme(item)
        self.repo.add_audit_log(
            resource_type=ResourceType.PAIRING_SCHEME.value,
            resource_id=scheme_id,
            action="deleted",
            actor_id=admin.id,
            details=f"Deleted pairing scheme '{title}'",
        )
        self.db.commit()
        self._cleanup_keys([file_key])

    # -------------------------------------------------------------------------
    # Secure File Delivery (Authenticated Streaming / Signed URL)
    # -------------------------------------------------------------------------
    def open_resource_file(
        self,
        user: User,
        resource_type: ResourceType,
        resource_id: uuid.UUID,
        *,
        download: bool = False,
    ) -> tuple[Iterator[bytes] | None, int, str, str, str | None]:
        """Returns (stream_or_none, size, mime_type, safe_filename, signed_redirect_url_or_none)."""
        record = self._fetch_resource_entity(resource_type, resource_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Document not found.")

        self._assert_resource_accessible(user, record.status)
        if download and not self._is_admin(user) and not record.download_allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Downloading is disabled for this resource; you may read it online.",
            )

        signed_url = self.storage.generate_signed_url(
            record.file_key,
            expires_in=self.settings.SIGNED_URL_EXPIRE_SECONDS,
            download_filename=record.original_filename,
            inline=not download,
        )
        if signed_url:
            return None, record.file_size, record.mime_type, record.original_filename, signed_url

        try:
            stream, size = self.storage.open_stream(record.file_key)
        except StorageObjectNotFoundError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="The document file is currently unavailable in storage.",
            ) from exc

        return stream, size, record.mime_type, record.original_filename, None

    def open_book_cover(
        self, user: User | None, book_id: uuid.UUID
    ) -> tuple[Iterator[bytes] | None, int, str, str | None]:
        book = self.repo.get_book(book_id)
        if book is None or not book.cover_image_key:
            raise HTTPException(status_code=404, detail="Book cover not found.")
        if book.status != ContentStatus.PUBLISHED:
            if user is None:
                raise HTTPException(status_code=401, detail="Authentication required.")
            self._assert_resource_accessible(user, book.status)

        key = book.cover_image_key
        mime = "image/png" if key.endswith(".png") else "image/webp" if key.endswith(".webp") else "image/jpeg"
        signed_url = self.storage.generate_signed_url(
            key, expires_in=self.settings.SIGNED_URL_EXPIRE_SECONDS, inline=True
        )
        if signed_url:
            return None, 0, mime, signed_url

        try:
            stream, size = self.storage.open_stream(key)
        except StorageObjectNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Book cover image is unavailable.") from exc
        return stream, size, mime, None

    def open_pairing_scheme_cover(
        self, user: User | None, scheme_id: uuid.UUID
    ) -> tuple[Iterator[bytes] | None, int, str, str | None]:
        scheme = self.repo.get_pairing_scheme(scheme_id)
        if scheme is None:
            raise HTTPException(status_code=404, detail="Pairing scheme not found.")
        if scheme.status != ContentStatus.PUBLISHED:
            if user is None:
                raise HTTPException(status_code=401, detail="Authentication required.")
            self._assert_resource_accessible(user, scheme.status)

        key = f"covers/scheme_{scheme.id}.jpg"
        mime = "image/jpeg"
        signed_url = self.storage.generate_signed_url(
            key, expires_in=self.settings.SIGNED_URL_EXPIRE_SECONDS, inline=True
        )
        if signed_url:
            return None, 0, mime, signed_url
        try:
            stream, size = self.storage.open_stream(key)
        except StorageObjectNotFoundError as exc:
            raise HTTPException(status_code=404, detail="Pairing scheme cover is unavailable.") from exc
        return stream, size, mime, None

    def _resource_cover_url(self, resource_type: ResourceType, entity) -> str | None:
        prefix = self._prefix()
        if resource_type == ResourceType.BOOK and getattr(entity, "cover_image_key", None):
            return f"{prefix}/books/{entity.id}/cover"
        if resource_type == ResourceType.PAIRING_SCHEME:
            return f"{prefix}/pairing-schemes/{entity.id}/cover"
        return None

    def _fetch_resource_entity(self, resource_type: ResourceType, resource_id: uuid.UUID):
        if resource_type == ResourceType.BOOK:
            return self.repo.get_book(resource_id)
        if resource_type == ResourceType.LEARNING_MATERIAL:
            return self.repo.get_learning_material(resource_id)
        if resource_type == ResourceType.PAST_PAPER:
            return self.repo.get_past_paper(resource_id)
        if resource_type == ResourceType.MODEL_PAPER:
            return self.repo.get_model_paper(resource_id)
        if resource_type == ResourceType.PAIRING_SCHEME:
            return self.repo.get_pairing_scheme(resource_id)
        return None

    def _resource_file_url(self, resource_type: ResourceType, resource_id: uuid.UUID) -> str:
        prefix = self._prefix()
        mapping = {
            ResourceType.BOOK: f"{prefix}/books/{resource_id}/file",
            ResourceType.LEARNING_MATERIAL: f"{prefix}/learning-materials/{resource_id}/file",
            ResourceType.PAST_PAPER: f"{prefix}/past-papers/{resource_id}/file",
            ResourceType.MODEL_PAPER: f"{prefix}/model-papers/{resource_id}/file",
            ResourceType.PAIRING_SCHEME: f"{prefix}/pairing-schemes/{resource_id}/file",
        }
        return mapping[resource_type]

    def _resource_subtitle(self, resource_type: ResourceType, entity) -> str:
        if resource_type == ResourceType.BOOK:
            parts = [p for p in [entity.edition, entity.publisher] if p]
            return " • ".join(parts) if parts else "Digital Textbook"
        if resource_type == ResourceType.LEARNING_MATERIAL:
            label = entity.material_type.value.replace("_", " ").title()
            if entity.chapter:
                return f"{label} • Ch. {entity.chapter.chapter_number}"
            return label
        if resource_type == ResourceType.PAST_PAPER:
            return f"{entity.exam_year} • {entity.exam_type.value.title()} • {entity.paper_type.value.title()}"
        if resource_type == ResourceType.MODEL_PAPER:
            sess = entity.academic_session.name if entity.academic_session else "Model Paper"
            return f"Model Paper • {sess} • {entity.paper_type.value.title()}"
        if resource_type == ResourceType.PAIRING_SCHEME:
            sess = entity.academic_session.name if entity.academic_session else str(entity.scheme_year)
            ver = "Verified" if entity.is_verified else "Published"
            return f"Pairing Scheme • {sess} • {ver}"
        return ""

    # -------------------------------------------------------------------------
    # Bookmarks (Strict student ownership & published-only integrity)
    # -------------------------------------------------------------------------
    def list_bookmarks(self, user: User) -> list[BookmarkResponse]:
        profile = self._require_student_profile(user)
        bookmarks = self.repo.list_student_bookmarks(profile.id)
        results: list[BookmarkResponse] = []
        for bm in bookmarks:
            entity = self._fetch_resource_entity(bm.resource_type, bm.resource_id)
            if entity is None or entity.status != ContentStatus.PUBLISHED:
                continue
            results.append(
                BookmarkResponse(
                    id=bm.id,
                    resource_type=bm.resource_type,
                    resource_id=bm.resource_id,
                    title=entity.title,
                    subtitle=self._resource_subtitle(bm.resource_type, entity),
                    subject_name=entity.subject.name,
                    board_name=entity.board.name,
                    class_name=entity.academic_class.name,
                    language=entity.language,
                    file_url=self._resource_file_url(bm.resource_type, bm.resource_id),
                    download_allowed=entity.download_allowed,
                    created_at=ensure_utc(bm.created_at),
                )
            )
        return results

    def create_bookmark(self, user: User, payload: BookmarkCreateRequest) -> BookmarkResponse:
        profile = self._require_student_profile(user)
        entity = self._fetch_resource_entity(payload.resource_type, payload.resource_id)
        if entity is None or entity.status != ContentStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Published resource not found.",
            )

        existing = self.repo.get_bookmark(
            student_profile_id=profile.id,
            resource_type=payload.resource_type,
            resource_id=payload.resource_id,
        )
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already bookmarked this resource.",
            )

        bm = self.repo.create_bookmark(
            student_profile_id=profile.id,
            resource_type=payload.resource_type,
            resource_id=payload.resource_id,
        )
        self.db.commit()
        return BookmarkResponse(
            id=bm.id,
            resource_type=bm.resource_type,
            resource_id=bm.resource_id,
            title=entity.title,
            subtitle=self._resource_subtitle(bm.resource_type, entity),
            subject_name=entity.subject.name,
            board_name=entity.board.name,
            class_name=entity.academic_class.name,
            language=entity.language,
            file_url=self._resource_file_url(bm.resource_type, bm.resource_id),
            download_allowed=entity.download_allowed,
            created_at=ensure_utc(bm.created_at),
        )

    def delete_bookmark(self, user: User, bookmark_id: uuid.UUID) -> None:
        profile = self._require_student_profile(user)
        bm = self.repo.get_bookmark_by_id(bookmark_id)
        if bm is None or bm.student_id != profile.id:
            raise HTTPException(status_code=404, detail="Bookmark not found.")
        self.repo.delete_bookmark(bm)
        self.db.commit()

    # -------------------------------------------------------------------------
    # Student Library Overview & Unified Search
    # -------------------------------------------------------------------------
    def get_student_library_overview(self, user: User) -> StudentLibraryOverviewResponse:
        profile = self._require_student_profile(user)
        first_name = user.full_name.strip().split()[0] if user.full_name.strip() else "Student"
        subjects = sorted(
            [link.subject for link in profile.student_subjects if link.subject is not None],
            key=lambda s: s.name,
        )
        subject_ids = [s.id for s in subjects]

        book_counts = self.repo.count_published_for_subject(
            Book, board_id=profile.board_id, class_id=profile.class_id, subject_ids=subject_ids
        )
        mat_counts = self.repo.count_published_for_subject(
            LearningMaterial,
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_ids=subject_ids,
        )
        pp_counts = self.repo.count_published_for_subject(
            PastPaper, board_id=profile.board_id, class_id=profile.class_id, subject_ids=subject_ids
        )
        mp_counts = self.repo.count_published_for_subject(
            ModelPaper,
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_ids=subject_ids,
        )
        ps_counts = self.repo.count_published_for_subject(
            PairingScheme,
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_ids=subject_ids,
        )

        subject_cards = [
            LibrarySubjectCardResponse(
                subject_id=s.id,
                subject_name=s.name,
                subject_code=s.code,
                books_count=book_counts.get(s.id, 0),
                materials_count=mat_counts.get(s.id, 0),
                past_papers_count=pp_counts.get(s.id, 0),
                model_papers_count=mp_counts.get(s.id, 0),
                pairing_schemes_count=ps_counts.get(s.id, 0),
            )
            for s in subjects
        ]

        bmap = self.repo.get_bookmark_map(profile.id)

        featured_books_rows, _ = self.repo.list_books(
            board_id=profile.board_id,
            class_id=profile.class_id,
            status=ContentStatus.PUBLISHED,
            page=1,
            page_size=6,
        )
        featured_books = [self._to_book_response(b, bmap) for b in featured_books_rows]

        # Aggregate recent published resources for this student's board + class
        recent_items: list[tuple[float, LibraryResourceSummaryResponse]] = []
        for rtype, rows in (
            (ResourceType.BOOK, featured_books_rows),
            (
                ResourceType.LEARNING_MATERIAL,
                self.repo.list_learning_materials(
                    board_id=profile.board_id,
                    class_id=profile.class_id,
                    status=ContentStatus.PUBLISHED,
                    page=1,
                    page_size=6,
                )[0],
            ),
            (
                ResourceType.PAST_PAPER,
                self.repo.list_past_papers(
                    board_id=profile.board_id,
                    class_id=profile.class_id,
                    status=ContentStatus.PUBLISHED,
                    page=1,
                    page_size=6,
                )[0],
            ),
            (
                ResourceType.MODEL_PAPER,
                self.repo.list_model_papers(
                    board_id=profile.board_id,
                    class_id=profile.class_id,
                    status=ContentStatus.PUBLISHED,
                    page=1,
                    page_size=6,
                )[0],
            ),
            (
                ResourceType.PAIRING_SCHEME,
                self.repo.list_pairing_schemes(
                    board_id=profile.board_id,
                    class_id=profile.class_id,
                    status=ContentStatus.PUBLISHED,
                    page=1,
                    page_size=6,
                )[0],
            ),
        ):
            for entity in rows:
                pub_dt = ensure_utc(entity.published_at or entity.created_at)
                bm_id = bmap.get((rtype, entity.id))
                recent_items.append(
                    (
                        pub_dt.timestamp(),
                        LibraryResourceSummaryResponse(
                            resource_type=rtype,
                            id=entity.id,
                            title=entity.title,
                            subtitle=self._resource_subtitle(rtype, entity),
                            board_id=entity.board_id,
                            board_name=entity.board.name,
                            class_id=entity.class_id,
                            class_name=entity.academic_class.name,
                            subject_id=entity.subject_id,
                            subject_name=entity.subject.name,
                            language=entity.language,
                            file_url=self._resource_file_url(rtype, entity.id),
                            cover_url=self._resource_cover_url(rtype, entity),
                            download_allowed=entity.download_allowed,
                            published_at=pub_dt,
                            is_bookmarked=bm_id is not None,
                            bookmark_id=bm_id,
                        ),
                    )
                )

        recent_items.sort(key=lambda pair: pair[0], reverse=True)
        bookmarks_list = self.list_bookmarks(user)

        return StudentLibraryOverviewResponse(
            student_first_name=first_name,
            board=EducationBoardResponse.model_validate(profile.board),
            academic_class=AcademicClassResponse.model_validate(profile.academic_class),
            academic_session=(
                AcademicSessionResponse.model_validate(profile.academic_session)
                if profile.academic_session
                else None
            ),
            subject_cards=subject_cards,
            featured_books=featured_books,
            recent_resources=[item for _, item in recent_items[:12]],
            bookmarks_count=len(bookmarks_list),
        )

    def search_library(
        self,
        user: User,
        *,
        search: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        language: ContentLanguage | None = None,
        resource_type: ResourceType | None = None,
        exam_year: int | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedResponse[LibraryResourceSummaryResponse]:
        bmap = self._bookmark_map_for_user(user)
        collected: list[tuple[float, LibraryResourceSummaryResponse]] = []

        types_to_query = [resource_type] if resource_type else list(ResourceType)
        for rtype in types_to_query:
            if rtype == ResourceType.BOOK and exam_year is None:
                rows, _ = self.repo.list_books(
                    search=search,
                    board_id=board_id,
                    class_id=class_id,
                    subject_id=subject_id,
                    academic_session_id=academic_session_id,
                    language=language,
                    status=ContentStatus.PUBLISHED,
                    page=1,
                    page_size=200,
                )
            elif rtype == ResourceType.LEARNING_MATERIAL and exam_year is None:
                rows, _ = self.repo.list_learning_materials(
                    search=search,
                    board_id=board_id,
                    class_id=class_id,
                    subject_id=subject_id,
                    academic_session_id=academic_session_id,
                    language=language,
                    status=ContentStatus.PUBLISHED,
                    page=1,
                    page_size=200,
                )
            elif rtype == ResourceType.PAST_PAPER:
                rows, _ = self.repo.list_past_papers(
                    search=search,
                    board_id=board_id,
                    class_id=class_id,
                    subject_id=subject_id,
                    exam_year=exam_year,
                    language=language,
                    status=ContentStatus.PUBLISHED,
                    page=1,
                    page_size=200,
                )
            elif rtype == ResourceType.MODEL_PAPER and exam_year is None:
                rows, _ = self.repo.list_model_papers(
                    search=search,
                    board_id=board_id,
                    class_id=class_id,
                    subject_id=subject_id,
                    academic_session_id=academic_session_id,
                    language=language,
                    status=ContentStatus.PUBLISHED,
                    page=1,
                    page_size=200,
                )
            elif rtype == ResourceType.PAIRING_SCHEME:
                rows, _ = self.repo.list_pairing_schemes(
                    search=search,
                    board_id=board_id,
                    class_id=class_id,
                    subject_id=subject_id,
                    academic_session_id=academic_session_id,
                    scheme_year=exam_year,
                    language=language,
                    status=ContentStatus.PUBLISHED,
                    page=1,
                    page_size=200,
                )
            else:
                rows = []

            for entity in rows:
                pub_dt = ensure_utc(entity.published_at or entity.created_at)
                bm_id = bmap.get((rtype, entity.id))
                collected.append(
                    (
                        pub_dt.timestamp(),
                        LibraryResourceSummaryResponse(
                            resource_type=rtype,
                            id=entity.id,
                            title=entity.title,
                            subtitle=self._resource_subtitle(rtype, entity),
                            board_id=entity.board_id,
                            board_name=entity.board.name,
                            class_id=entity.class_id,
                            class_name=entity.academic_class.name,
                            subject_id=entity.subject_id,
                            subject_name=entity.subject.name,
                            language=entity.language,
                            file_url=self._resource_file_url(rtype, entity.id),
                            cover_url=self._resource_cover_url(rtype, entity),
                            download_allowed=entity.download_allowed,
                            published_at=pub_dt,
                            is_bookmarked=bm_id is not None,
                            bookmark_id=bm_id,
                        ),
                    )
                )

        collected.sort(key=lambda pair: pair[0], reverse=True)
        total = len(collected)
        start = (page - 1) * page_size
        sliced = [item for _, item in collected[start : start + page_size]]
        return PaginatedResponse(
            items=sliced,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=_paginate_meta(total, page, page_size),
        )

    # -------------------------------------------------------------------------
    # Admin Content Statistics, Recent Activity & Pending Review
    # -------------------------------------------------------------------------
    def _to_admin_summary(self, rtype: ResourceType, entity) -> AdminContentSummaryItemResponse:
        session_name = None
        if hasattr(entity, "academic_session") and entity.academic_session is not None:
            session_name = entity.academic_session.name
        elif hasattr(entity, "exam_year"):
            session_name = str(entity.exam_year)
        return AdminContentSummaryItemResponse(
            resource_type=rtype,
            id=entity.id,
            title=entity.title,
            board_name=entity.board.name,
            class_name=entity.academic_class.name,
            subject_name=entity.subject.name,
            session_name=session_name,
            language=entity.language,
            status=entity.status,
            source_name=entity.source_name,
            copyright_status=entity.copyright_status,
            attribution=entity.attribution,
            file_url=self._resource_file_url(rtype, entity.id),
            uploaded_by_name=entity.uploader.full_name if entity.uploader else None,
            created_at=ensure_utc(entity.created_at),
            updated_at=ensure_utc(entity.updated_at),
            published_at=ensure_utc(entity.published_at) if entity.published_at else None,
        )

    def get_admin_content_statistics(self) -> AdminContentStatisticsResponse:
        books_s = self.repo.count_by_status(Book)
        mats_s = self.repo.count_by_status(LearningMaterial)
        pp_s = self.repo.count_by_status(PastPaper)
        mp_s = self.repo.count_by_status(ModelPaper)
        ps_s = self.repo.count_by_status(PairingScheme)
        all_maps = (books_s, mats_s, pp_s, mp_s, ps_s)

        def _sum_status(st: ContentStatus) -> int:
            return sum(m.get(st, 0) for m in all_maps)

        by_class = [
            ContentDistributionResponse(
                id=cls.id, name=cls.name, total_count=tot, published_count=pub
            )
            for cls, tot, pub in self.repo.distribution_by_class()
        ]
        by_subject = [
            ContentDistributionResponse(
                id=subj.id, name=subj.name, total_count=tot, published_count=pub
            )
            for subj, tot, pub in self.repo.distribution_by_subject()
        ]

        return AdminContentStatisticsResponse(
            total_books=sum(books_s.values()),
            total_chapters=self.repo.count_chapters_total(),
            total_learning_materials=sum(mats_s.values()),
            total_past_papers=sum(pp_s.values()),
            total_model_papers=sum(mp_s.values()),
            total_pairing_schemes=sum(ps_s.values()),
            published_count=_sum_status(ContentStatus.PUBLISHED),
            draft_count=_sum_status(ContentStatus.DRAFT),
            pending_review_count=_sum_status(ContentStatus.PENDING_REVIEW),
            archived_count=_sum_status(ContentStatus.ARCHIVED),
            storage_provider=self.storage.provider_name,
            max_upload_size_mb=self.settings.MAX_UPLOAD_SIZE_MB,
            distribution_by_class=by_class,
            distribution_by_subject=by_subject,
        )

    def _collect_admin_items(
        self, *, statuses: list[ContentStatus] | None = None, limit_per_type: int = 15
    ) -> list[AdminContentSummaryItemResponse]:
        items: list[AdminContentSummaryItemResponse] = []
        for rtype, rows in (
            (
                ResourceType.BOOK,
                self.repo.list_books(statuses=statuses, page=1, page_size=limit_per_type)[0],
            ),
            (
                ResourceType.LEARNING_MATERIAL,
                self.repo.list_learning_materials(
                    statuses=statuses, page=1, page_size=limit_per_type
                )[0],
            ),
            (
                ResourceType.PAST_PAPER,
                self.repo.list_past_papers(statuses=statuses, page=1, page_size=limit_per_type)[0],
            ),
            (
                ResourceType.MODEL_PAPER,
                self.repo.list_model_papers(statuses=statuses, page=1, page_size=limit_per_type)[0],
            ),
            (
                ResourceType.PAIRING_SCHEME,
                self.repo.list_pairing_schemes(
                    statuses=statuses, page=1, page_size=limit_per_type
                )[0],
            ),
        ):
            for entity in rows:
                items.append(self._to_admin_summary(rtype, entity))
        return items

    def get_admin_recent_content(self) -> AdminRecentContentResponse:
        all_items = self._collect_admin_items(limit_per_type=10)
        recently_uploaded = sorted(all_items, key=lambda x: x.created_at, reverse=True)[:10]
        recently_updated = sorted(all_items, key=lambda x: x.updated_at, reverse=True)[:10]
        audit_logs = [
            ContentAuditLogResponse(
                id=log.id,
                resource_type=log.resource_type,
                resource_id=log.resource_id,
                action=log.action,
                actor_name=log.actor.full_name if log.actor else None,
                details=log.details,
                created_at=ensure_utc(log.created_at),
            )
            for log in self.repo.list_recent_audit_logs(limit=20)
        ]
        return AdminRecentContentResponse(
            recently_uploaded=recently_uploaded,
            recently_updated=recently_updated,
            recent_audit_logs=audit_logs,
        )

    def get_admin_pending_review(
        self, *, include_drafts: bool = True
    ) -> list[AdminContentSummaryItemResponse]:
        statuses = (
            [ContentStatus.PENDING_REVIEW, ContentStatus.DRAFT]
            if include_drafts
            else [ContentStatus.PENDING_REVIEW]
        )
        items = self._collect_admin_items(statuses=statuses, limit_per_type=50)
        items.sort(
            key=lambda x: (0 if x.status == ContentStatus.PENDING_REVIEW else 1, -x.updated_at.timestamp())
        )
        return items
