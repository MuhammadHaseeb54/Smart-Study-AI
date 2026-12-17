from __future__ import annotations

from dataclasses import dataclass
import hashlib
import logging
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, sessionmaker

from app.ai.chunking import ChapterSpan, chunk_extracted_pages
from app.ai.embeddings import EmbeddingProvider, get_embedding_provider
from app.ai.extraction import OcrBackend, PdfDocumentExtractor, PdfExtractionError
from app.core.config import get_settings
from app.core.security import utc_now
from app.models.ai_tutor import (
    AiIndexedResource,
    DocumentChunk,
    DocumentProcessingJob,
    DocumentProcessingStatus,
)
from app.models.content import Book, ContentStatus, LearningMaterial
from app.models.user import User
from app.repositories.ai_repository import AiRepository
from app.schemas.ai_tutor import (
    AdminKbChapterMappingResponse,
    AdminKbJobResponse,
    AdminKbResourceDetailResponse,
    AdminKbResourceItemResponse,
    AdminKbStatisticsResponse,
    AdminKbTriggerResponse,
)
from app.storage.factory import get_storage_provider

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ResolvedSourceResource:
    resource_type: str  # "book" | "learning_material"
    resource_id: uuid.UUID
    title: str
    file_key: str
    content_status: ContentStatus
    board_id: uuid.UUID
    board_name: str
    class_id: uuid.UUID
    class_name: str
    subject_id: uuid.UUID
    subject_name: str
    academic_session_id: uuid.UUID | None
    session_name: str | None
    book_id: uuid.UUID | None
    chapters: list[ChapterSpan]
    default_chapter: ChapterSpan | None


