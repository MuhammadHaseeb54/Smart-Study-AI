from __future__ import annotations

import logging
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.ai.extraction import OcrBackend, PdfExtractionError
from app.ai.paper_extractor import PastPaperQuestionExtractor
from app.ai.topic_mapper import QuestionTopicMapper
from app.core.config import get_settings
from app.core.security import utc_now
from app.models.assessment import (
    PastPaperProcessingJob,
    PastPaperProcessingStatus,
    Question,
    QuestionOption,
    QuestionSource,
    QuestionSourceType,
    VerificationStatus,
)
from app.models.content import ContentAuditLog, ContentStatus, PastPaper
from app.models.user import User
from app.repositories.assessment_repository import AssessmentRepository
from app.schemas.assessment import (
    AdminPastPaperAnalysisDashboardResponse,
    PastPaperProcessingStatusResponse,
    QuestionAdminResponse,
    SubjectQuestionDistributionItem,
    YearQuestionDistributionItem,
)
from app.services.question_bank_service import serialize_question_admin
from app.storage.factory import get_storage_provider

logger = logging.getLogger(__name__)


def run_past_paper_job_in_background(bind: object, job_id: uuid.UUID) -> None:
    """BackgroundTasks entrypoint using a fresh DB session bound to the active engine."""
    SessionFactory = sessionmaker(bind=bind, autoflush=False, autocommit=False, expire_on_commit=False)
    with SessionFactory() as db:
        PastPaperProcessingService(db).process_job(job_id)


