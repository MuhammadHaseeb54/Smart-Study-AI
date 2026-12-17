from __future__ import annotations

import csv
from datetime import datetime
import hashlib
import io
from pathlib import Path
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.academic import AcademicClass, AcademicSession, EducationBoard, Subject
from app.models.ai_tutor import AiIndexedResource, DocumentProcessingJob, DocumentProcessingStatus
from app.models.assessment import PastPaperProcessingJob, PastPaperProcessingStatus
from app.models.content import (
    Book,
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
)
from app.models.user import User
from app.schemas.content import (
    AdminContentCoverageAnalyticsResponse,
    BulkImportResponse,
    BulkImportRowResultResponse,
    ContentCoverageGapItem,
)
from app.services.content_service import ContentService

IMPORT_CSV_HEADERS = [
    "content_type",
    "title",
    "class",
    "board",
    "subject",
    "academic_session",
    "year",
    "medium",
    "publisher",
    "source_url",
    "document_filename",
    "verification_status",
]


def generate_bulk_import_csv_template() -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(IMPORT_CSV_HEADERS)
    writer.writerow(
        [
            "textbook",
            "Physics Class 9 (English Medium)",
            "Class 9",
            "BISE Lahore",
            "Physics",
            "2025-2026",
            "2025",
            "english",
            "Punjab Curriculum and Textbook Board (PCTB)",
            "https://pctb.punjab.gov.pk",
            "physics_class9_pctb.pdf",
            "pending_verification",
        ]
    )
    writer.writerow(
        [
            "past_paper",
            "BISE Lahore Physics Annual 2024",
            "Class 9",
            "BISE Lahore",
            "Physics",
            "2025-2026",
            "2024",
            "english",
            "BISE Lahore",
            "",
            "bise_lahore_physics_2024.pdf",
            "pending_verification",
        ]
    )
    return buf.getvalue()


class _BytesUploadFile(UploadFile):
    """Lightweight in-memory UploadFile wrapper reusing ContentService validation cleanly."""

    def __init__(self, filename: str, data: bytes, content_type: str = "application/pdf") -> None:
        super().__init__(
            file=io.BytesIO(data),
            filename=filename,
            headers={"content-type": content_type},
        )