class DocumentIngestionService:
    """Handles background-safe PDF extraction, OCR, chunking, embedding, versioning & KB administration."""

    def __init__(
        self,
        db: Session,
        *,
        embedding_provider: EmbeddingProvider | None = None,
        ocr_backend: OcrBackend | None = None,
    ) -> None:
        self.db = db
        self.repo = AiRepository(db)
        self.embedding_provider = embedding_provider
        self.ocr_backend = ocr_backend

    def _resolve_resource(
        self, resource_id: uuid.UUID, resource_type: str | None = None
    ) -> ResolvedSourceResource:
        if resource_type in (None, "book"):
            book = self.repo.get_book_with_chapters(resource_id)
            if book is not None:
                spans = [
                    ChapterSpan(
                        chapter_id=ch.id,
                        chapter_number=ch.chapter_number,
                        title=ch.title,
                        start_page=ch.start_page,
                        end_page=ch.end_page,
                    )
                    for ch in book.chapters
                    if ch.is_active
                ]
                return ResolvedSourceResource(
                    resource_type="book",
                    resource_id=book.id,
                    title=book.title,
                    file_key=book.file_key,
                    content_status=book.status,
                    board_id=book.board_id,
                    board_name=book.board.name,
                    class_id=book.class_id,
                    class_name=book.academic_class.name,
                    subject_id=book.subject_id,
                    subject_name=book.subject.name,
                    academic_session_id=book.academic_session_id,
                    session_name=book.academic_session.name if book.academic_session else None,
                    book_id=book.id,
                    chapters=spans,
                    default_chapter=None,
                )

        if resource_type in (None, "learning_material"):
            mat = self.repo.get_material_with_relations(resource_id)
            if mat is not None:
                default_ch = (
                    ChapterSpan(
                        chapter_id=mat.chapter.id,
                        chapter_number=mat.chapter.chapter_number,
                        title=mat.chapter.title,
                        start_page=mat.chapter.start_page,
                        end_page=mat.chapter.end_page,
                    )
                    if mat.chapter
                    else None
                )
                return ResolvedSourceResource(
                    resource_type="learning_material",
                    resource_id=mat.id,
                    title=mat.title,
                    file_key=mat.file_key,
                    content_status=mat.status,
                    board_id=mat.board_id,
                    board_name=mat.board.name,
                    class_id=mat.class_id,
                    class_name=mat.academic_class.name,
                    subject_id=mat.subject_id,
                    subject_name=mat.subject.name,
                    academic_session_id=mat.academic_session_id,
                    session_name=mat.academic_session.name if mat.academic_session else None,
                    book_id=mat.chapter.book_id if mat.chapter else None,
                    chapters=[],
                    default_chapter=default_ch,
                )

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Educational PDF resource not found.",
        )

    def enqueue_indexing_job(
        self,
        *,
        resource_id: uuid.UUID,
        actor: User,
        resource_type: str | None = None,
        is_retry: bool = False,
        force_reprocess: bool = False,
    ) -> tuple[AdminKbTriggerResponse, uuid.UUID]:
        """Validate published status and create a queued DocumentProcessingJob (non-blocking)."""
        resolved = self._resolve_resource(resource_id, resource_type=resource_type)
        if resolved.content_status != ContentStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Only published educational resources can be indexed into the AI Knowledge Base "
                    f"(current status: '{resolved.content_status.value}')."
                ),
            )

        indexed = self.repo.get_indexed_resource(resolved.resource_type, resolved.resource_id)
        if indexed is None:
            indexed = AiIndexedResource(
                resource_type=resolved.resource_type,
                resource_id=resolved.resource_id,
                current_version=0,
                processing_status=DocumentProcessingStatus.PENDING,
                ai_enabled=True,
            )
            self.db.add(indexed)
            self.db.flush()
        else:
            if (
                indexed.processing_status == DocumentProcessingStatus.INDEXED
                and not force_reprocess
                and not is_retry
            ):
                # Allow re-triggering cleanly by bumping version
                pass

        prior_retries = indexed.jobs[0].retry_count if indexed.jobs else 0
        next_version = indexed.current_version + 1
        indexed.processing_status = DocumentProcessingStatus.PENDING
        indexed.last_error = None

        job = DocumentProcessingJob(
            indexed_resource_id=indexed.id,
            resource_type=resolved.resource_type,
            resource_id=resolved.resource_id,
            document_version=next_version,
            job_status=DocumentProcessingStatus.PENDING,
            retry_count=prior_retries + 1 if is_retry else 0,
            triggered_by=actor.id,
        )
        self.db.add(job)
        self.db.commit()

        action_label = "reprocessing" if force_reprocess else "retry" if is_retry else "indexing"
        response = AdminKbTriggerResponse(
            resource_id=resolved.resource_id,
            resource_type=resolved.resource_type,
            job_id=job.id,
            processing_status=DocumentProcessingStatus.PENDING,
            message=f"Queued {action_label} job for '{resolved.title}' (version {next_version}).",
        )
        return response, job.id

    def process_job(self, job_id: uuid.UUID) -> AiIndexedResource:
        """Execute full ingestion pipeline: storage read -> extract -> OCR -> chunk -> embed -> swap."""
        job = self.repo.get_job_by_id(job_id)
        if job is None:
            raise ValueError(f"Processing job {job_id} not found.")

        indexed = self.repo.get_indexed_resource(job.resource_type, job.resource_id)
        if indexed is None:
            raise ValueError("Parent AiIndexedResource record missing.")

        settings = get_settings()
        now = utc_now()
        job.started_at = now
        job.job_status = DocumentProcessingStatus.EXTRACTING
        indexed.processing_status = DocumentProcessingStatus.EXTRACTING
        indexed.last_error = None
        self.db.commit()

        try:
            resolved = self._resolve_resource(job.resource_id, resource_type=job.resource_type)
            if resolved.content_status != ContentStatus.PUBLISHED:
                raise PdfExtractionError(
                    "Resource is no longer published; indexing aborted for policy compliance."
                )

            # 1. Read PDF bytes from existing Phase 2 storage abstraction
            storage = get_storage_provider()
            stream, _ = storage.open_stream(resolved.file_key)
            pdf_bytes = b"".join(stream)
            file_sha256 = hashlib.sha256(pdf_bytes).hexdigest()

            # 2. Extract page-level text (+ OCR if configured and scanned pages found)
            extractor = PdfDocumentExtractor(
                ocr_enabled=settings.OCR_ENABLED and settings.OCR_PROVIDER != "none",
                ocr_languages=settings.OCR_LANGUAGES,
                ocr_min_chars_per_page=settings.OCR_MIN_CHARS_PER_PAGE,
                ocr_backend=self.ocr_backend,
            )

            if settings.OCR_ENABLED and settings.OCR_PROVIDER != "none":
                job.job_status = DocumentProcessingStatus.OCR_PROCESSING
                indexed.processing_status = DocumentProcessingStatus.OCR_PROCESSING
                self.db.commit()

            extraction = extractor.extract(pdf_bytes)

            # 3. Chapter-aware token chunking
            job.job_status = DocumentProcessingStatus.CHUNKING
            indexed.processing_status = DocumentProcessingStatus.CHUNKING
            self.db.commit()

            drafts = chunk_extracted_pages(
                extraction.pages,
                chapters=resolved.chapters,
                default_chapter=resolved.default_chapter,
                chunk_size_tokens=settings.RAG_CHUNK_SIZE_TOKENS,
                chunk_overlap_tokens=settings.RAG_CHUNK_OVERLAP_TOKENS,
                document_id=resolved.resource_id,
            )
            if not drafts:
                raise PdfExtractionError(
                    "Text extraction completed but produced zero indexable text chunks."
                )

            # 4. Generate multilingual embeddings in batches
            job.job_status = DocumentProcessingStatus.EMBEDDING
            indexed.processing_status = DocumentProcessingStatus.EMBEDDING
            self.db.commit()

            embedder = self.embedding_provider or get_embedding_provider()
            texts = [d.chunk_text for d in drafts]
            batch_size = 64
            vectors: list[list[float]] = []
            for start in range(0, len(texts), batch_size):
                vectors.extend(embedder.embed_passages(texts[start : start + batch_size]))
            if len(vectors) != len(drafts):
                raise RuntimeError("Embedding provider returned mismatched vector count.")

            # 5. Save new version chunks, then remove old version chunks atomically (zero duplicates!)
            version = job.document_version
            for draft, vec in zip(drafts, vectors):
                self.db.add(
                    DocumentChunk(
                        indexed_resource_id=indexed.id,
                        document_id=resolved.resource_id,
                        document_version=version,
                        resource_type=resolved.resource_type,
                        book_id=resolved.book_id,
                        chapter_id=draft.chapter_id,
                        board_id=resolved.board_id,
                        class_id=resolved.class_id,
                        subject_id=resolved.subject_id,
                        academic_session_id=resolved.academic_session_id,
                        page_start=draft.page_start,
                        page_end=draft.page_end,
                        section_heading=draft.section_heading,
                        chunk_index=draft.chunk_index,
                        chunk_text=draft.chunk_text,
                        token_count=draft.token_count,
                        content_hash=draft.content_hash,
                        embedding=vec,
                        is_active=True,
                    )
                )
            self.db.flush()
            self.repo.deactivate_old_chunks(indexed.id, keep_version=version)

            final_status = (
                DocumentProcessingStatus.NEEDS_REVIEW
                if extraction.needs_review
                else DocumentProcessingStatus.INDEXED
            )
            finished_at = utc_now()
            indexed.file_sha256 = file_sha256
            indexed.current_version = version
            indexed.embedding_model = f"{embedder.provider_name}:{embedder.model_name}"
            indexed.processing_status = final_status
            indexed.chunk_count = len(drafts)
            indexed.total_pages = extraction.total_pages
            indexed.extracted_pages = extraction.extracted_pages
            indexed.ocr_pages = extraction.ocr_pages
            indexed.quality_notes = (
                " | ".join(extraction.quality_notes) if extraction.quality_notes else None
            )
            indexed.extracted_preview = extraction.preview_text
            indexed.last_error = None
            indexed.last_indexed_at = finished_at

            job.job_status = final_status
            job.error_message = None
            job.completed_at = finished_at
            self.db.commit()
            logger.info(
                "Indexed %s %s (v%s): %s chunks across %s/%s pages [%s]",
                resolved.resource_type,
                resolved.resource_id,
                version,
                len(drafts),
                extraction.extracted_pages,
                extraction.total_pages,
                final_status.value,
            )
            return indexed

        except Exception as exc:
            err_msg = str(exc)[:1500]
            logger.warning("Ingestion failed for job %s: %s", job_id, err_msg)
            self.db.rollback()
            # Re-fetch fresh entities after rollback to persist clean failure state
            fresh_job = self.repo.get_job_by_id(job_id)
            fresh_indexed = self.repo.get_indexed_resource(job.resource_type, job.resource_id)
            finished_at = utc_now()
            if fresh_job is not None:
                fresh_job.job_status = DocumentProcessingStatus.FAILED
                fresh_job.error_message = err_msg
                fresh_job.completed_at = finished_at
            if fresh_indexed is not None:
                fresh_indexed.processing_status = DocumentProcessingStatus.FAILED
                fresh_indexed.last_error = err_msg
            self.db.commit()
            if fresh_indexed is not None:
                return fresh_indexed
            raise

    # -------------------------------------------------------------------------
    # Admin Knowledge Base Inspection & Controls
    # -------------------------------------------------------------------------
    def _build_kb_item(
        self,
        *,
        resource_id: uuid.UUID,
        resource_type: str,
        title: str,
        board_name: str,
        class_name: str,
        subject_name: str,
        session_name: str | None,
        content_status: ContentStatus,
        indexed: AiIndexedResource | None,
    ) -> AdminKbResourceItemResponse:
        return AdminKbResourceItemResponse(
            resource_id=resource_id,
            resource_type=resource_type,
            title=title,
            board_name=board_name,
            class_name=class_name,
            subject_name=subject_name,
            session_name=session_name,
            content_status=content_status.value,
            processing_status=(
                indexed.processing_status if indexed else DocumentProcessingStatus.PENDING
            ),
            ai_enabled=indexed.ai_enabled if indexed else True,
            current_version=indexed.current_version if indexed else 0,
            chunk_count=indexed.chunk_count if indexed else 0,
            total_pages=indexed.total_pages if indexed else 0,
            extracted_pages=indexed.extracted_pages if indexed else 0,
            ocr_pages=indexed.ocr_pages if indexed else 0,
            last_indexed_at=indexed.last_indexed_at if indexed else None,
            last_error=indexed.last_error if indexed else None,
            quality_notes=indexed.quality_notes if indexed else None,
        )

    def list_kb_resources(
        self,
        *,
        status_filter: DocumentProcessingStatus | None = None,
        include_unpublished: bool = False,
    ) -> list[AdminKbResourceItemResponse]:
        indexed_map = {
            (row.resource_type, row.resource_id): row for row in self.repo.list_indexed_resources()
        }
        items: list[AdminKbResourceItemResponse] = []

        for book in self.repo.list_indexable_books():
            if not include_unpublished and book.status != ContentStatus.PUBLISHED:
                continue
            item = self._build_kb_item(
                resource_id=book.id,
                resource_type="book",
                title=book.title,
                board_name=book.board.name,
                class_name=book.academic_class.name,
                subject_name=book.subject.name,
                session_name=book.academic_session.name if book.academic_session else None,
                content_status=book.status,
                indexed=indexed_map.get(("book", book.id)),
            )
            if status_filter is None or item.processing_status == status_filter:
                items.append(item)

        for mat in self.repo.list_indexable_materials():
            if not include_unpublished and mat.status != ContentStatus.PUBLISHED:
                continue
            item = self._build_kb_item(
                resource_id=mat.id,
                resource_type="learning_material",
                title=mat.title,
                board_name=mat.board.name,
                class_name=mat.academic_class.name,
                subject_name=mat.subject.name,
                session_name=mat.academic_session.name if mat.academic_session else None,
                content_status=mat.status,
                indexed=indexed_map.get(("learning_material", mat.id)),
            )
            if status_filter is None or item.processing_status == status_filter:
                items.append(item)

        return items

    def get_kb_statistics(self) -> AdminKbStatisticsResponse:
        settings = get_settings()
        all_published = self.list_kb_resources(include_unpublished=False)
        processing_states = {
            DocumentProcessingStatus.EXTRACTING,
            DocumentProcessingStatus.OCR_PROCESSING,
            DocumentProcessingStatus.CHUNKING,
            DocumentProcessingStatus.EMBEDDING,
        }
        return AdminKbStatisticsResponse(
            total_published_resources=len(all_published),
            indexed_resources=sum(
                1 for r in all_published if r.processing_status == DocumentProcessingStatus.INDEXED
            ),
            pending_resources=sum(
                1 for r in all_published if r.processing_status == DocumentProcessingStatus.PENDING
            ),
            processing_resources=sum(
                1 for r in all_published if r.processing_status in processing_states
            ),
            failed_resources=sum(
                1 for r in all_published if r.processing_status == DocumentProcessingStatus.FAILED
            ),
            needs_review_resources=sum(
                1
                for r in all_published
                if r.processing_status == DocumentProcessingStatus.NEEDS_REVIEW
            ),
            disabled_resources=sum(1 for r in all_published if not r.ai_enabled),
            total_chunks=sum(r.chunk_count for r in all_published),
            last_indexing_activity=self.repo.get_last_indexing_timestamp(),
            embedding_provider=settings.EMBEDDING_PROVIDER,
            embedding_model=settings.EMBEDDING_MODEL,
            llm_provider=settings.LLM_PROVIDER,
            llm_model=settings.LLM_MODEL,
            feedback_summary=self.repo.get_aggregated_feedback_counts(),
        )

    def get_kb_resource_detail(
        self, resource_id: uuid.UUID, *, resource_type: str | None = None
    ) -> AdminKbResourceDetailResponse:
        resolved = self._resolve_resource(resource_id, resource_type=resource_type)
        indexed = self.repo.get_indexed_resource(resolved.resource_type, resolved.resource_id)
        base = self._build_kb_item(
            resource_id=resolved.resource_id,
            resource_type=resolved.resource_type,
            title=resolved.title,
            board_name=resolved.board_name,
            class_name=resolved.class_name,
            subject_name=resolved.subject_name,
            session_name=resolved.session_name,
            content_status=resolved.content_status,
            indexed=indexed,
        )

        chapter_mapping: list[AdminKbChapterMappingResponse] = []
        recent_jobs: list[AdminKbJobResponse] = []
        if indexed is not None:
            chunks = self.repo.list_active_chunks_for_resource(indexed.id)
            grouped: dict[uuid.UUID | None, dict[str, object]] = {}
            for ch in chunks:
                entry = grouped.setdefault(
                    ch.chapter_id,
                    {
                        "title": (
                            f"Chapter {ch.chapter.chapter_number}: {ch.chapter.title}"
                            if ch.chapter
                            else "Unmapped / General Pages"
                        ),
                        "page_start": ch.page_start,
                        "page_end": ch.page_end,
                        "count": 0,
                    },
                )
                entry["count"] = int(entry["count"]) + 1
                if ch.page_start is not None:
                    prev_s = entry["page_start"]
                    entry["page_start"] = (
                        min(int(prev_s), ch.page_start) if prev_s is not None else ch.page_start
                    )
                if ch.page_end is not None:
                    prev_e = entry["page_end"]
                    entry["page_end"] = (
                        max(int(prev_e), ch.page_end) if prev_e is not None else ch.page_end
                    )

            for ch_id, info in grouped.items():
                chapter_mapping.append(
                    AdminKbChapterMappingResponse(
                        chapter_id=ch_id,
                        chapter_title=str(info["title"]),
                        page_start=info["page_start"],  # type: ignore[arg-type]
                        page_end=info["page_end"],  # type: ignore[arg-type]
                        chunk_count=int(info["count"]),
                    )
                )
            chapter_mapping.sort(key=lambda x: (x.page_start if x.page_start is not None else 10**9))

            recent_jobs = [
                AdminKbJobResponse(
                    id=j.id,
                    document_version=j.document_version,
                    job_status=j.job_status,
                    error_message=j.error_message,
                    retry_count=j.retry_count,
                    started_at=j.started_at,
                    completed_at=j.completed_at,
                    created_at=j.created_at,
                )
                for j in indexed.jobs[:10]
            ]

        return AdminKbResourceDetailResponse(
            **base.model_dump(),
            embedding_model=indexed.embedding_model if indexed else None,
            file_sha256=indexed.file_sha256 if indexed else None,
            extracted_preview=indexed.extracted_preview if indexed else None,
            chapter_mapping=chapter_mapping,
            recent_jobs=recent_jobs,
        )

    def toggle_resource_ai_access(
        self,
        resource_id: uuid.UUID,
        *,
        ai_enabled: bool,
        resource_type: str | None = None,
    ) -> AdminKbResourceDetailResponse:
        resolved = self._resolve_resource(resource_id, resource_type=resource_type)
        if ai_enabled and resolved.content_status != ContentStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot enable AI retrieval for an unpublished resource.",
            )
        indexed = self.repo.get_indexed_resource(resolved.resource_type, resolved.resource_id)
        if indexed is None:
            indexed = AiIndexedResource(
                resource_type=resolved.resource_type,
                resource_id=resolved.resource_id,
                current_version=0,
                processing_status=DocumentProcessingStatus.PENDING,
                ai_enabled=ai_enabled,
            )
            self.db.add(indexed)
        else:
            indexed.ai_enabled = ai_enabled
        self.db.commit()
        return self.get_kb_resource_detail(resolved.resource_id, resource_type=resolved.resource_type)


def run_ingestion_job_in_background(bind_engine: object, job_id: uuid.UUID) -> None:
    """BackgroundTasks worker opening its own isolated DB session bound to the active engine."""
    SessionFactory = sessionmaker(
        bind=bind_engine,  # type: ignore[arg-type]
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    session = SessionFactory()
    try:
        DocumentIngestionService(session).process_job(job_id)
    except Exception as exc:
        logger.exception("Unhandled error during background ingestion job %s: %s", job_id, exc)
    finally:
        session.close()