class PastPaperProcessingService:
    """Async-safe past paper PDF extraction, question segmentation, deduplication & topic suggestion."""

    def __init__(
        self,
        db: Session,
        *,
        ocr_backend: OcrBackend | None = None,
    ) -> None:
        self.db = db
        self.repo = AssessmentRepository(db)
        self.ocr_backend = ocr_backend

    def enqueue_processing(
        self,
        *,
        past_paper_id: uuid.UUID,
        actor: User,
        is_retry: bool = False,
    ) -> tuple[PastPaperProcessingStatusResponse, uuid.UUID]:
        paper = self.repo.get_past_paper_with_relations(past_paper_id)
        if paper is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Past paper not found.",
            )
        if paper.status != ContentStatus.PUBLISHED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only published past papers can be processed for question extraction.",
            )

        prev_job = self.repo.get_latest_processing_job(paper.id)
        retry_count = ((prev_job.retry_count + 1) if prev_job else 0) if is_retry else 0

        job = PastPaperProcessingJob(
            past_paper_id=paper.id,
            status=PastPaperProcessingStatus.PENDING,
            retry_count=retry_count,
            triggered_by=actor.id,
        )
        self.db.add(job)
        self.db.add(
            ContentAuditLog(
                resource_type="past_paper",
                resource_id=paper.id,
                action="past_paper_extraction_queued" if not is_retry else "past_paper_extraction_retried",
                actor_id=actor.id,
                details=f"Queued question extraction job {job.id}",
            )
        )
        self.db.commit()
        self.db.refresh(job)

        return self._serialize_status(paper, job), job.id

    def process_job(self, job_id: uuid.UUID) -> PastPaperProcessingJob | None:
        job = self.repo.get_processing_job(job_id)
        if job is None:
            return None
        paper = self.repo.get_past_paper_with_relations(job.past_paper_id)
        if paper is None:
            job.status = PastPaperProcessingStatus.FAILED
            job.error_message = "Source past paper no longer exists."
            job.completed_at = utc_now()
            self.db.commit()
            return job

        settings = get_settings()
        try:
            job.status = PastPaperProcessingStatus.EXTRACTING
            job.started_at = utc_now()
            job.error_message = None
            self.db.commit()

            storage = get_storage_provider()
            try:
                stream, _ = storage.open_stream(paper.file_key)
                pdf_bytes = b"".join(stream)
            except Exception as exc:
                raise PdfExtractionError(f"Failed to read stored PDF file: {exc}") from exc

            if settings.OCR_ENABLED:
                job.status = PastPaperProcessingStatus.OCR_PROCESSING
                self.db.commit()

            extractor = PastPaperQuestionExtractor(
                ocr_enabled=settings.OCR_ENABLED,
                ocr_languages=settings.OCR_LANGUAGES,
                ocr_min_chars_per_page=settings.OCR_MIN_CHARS_PER_PAGE,
                ocr_backend=self.ocr_backend,
            )

            job.status = PastPaperProcessingStatus.SEGMENTING
            self.db.commit()

            extraction = extractor.extract_questions(pdf_bytes)
            job.total_pages = extraction.pdf_result.total_pages
            job.extracted_pages = extraction.pdf_result.extracted_pages
            job.ocr_pages = extraction.pdf_result.ocr_pages

            job.status = PastPaperProcessingStatus.CLASSIFYING
            self.db.commit()

            candidates = extraction.candidates

            job.status = PastPaperProcessingStatus.MAPPING
            self.db.commit()

            mapper = QuestionTopicMapper(self.db)
            suggestions = mapper.suggest_for_batch(
                question_texts=[c.question_text for c in candidates],
                board_id=paper.board_id,
                class_id=paper.class_id,
                subject_id=paper.subject_id,
            )

            actor_id = job.triggered_by or paper.uploaded_by
            created_or_linked = 0
            quality_notes = list(extraction.quality_notes)
            deduped_count = 0

            for cand, suggestion in zip(candidates, suggestions):
                existing = self.repo.find_question_by_hash(
                    board_id=paper.board_id,
                    class_id=paper.class_id,
                    subject_id=paper.subject_id,
                    content_hash=cand.content_hash,
                )
                if existing is not None:
                    # Link this paper as an additional historical source without duplicating the question
                    already_linked = any(
                        src.past_paper_id == paper.id
                        and (src.source_question_number or "") == (cand.source_question_number or "")
                        for src in existing.sources
                    )
                    if not already_linked:
                        self.db.add(
                            QuestionSource(
                                question_id=existing.id,
                                past_paper_id=paper.id,
                                source_question_number=cand.source_question_number,
                                source_page=cand.source_page,
                                source_section=cand.source_section,
                                exam_year=paper.exam_year,
                                marks=cand.marks,
                            )
                        )
                        deduped_count += 1
                    created_or_linked += 1
                    continue

                # ALWAYS save newly extracted questions as PENDING verification — never auto-publish!
                question = Question(
                    board_id=paper.board_id,
                    class_id=paper.class_id,
                    subject_id=paper.subject_id,
                    chapter_id=None,
                    topic_id=None,
                    suggested_chapter_id=suggestion.suggested_chapter_id,
                    suggested_topic_id=suggestion.suggested_topic_id,
                    mapping_confidence=suggestion.confidence,
                    mapping_method=suggestion.method,
                    question_text=cand.question_text,
                    question_type=cand.question_type,
                    difficulty_level=cand.difficulty_level,
                    marks=cand.marks,
                    language=cand.language,
                    has_diagram=cand.has_diagram,
                    diagram_note=cand.diagram_note,
                    source_type=QuestionSourceType.PAST_PAPER,
                    source_paper_id=paper.id,
                    source_year=paper.exam_year,
                    source_page=cand.source_page,
                    source_section=cand.source_section,
                    source_question_number=cand.source_question_number,
                    content_hash=cand.content_hash,
                    verification_status=VerificationStatus.PENDING,
                    is_active=True,
                    created_by=actor_id,
                )
                self.db.add(question)
                self.db.flush()

                for opt in cand.options:
                    self.db.add(
                        QuestionOption(
                            question_id=question.id,
                            option_label=opt.label,
                            option_text=opt.text,
                            display_order=opt.display_order,
                            is_correct=False,  # Admin must verify the answer key before publishing!
                        )
                    )

                self.db.add(
                    QuestionSource(
                        question_id=question.id,
                        past_paper_id=paper.id,
                        source_question_number=cand.source_question_number,
                        source_page=cand.source_page,
                        source_section=cand.source_section,
                        exam_year=paper.exam_year,
                        marks=cand.marks,
                    )
                )
                created_or_linked += 1

            if deduped_count > 0:
                quality_notes.append(
                    f"Linked {deduped_count} repeated question(s) to existing entries via question_sources."
                )

            job.extracted_questions_count = created_or_linked
            job.quality_notes = " | ".join(quality_notes)[:2000] if quality_notes else None
            job.status = PastPaperProcessingStatus.NEEDS_REVIEW
            job.completed_at = utc_now()
            self.db.commit()
            return job

        except (PdfExtractionError, Exception) as exc:
            logger.exception("Past paper extraction failed for paper %s: %s", paper.id, exc)
            self.db.rollback()
            fresh_job = self.repo.get_processing_job(job_id)
            if fresh_job is not None:
                fresh_job.status = PastPaperProcessingStatus.FAILED
                fresh_job.error_message = str(exc)[:1000]
                fresh_job.completed_at = utc_now()
                self.db.commit()
                return fresh_job
            return None

    def sync_paper_verification_status(self, paper_id: uuid.UUID) -> None:
        job = self.repo.get_latest_processing_job(paper_id)
        if job is None or job.status not in (
            PastPaperProcessingStatus.NEEDS_REVIEW,
            PastPaperProcessingStatus.VERIFIED,
        ):
            return
        questions = self.repo.list_questions_for_paper(paper_id)
        if not questions:
            return
        pending_count = sum(
            1 for q in questions if q.verification_status == VerificationStatus.PENDING
        )
        verified_count = sum(
            1 for q in questions if q.verification_status == VerificationStatus.VERIFIED
        )
        if pending_count == 0 and verified_count > 0:
            job.status = PastPaperProcessingStatus.VERIFIED
        elif pending_count > 0 and job.status == PastPaperProcessingStatus.VERIFIED:
            job.status = PastPaperProcessingStatus.NEEDS_REVIEW
        self.db.commit()

    def get_processing_status(self, past_paper_id: uuid.UUID) -> PastPaperProcessingStatusResponse:
        paper = self.repo.get_past_paper_with_relations(past_paper_id)
        if paper is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Past paper not found.",
            )
        job = self.repo.get_latest_processing_job(paper.id)
        return self._serialize_status(paper, job)

    def get_extracted_questions(self, past_paper_id: uuid.UUID) -> list[QuestionAdminResponse]:
        paper = self.repo.get_past_paper_with_relations(past_paper_id)
        if paper is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Past paper not found.",
            )
        questions = self.repo.list_questions_for_paper(paper.id)
        return [serialize_question_admin(q) for q in questions]

    def get_admin_dashboard(
        self,
        *,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
    ) -> AdminPastPaperAnalysisDashboardResponse:
        papers = self.repo.list_past_papers(
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            published_only=False,
        )
        statuses: list[PastPaperProcessingStatusResponse] = []
        processed_papers = 0
        awaiting_review = 0
        failed_jobs = 0

        year_map: dict[int, dict[str, int]] = {}
        subject_map: dict[str, int] = {}
        total_extracted = 0
        total_verified = 0

        for paper in papers:
            job = self.repo.get_latest_processing_job(paper.id)
            st = self._serialize_status(paper, job)
            statuses.append(st)

            if st.status in (
                PastPaperProcessingStatus.NEEDS_REVIEW,
                PastPaperProcessingStatus.VERIFIED,
            ):
                processed_papers += 1
            if st.status == PastPaperProcessingStatus.NEEDS_REVIEW:
                awaiting_review += 1
            if st.status == PastPaperProcessingStatus.FAILED:
                failed_jobs += 1

            y_entry = year_map.setdefault(paper.exam_year, {"papers": 0, "questions": 0})
            y_entry["papers"] += 1
            y_entry["questions"] += st.extracted_questions_count

            subject_map[paper.subject.name] = (
                subject_map.get(paper.subject.name, 0) + st.verified_questions_count
            )
            total_extracted += st.extracted_questions_count
            total_verified += st.verified_questions_count

        return AdminPastPaperAnalysisDashboardResponse(
            total_past_papers=len(papers),
            processed_papers=processed_papers,
            awaiting_review_papers=awaiting_review,
            failed_jobs=failed_jobs,
            total_extracted_questions=total_extracted,
            verified_questions=total_verified,
            subject_distribution=[
                SubjectQuestionDistributionItem(subject_name=k, question_count=v)
                for k, v in sorted(subject_map.items(), key=lambda x: (-x[1], x[0]))
            ],
            year_distribution=[
                YearQuestionDistributionItem(
                    exam_year=yr,
                    paper_count=data["papers"],
                    question_count=data["questions"],
                )
                for yr, data in sorted(year_map.items())
            ],
            papers=statuses,
        )

    def _serialize_status(
        self, paper: PastPaper, job: PastPaperProcessingJob | None
    ) -> PastPaperProcessingStatusResponse:
        questions = self.repo.list_questions_for_paper(paper.id)
        verified_count = sum(
            1 for q in questions if q.verification_status == VerificationStatus.VERIFIED
        )
        extracted_count = max(len(questions), job.extracted_questions_count if job else 0)
        return PastPaperProcessingStatusResponse(
            past_paper_id=paper.id,
            past_paper_title=paper.title,
            exam_year=paper.exam_year,
            board_name=paper.board.name,
            class_name=paper.academic_class.name,
            subject_name=paper.subject.name,
            job_id=job.id if job else None,
            status=job.status if job else PastPaperProcessingStatus.PENDING,
            total_pages=job.total_pages if job else 0,
            extracted_pages=job.extracted_pages if job else 0,
            ocr_pages=job.ocr_pages if job else 0,
            extracted_questions_count=extracted_count,
            verified_questions_count=verified_count,
            retry_count=job.retry_count if job else 0,
            error_message=job.error_message if job else None,
            quality_notes=job.quality_notes if job else None,
            started_at=job.started_at if job else None,
            completed_at=job.completed_at if job else None,
        )