class ContentImportService:
    """Bulk PDF + CSV metadata import with duplicate detection & real coverage analytics."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.content_service = ContentService(db)

    def _resolve_board(self, raw: str, boards: list[EducationBoard]) -> EducationBoard | None:
        needle = raw.strip().lower()
        if not needle:
            return None
        for b in boards:
            if b.name.lower() == needle or b.code.lower() == needle:
                return b
        for b in boards:
            if needle in b.name.lower():
                return b
        return None

    def _resolve_class(self, raw: str, classes: list[AcademicClass]) -> AcademicClass | None:
        needle = raw.strip().lower()
        if not needle:
            return None
        digits = "".join(ch for ch in needle if ch.isdigit())
        for c in classes:
            if c.name.lower() == needle or (digits and str(c.grade_number) == digits):
                return c
        return None

    def _resolve_subject(
        self, raw: str, class_id: uuid.UUID, board_id: uuid.UUID, subjects: list[Subject]
    ) -> Subject | None:
        needle = raw.strip().lower()
        if not needle:
            return None
        applicable = [
            s
            for s in subjects
            if s.class_id == class_id and (s.board_id is None or s.board_id == board_id)
        ]
        for s in applicable:
            if s.name.lower() == needle or (s.code and s.code.lower() == needle):
                return s
        return None

    def _resolve_session(
        self, raw: str, sessions: list[AcademicSession]
    ) -> AcademicSession | None:
        needle = raw.strip().lower()
        if not needle:
            return None
        for s in sessions:
            if s.name.lower() == needle:
                return s
        return None

    def _is_existing_duplicate(
        self,
        *,
        ctype: str,
        title: str,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
        year: int | None,
    ) -> bool:
        norm_title = title.strip().lower()
        if ctype == "textbook":
            return (
                self.db.scalar(
                    select(Book.id).where(
                        func.lower(Book.title) == norm_title,
                        Book.board_id == board_id,
                        Book.class_id == class_id,
                        Book.subject_id == subject_id,
                    )
                )
                is not None
            )
        if ctype == "past_paper":
            stmt = select(PastPaper.id).where(
                func.lower(PastPaper.title) == norm_title,
                PastPaper.board_id == board_id,
                PastPaper.class_id == class_id,
                PastPaper.subject_id == subject_id,
            )
            if year:
                stmt = stmt.where(PastPaper.exam_year == year)
            return self.db.scalar(stmt) is not None
        if ctype == "model_paper":
            return (
                self.db.scalar(
                    select(ModelPaper.id).where(
                        func.lower(ModelPaper.title) == norm_title,
                        ModelPaper.board_id == board_id,
                        ModelPaper.class_id == class_id,
                        ModelPaper.subject_id == subject_id,
                    )
                )
                is not None
            )
        if ctype == "pairing_scheme":
            return (
                self.db.scalar(
                    select(PairingScheme.id).where(
                        func.lower(PairingScheme.title) == norm_title,
                        PairingScheme.board_id == board_id,
                        PairingScheme.class_id == class_id,
                        PairingScheme.subject_id == subject_id,
                    )
                )
                is not None
            )
        return (
            self.db.scalar(
                select(LearningMaterial.id).where(
                    func.lower(LearningMaterial.title) == norm_title,
                    LearningMaterial.board_id == board_id,
                    LearningMaterial.class_id == class_id,
                    LearningMaterial.subject_id == subject_id,
                )
            )
            is not None
        )

    async def bulk_import(
        self,
        admin: User,
        *,
        metadata_csv: UploadFile,
        pdf_files: list[UploadFile],
    ) -> BulkImportResponse:
        raw_csv = await metadata_csv.read()
        if not raw_csv:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded CSV metadata file is empty."
            )
        try:
            decoded = raw_csv.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="CSV metadata must be UTF-8 encoded."
            ) from exc

        reader = csv.DictReader(io.StringIO(decoded))
        fieldnames = [h.strip() for h in (reader.fieldnames or []) if h]
        required_cols = {"content_type", "title", "class", "board", "subject", "document_filename"}
        missing_cols = required_cols - set(fieldnames)
        if missing_cols:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"CSV is missing required columns: {', '.join(sorted(missing_cols))}",
            )

        # Read uploaded PDF files into basename map with SHA-256 fingerprints
        file_map: dict[str, tuple[str, bytes, str, str]] = {}
        for upload in pdf_files:
            base = Path(upload.filename or "").name.strip()
            if not base:
                continue
            data = await upload.read()
            sha = hashlib.sha256(data).hexdigest()
            file_map[base.lower()] = (base, data, upload.content_type or "application/pdf", sha)

        boards = list(self.db.scalars(select(EducationBoard).where(EducationBoard.is_active.is_(True))).all())
        classes = list(self.db.scalars(select(AcademicClass).where(AcademicClass.is_active.is_(True))).all())
        subjects = list(self.db.scalars(select(Subject).where(Subject.is_active.is_(True))).all())
        sessions = list(self.db.scalars(select(AcademicSession).where(AcademicSession.is_active.is_(True))).all())

        results: list[BulkImportRowResultResponse] = []
        imported_count = 0
        duplicate_count = 0
        failed_count = 0
        seen_batch_hashes: set[tuple[str, str, uuid.UUID, uuid.UUID, uuid.UUID]] = set()

        for row_num, raw_row in enumerate(reader, start=2):
            row = {(k or "").strip(): (v or "").strip() for k, v in raw_row.items()}
            raw_type = row.get("content_type", "").lower().replace("-", "_").replace(" ", "_")
            ctype_map = {
                "book": "textbook",
                "textbook": "textbook",
                "ebook": "textbook",
                "past_paper": "past_paper",
                "model_paper": "model_paper",
                "pairing_scheme": "pairing_scheme",
                "learning_material": "learning_material",
                "notes": "learning_material",
            }
            ctype = ctype_map.get(raw_type, raw_type)
            title = row.get("title", "")
            doc_filename = Path(row.get("document_filename", "")).name

            if ctype not in {"textbook", "past_paper", "model_paper", "pairing_scheme", "learning_material"}:
                failed_count += 1
                results.append(
                    BulkImportRowResultResponse(
                        row_number=row_num,
                        content_type=raw_type or "unknown",
                        title=title or "(missing title)",
                        document_filename=doc_filename,
                        outcome="failed",
                        message="Unsupported content_type. Use textbook, past_paper, model_paper, pairing_scheme, or learning_material.",
                    )
                )
                continue

            if len(title) < 3:
                failed_count += 1
                results.append(
                    BulkImportRowResultResponse(
                        row_number=row_num,
                        content_type=ctype,
                        title=title,
                        document_filename=doc_filename,
                        outcome="failed",
                        message="Title must be at least 3 characters.",
                    )
                )
                continue

            board = self._resolve_board(row.get("board", ""), boards)
            cls_obj = self._resolve_class(row.get("class", ""), classes)
            if not board or not cls_obj:
                failed_count += 1
                results.append(
                    BulkImportRowResultResponse(
                        row_number=row_num,
                        content_type=ctype,
                        title=title,
                        document_filename=doc_filename,
                        outcome="failed",
                        message="Could not match active Punjab board or class name.",
                    )
                )
                continue

            subj = self._resolve_subject(row.get("subject", ""), cls_obj.id, board.id, subjects)
            if not subj:
                failed_count += 1
                results.append(
                    BulkImportRowResultResponse(
                        row_number=row_num,
                        content_type=ctype,
                        title=title,
                        document_filename=doc_filename,
                        outcome="failed",
                        message=f"Subject '{row.get('subject')}' is not valid for {cls_obj.name} / {board.name}.",
                    )
                )
                continue

            file_entry = file_map.get(doc_filename.lower())
            if not file_entry:
                failed_count += 1
                results.append(
                    BulkImportRowResultResponse(
                        row_number=row_num,
                        content_type=ctype,
                        title=title,
                        document_filename=doc_filename,
                        outcome="failed",
                        message=f"Matching PDF file '{doc_filename}' was not attached in this upload batch.",
                    )
                )
                continue

            orig_name, file_bytes, mime_type, sha256 = file_entry
            year_val: int | None = None
            raw_year = row.get("year", "")
            if raw_year.isdigit():
                year_val = int(raw_year)

            batch_sig = (ctype, sha256, board.id, cls_obj.id, subj.id)
            if batch_sig in seen_batch_hashes or self._is_existing_duplicate(
                ctype=ctype,
                title=title,
                board_id=board.id,
                class_id=cls_obj.id,
                subject_id=subj.id,
                year=year_val,
            ):
                duplicate_count += 1
                results.append(
                    BulkImportRowResultResponse(
                        row_number=row_num,
                        content_type=ctype,
                        title=title,
                        document_filename=orig_name,
                        outcome="duplicate",
                        message="Skipped duplicate document already present in library or batch.",
                    )
                )
                continue

            session_obj = self._resolve_session(row.get("academic_session", ""), sessions)
            medium_raw = row.get("medium", "english").lower()
            language = ContentLanguage.URDU if "urdu" in medium_raw else ContentLanguage.ENGLISH
            publisher = row.get("publisher") or None
            source_url = row.get("source_url") or None
            wrapped_pdf = _BytesUploadFile(orig_name, file_bytes, mime_type)

            # STRICT RULE: Never automatically verify or publish imported documents!
            try:
                if ctype == "textbook":
                    created = await self.content_service.create_book(
                        admin,
                        title=title,
                        description=None,
                        board_id=board.id,
                        class_id=cls_obj.id,
                        subject_id=subj.id,
                        academic_session_id=session_obj.id if session_obj else None,
                        language=language,
                        edition=raw_year or None,
                        publisher=publisher,
                        author=None,
                        source_name=publisher or "Admin Bulk Import",
                        source_url=source_url,
                        copyright_status=CopyrightStatus.PENDING_VERIFICATION,
                        attribution=publisher,
                        download_allowed=True,
                        initial_status=ContentStatus.PENDING_REVIEW,
                        pdf_file=wrapped_pdf,
                        cover_image=None,
                    )
                elif ctype == "past_paper":
                    created = await self.content_service.create_past_paper(
                        admin,
                        title=title,
                        board_id=board.id,
                        class_id=cls_obj.id,
                        subject_id=subj.id,
                        exam_year=year_val or datetime.utcnow().year,
                        exam_type=ExamType.ANNUAL,
                        session=None,
                        paper_type=PaperType.COMBINED,
                        language=language,
                        total_marks=None,
                        duration_minutes=None,
                        source_name=publisher or board.name,
                        source_url=source_url,
                        copyright_status=CopyrightStatus.PENDING_VERIFICATION,
                        attribution=publisher or board.name,
                        download_allowed=True,
                        initial_status=ContentStatus.PENDING_REVIEW,
                        pdf_file=wrapped_pdf,
                    )
                elif ctype == "model_paper":
                    created = await self.content_service.create_model_paper(
                        admin,
                        title=title,
                        board_id=board.id,
                        class_id=cls_obj.id,
                        subject_id=subj.id,
                        academic_session_id=session_obj.id if session_obj else None,
                        paper_type=PaperType.COMBINED,
                        language=language,
                        total_marks=None,
                        duration_minutes=None,
                        source_name=publisher or board.name,
                        source_url=source_url,
                        copyright_status=CopyrightStatus.PENDING_VERIFICATION,
                        attribution=publisher or board.name,
                        download_allowed=True,
                        initial_status=ContentStatus.PENDING_REVIEW,
                        pdf_file=wrapped_pdf,
                    )
                elif ctype == "pairing_scheme":
                    created = await self.content_service.create_pairing_scheme(
                        admin,
                        title=title,
                        board_id=board.id,
                        class_id=cls_obj.id,
                        subject_id=subj.id,
                        academic_session_id=session_obj.id if session_obj else None,
                        scheme_year=year_val or datetime.utcnow().year,
                        language=language,
                        description=None,
                        is_verified=False,
                        source_name=publisher or board.name,
                        source_url=source_url,
                        copyright_status=CopyrightStatus.PENDING_VERIFICATION,
                        attribution=publisher or board.name,
                        download_allowed=True,
                        initial_status=ContentStatus.PENDING_REVIEW,
                        pdf_file=wrapped_pdf,
                    )
                else:
                    created = await self.content_service.create_learning_material(
                        admin,
                        title=title,
                        description=None,
                        material_type=MaterialType.CHAPTER_NOTES,
                        board_id=board.id,
                        class_id=cls_obj.id,
                        subject_id=subj.id,
                        chapter_id=None,
                        academic_session_id=session_obj.id if session_obj else None,
                        language=language,
                        source_name=publisher or "Admin Bulk Import",
                        source_url=source_url,
                        copyright_status=CopyrightStatus.PENDING_VERIFICATION,
                        attribution=publisher,
                        download_allowed=True,
                        initial_status=ContentStatus.PENDING_REVIEW,
                        pdf_file=wrapped_pdf,
                    )

                seen_batch_hashes.add(batch_sig)
                imported_count += 1
                results.append(
                    BulkImportRowResultResponse(
                        row_number=row_num,
                        content_type=ctype,
                        title=title,
                        document_filename=orig_name,
                        outcome="imported",
                        resource_id=created.id,
                        publication_status=ContentStatus.PENDING_REVIEW.value,
                        message="Uploaded to Pending Review queue for admin verification before publishing.",
                    )
                )
            except HTTPException as exc:
                failed_count += 1
                results.append(
                    BulkImportRowResultResponse(
                        row_number=row_num,
                        content_type=ctype,
                        title=title,
                        document_filename=orig_name,
                        outcome="failed",
                        message=str(exc.detail),
                    )
                )
            except Exception as exc:
                failed_count += 1
                results.append(
                    BulkImportRowResultResponse(
                        row_number=row_num,
                        content_type=ctype,
                        title=title,
                        document_filename=orig_name,
                        outcome="failed",
                        message=f"Import error: {str(exc)[:180]}",
                    )
                )

        return BulkImportResponse(
            total_rows=len(results),
            imported_count=imported_count,
            duplicate_count=duplicate_count,
            failed_count=failed_count,
            rows=results,
        )

    def get_coverage_analytics(
        self,
        *,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
    ) -> AdminContentCoverageAnalyticsResponse:
        total_books = int(self.db.scalar(select(func.count(Book.id))) or 0)
        pub_books = int(
            self.db.scalar(select(func.count(Book.id)).where(Book.status == ContentStatus.PUBLISHED))
            or 0
        )
        total_pp = int(self.db.scalar(select(func.count(PastPaper.id))) or 0)
        total_mp = int(self.db.scalar(select(func.count(ModelPaper.id))) or 0)
        total_ps = int(self.db.scalar(select(func.count(PairingScheme.id))) or 0)

        pending_verification = 0
        for model in (Book, LearningMaterial, PastPaper, ModelPaper, PairingScheme):
            pending_verification += int(
                self.db.scalar(
                    select(func.count(model.id)).where(
                        model.status.in_([ContentStatus.DRAFT, ContentStatus.PENDING_REVIEW])
                    )
                )
                or 0
            )

        failed_doc_jobs = int(
            self.db.scalar(
                select(func.count(DocumentProcessingJob.id)).where(
                    DocumentProcessingJob.job_status == DocumentProcessingStatus.FAILED
                )
            )
            or 0
        )
        failed_pp_jobs = int(
            self.db.scalar(
                select(func.count(PastPaperProcessingJob.id)).where(
                    PastPaperProcessingJob.status == PastPaperProcessingStatus.FAILED
                )
            )
            or 0
        )
        indexed_count = int(
            self.db.scalar(
                select(func.count(AiIndexedResource.id)).where(
                    AiIndexedResource.processing_status == DocumentProcessingStatus.INDEXED
                )
            )
            or 0
        )
        pub_materials = int(
            self.db.scalar(
                select(func.count(LearningMaterial.id)).where(
                    LearningMaterial.status == ContentStatus.PUBLISHED
                )
            )
            or 0
        )
        pending_indexing = max(0, (pub_books + pub_materials) - indexed_count)

        # Build real Board × Class × Subject coverage matrix
        boards_q = select(EducationBoard).where(EducationBoard.is_active.is_(True)).order_by(EducationBoard.name)
        if board_id:
            boards_q = boards_q.where(EducationBoard.id == board_id)
        boards = list(self.db.scalars(boards_q).all())

        classes_q = select(AcademicClass).where(AcademicClass.is_active.is_(True)).order_by(AcademicClass.grade_number)
        if class_id:
            classes_q = classes_q.where(AcademicClass.id == class_id)
        classes = list(self.db.scalars(classes_q).all())

        subjects = list(self.db.scalars(select(Subject).where(Subject.is_active.is_(True)).order_by(Subject.name)).all())

        def _count_map(model) -> dict[tuple[uuid.UUID, uuid.UUID, uuid.UUID], int]:
            rows = self.db.execute(
                select(model.board_id, model.class_id, model.subject_id, func.count(model.id))
                .where(model.status == ContentStatus.PUBLISHED)
                .group_by(model.board_id, model.class_id, model.subject_id)
            ).all()
            return {(r[0], r[1], r[2]): int(r[3]) for r in rows}

        books_map = _count_map(Book)
        pp_map = _count_map(PastPaper)
        mp_map = _count_map(ModelPaper)
        ps_map = _count_map(PairingScheme)

        gaps: list[ContentCoverageGapItem] = []
        total_slots = 0
        missing_books = 0
        missing_pp = 0

        for b in boards:
            for c in classes:
                applicable = [
                    s for s in subjects if s.class_id == c.id and (s.board_id is None or s.board_id == b.id)
                ]
                for s in applicable:
                    total_slots += 1
                    key = (b.id, c.id, s.id)
                    bc = books_map.get(key, 0)
                    pc = pp_map.get(key, 0)
                    mc = mp_map.get(key, 0)
                    sc = ps_map.get(key, 0)
                    missing: list[str] = []
                    if bc == 0:
                        missing.append("textbook")
                        missing_books += 1
                    if pc == 0:
                        missing.append("past_paper")
                        missing_pp += 1
                    if mc == 0:
                        missing.append("model_paper")
                    if sc == 0:
                        missing.append("pairing_scheme")
                    if missing:
                        gaps.append(
                            ContentCoverageGapItem(
                                board_id=b.id,
                                board_name=b.name,
                                class_id=c.id,
                                class_name=c.name,
                                subject_id=s.id,
                                subject_name=s.name,
                                textbooks_count=bc,
                                past_papers_count=pc,
                                model_papers_count=mc,
                                pairing_schemes_count=sc,
                                missing_types=missing,
                            )
                        )

        return AdminContentCoverageAnalyticsResponse(
            total_textbooks=total_books,
            published_textbooks=pub_books,
            pending_verification=pending_verification,
            total_past_papers=total_pp,
            total_model_papers=total_mp,
            total_pairing_schemes=total_ps,
            failed_processing_jobs=failed_doc_jobs + failed_pp_jobs,
            indexed_resources_count=indexed_count,
            pending_indexing_count=pending_indexing,
            total_syllabus_slots=total_slots,
            slots_missing_textbooks=missing_books,
            slots_missing_past_papers=missing_pp,
            coverage_gaps=gaps[:150],
        )
