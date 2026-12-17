from typing import Any
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.academic import AcademicClass, Subject
from app.models.content import (
    Book,
    Chapter,
    ContentAuditLog,
    ContentLanguage,
    ContentStatus,
    ExamType,
    LearningMaterial,
    MaterialType,
    ModelPaper,
    PairingScheme,
    PaperType,
    PastPaper,
    ResourceType,
    StudentBookmark,
)


class ContentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Audit Log ---
    def add_audit_log(
        self,
        *,
        resource_type: str,
        resource_id: uuid.UUID,
        action: str,
        actor_id: uuid.UUID,
        details: str | None = None,
    ) -> ContentAuditLog:
        entry = ContentAuditLog(
            resource_type=resource_type,
            resource_id=resource_id,
            action=action,
            actor_id=actor_id,
            details=details[:500] if details else None,
        )
        self.db.add(entry)
        self.db.flush()
        return entry

    def list_recent_audit_logs(self, limit: int = 20) -> list[ContentAuditLog]:
        stmt = (
            select(ContentAuditLog)
            .options(joinedload(ContentAuditLog.actor))
            .order_by(ContentAuditLog.created_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).all())

    # --- Books ---
    def _book_options(self) -> list[Any]:
        return [
            joinedload(Book.board),
            joinedload(Book.academic_class),
            joinedload(Book.subject),
            joinedload(Book.academic_session),
            joinedload(Book.uploader),
            joinedload(Book.chapters),
        ]

    def get_book(self, book_id: uuid.UUID) -> Book | None:
        stmt = select(Book).options(*self._book_options()).where(Book.id == book_id)
        return self.db.scalar(stmt)

    def list_books(
        self,
        *,
        search: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        language: ContentLanguage | None = None,
        status: ContentStatus | None = None,
        statuses: list[ContentStatus] | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Book], int]:
        stmt = select(Book)

        if search:
            pattern = f"%{search.strip().lower()}%"
            chapter_subq = (
                select(Chapter.book_id)
                .where(func.lower(Chapter.title).like(pattern), Chapter.is_active.is_(True))
                .scalar_subquery()
            )
            stmt = stmt.where(
                or_(
                    func.lower(Book.title).like(pattern),
                    func.lower(func.coalesce(Book.description, "")).like(pattern),
                    Book.id.in_(chapter_subq),
                )
            )
        if board_id is not None:
            stmt = stmt.where(Book.board_id == board_id)
        if class_id is not None:
            stmt = stmt.where(Book.class_id == class_id)
        if subject_id is not None:
            stmt = stmt.where(Book.subject_id == subject_id)
        if academic_session_id is not None:
            stmt = stmt.where(Book.academic_session_id == academic_session_id)
        if language is not None:
            stmt = stmt.where(Book.language == language)
        if status is not None:
            stmt = stmt.where(Book.status == status)
        elif statuses:
            stmt = stmt.where(Book.status.in_(statuses))

        count_stmt = select(func.count()).select_from(stmt.subquery())
        total = self.db.scalar(count_stmt) or 0

        items_stmt = (
            stmt.options(*self._book_options())
            .order_by(Book.created_at.desc())
            .limit(page_size)
            .offset((page - 1) * page_size)
        )
        items = list(self.db.scalars(items_stmt).unique().all())
        return items, int(total)

    def save_book(self, book: Book) -> Book:
        self.db.add(book)
        self.db.flush()
        return book

    def delete_book(self, book: Book) -> None:
        self.db.delete(book)
        self.db.flush()

    # --- Chapters ---
    def get_chapter(self, chapter_id: uuid.UUID) -> Chapter | None:
        stmt = (
            select(Chapter)
            .options(joinedload(Chapter.book), joinedload(Chapter.learning_materials))
            .where(Chapter.id == chapter_id)
        )
        return self.db.scalar(stmt)

    def list_chapters(
        self,
        *,
        book_id: uuid.UUID | None = None,
        search: str | None = None,
        active_only: bool = False,
        published_books_only: bool = False,
    ) -> list[Chapter]:
        stmt = (
            select(Chapter)
            .options(joinedload(Chapter.book), joinedload(Chapter.learning_materials))
            .join(Book, Chapter.book_id == Book.id)
            .order_by(Chapter.display_order.asc(), Chapter.created_at.asc())
        )
        if book_id is not None:
            stmt = stmt.where(Chapter.book_id == book_id)
        if search:
            pattern = f"%{search.strip().lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(Chapter.title).like(pattern),
                    func.lower(Chapter.chapter_number).like(pattern),
                )
            )
        if active_only:
            stmt = stmt.where(Chapter.is_active.is_(True))
        if published_books_only:
            stmt = stmt.where(Book.status == ContentStatus.PUBLISHED)
        return list(self.db.scalars(stmt).unique().all())

    def count_chapter_materials(self, chapter_id: uuid.UUID) -> int:
        return (
            self.db.scalar(
                select(func.count(LearningMaterial.id)).where(
                    LearningMaterial.chapter_id == chapter_id
                )
            )
            or 0
        )

    def save_chapter(self, chapter: Chapter) -> Chapter:
        self.db.add(chapter)
        self.db.flush()
        return chapter

    def delete_chapter(self, chapter: Chapter) -> None:
        self.db.delete(chapter)
        self.db.flush()

    # --- Learning Materials ---
    def _material_options(self) -> list[Any]:
        return [
            joinedload(LearningMaterial.board),
            joinedload(LearningMaterial.academic_class),
            joinedload(LearningMaterial.subject),
            joinedload(LearningMaterial.chapter),
            joinedload(LearningMaterial.academic_session),
            joinedload(LearningMaterial.uploader),
        ]

    def get_learning_material(self, material_id: uuid.UUID) -> LearningMaterial | None:
        stmt = (
            select(LearningMaterial)
            .options(*self._material_options())
            .where(LearningMaterial.id == material_id)
        )
        return self.db.scalar(stmt)

    def list_learning_materials(
        self,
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
        status: ContentStatus | None = None,
        statuses: list[ContentStatus] | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[LearningMaterial], int]:
        stmt = select(LearningMaterial)
        if book_id is not None:
            stmt = stmt.join(Chapter, LearningMaterial.chapter_id == Chapter.id).where(
                Chapter.book_id == book_id
            )
        if search:
            pattern = f"%{search.strip().lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(LearningMaterial.title).like(pattern),
                    func.lower(func.coalesce(LearningMaterial.description, "")).like(pattern),
                )
            )
        if board_id is not None:
            stmt = stmt.where(LearningMaterial.board_id == board_id)
        if class_id is not None:
            stmt = stmt.where(LearningMaterial.class_id == class_id)
        if subject_id is not None:
            stmt = stmt.where(LearningMaterial.subject_id == subject_id)
        if chapter_id is not None:
            stmt = stmt.where(LearningMaterial.chapter_id == chapter_id)
        if academic_session_id is not None:
            stmt = stmt.where(LearningMaterial.academic_session_id == academic_session_id)
        if material_type is not None:
            stmt = stmt.where(LearningMaterial.material_type == material_type)
        if language is not None:
            stmt = stmt.where(LearningMaterial.language == language)
        if status is not None:
            stmt = stmt.where(LearningMaterial.status == status)
        elif statuses:
            stmt = stmt.where(LearningMaterial.status.in_(statuses))

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items_stmt = (
            stmt.options(*self._material_options())
            .order_by(LearningMaterial.created_at.desc())
            .limit(page_size)
            .offset((page - 1) * page_size)
        )
        return list(self.db.scalars(items_stmt).unique().all()), int(total)

    def save_learning_material(self, item: LearningMaterial) -> LearningMaterial:
        self.db.add(item)
        self.db.flush()
        return item

    def delete_learning_material(self, item: LearningMaterial) -> None:
        self.db.delete(item)
        self.db.flush()

    # --- Past Papers ---
    def _past_paper_options(self) -> list[Any]:
        return [
            joinedload(PastPaper.board),
            joinedload(PastPaper.academic_class),
            joinedload(PastPaper.subject),
            joinedload(PastPaper.uploader),
        ]

    def get_past_paper(self, paper_id: uuid.UUID) -> PastPaper | None:
        stmt = (
            select(PastPaper)
            .options(*self._past_paper_options())
            .where(PastPaper.id == paper_id)
        )
        return self.db.scalar(stmt)

    def list_past_papers(
        self,
        *,
        search: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        exam_year: int | None = None,
        exam_type: ExamType | None = None,
        paper_type: PaperType | None = None,
        language: ContentLanguage | None = None,
        status: ContentStatus | None = None,
        statuses: list[ContentStatus] | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[PastPaper], int]:
        stmt = select(PastPaper)
        if search:
            pattern = f"%{search.strip().lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(PastPaper.title).like(pattern),
                    func.lower(func.coalesce(PastPaper.session, "")).like(pattern),
                )
            )
        if board_id is not None:
            stmt = stmt.where(PastPaper.board_id == board_id)
        if class_id is not None:
            stmt = stmt.where(PastPaper.class_id == class_id)
        if subject_id is not None:
            stmt = stmt.where(PastPaper.subject_id == subject_id)
        if exam_year is not None:
            stmt = stmt.where(PastPaper.exam_year == exam_year)
        if exam_type is not None:
            stmt = stmt.where(PastPaper.exam_type == exam_type)
        if paper_type is not None:
            stmt = stmt.where(PastPaper.paper_type == paper_type)
        if language is not None:
            stmt = stmt.where(PastPaper.language == language)
        if status is not None:
            stmt = stmt.where(PastPaper.status == status)
        elif statuses:
            stmt = stmt.where(PastPaper.status.in_(statuses))

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items_stmt = (
            stmt.options(*self._past_paper_options())
            .order_by(PastPaper.exam_year.desc(), PastPaper.created_at.desc())
            .limit(page_size)
            .offset((page - 1) * page_size)
        )
        return list(self.db.scalars(items_stmt).unique().all()), int(total)

    def save_past_paper(self, item: PastPaper) -> PastPaper:
        self.db.add(item)
        self.db.flush()
        return item

    def delete_past_paper(self, item: PastPaper) -> None:
        self.db.delete(item)
        self.db.flush()

    # --- Model Papers ---
    def _model_paper_options(self) -> list[Any]:
        return [
            joinedload(ModelPaper.board),
            joinedload(ModelPaper.academic_class),
            joinedload(ModelPaper.subject),
            joinedload(ModelPaper.academic_session),
            joinedload(ModelPaper.uploader),
        ]

    def get_model_paper(self, paper_id: uuid.UUID) -> ModelPaper | None:
        stmt = (
            select(ModelPaper)
            .options(*self._model_paper_options())
            .where(ModelPaper.id == paper_id)
        )
        return self.db.scalar(stmt)

    def list_model_papers(
        self,
        *,
        search: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        paper_type: PaperType | None = None,
        language: ContentLanguage | None = None,
        status: ContentStatus | None = None,
        statuses: list[ContentStatus] | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[ModelPaper], int]:
        stmt = select(ModelPaper)
        if search:
            pattern = f"%{search.strip().lower()}%"
            stmt = stmt.where(func.lower(ModelPaper.title).like(pattern))
        if board_id is not None:
            stmt = stmt.where(ModelPaper.board_id == board_id)
        if class_id is not None:
            stmt = stmt.where(ModelPaper.class_id == class_id)
        if subject_id is not None:
            stmt = stmt.where(ModelPaper.subject_id == subject_id)
        if academic_session_id is not None:
            stmt = stmt.where(ModelPaper.academic_session_id == academic_session_id)
        if paper_type is not None:
            stmt = stmt.where(ModelPaper.paper_type == paper_type)
        if language is not None:
            stmt = stmt.where(ModelPaper.language == language)
        if status is not None:
            stmt = stmt.where(ModelPaper.status == status)
        elif statuses:
            stmt = stmt.where(ModelPaper.status.in_(statuses))

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items_stmt = (
            stmt.options(*self._model_paper_options())
            .order_by(ModelPaper.created_at.desc())
            .limit(page_size)
            .offset((page - 1) * page_size)
        )
        return list(self.db.scalars(items_stmt).unique().all()), int(total)

    def save_model_paper(self, item: ModelPaper) -> ModelPaper:
        self.db.add(item)
        self.db.flush()
        return item

    def delete_model_paper(self, item: ModelPaper) -> None:
        self.db.delete(item)
        self.db.flush()

    # --- Pairing Schemes ---
    def _pairing_scheme_options(self) -> list[Any]:
        return [
            joinedload(PairingScheme.board),
            joinedload(PairingScheme.academic_class),
            joinedload(PairingScheme.subject),
            joinedload(PairingScheme.academic_session),
            joinedload(PairingScheme.uploader),
        ]

    def get_pairing_scheme(self, scheme_id: uuid.UUID) -> PairingScheme | None:
        stmt = (
            select(PairingScheme)
            .options(*self._pairing_scheme_options())
            .where(PairingScheme.id == scheme_id)
        )
        return self.db.scalar(stmt)

    def list_pairing_schemes(
        self,
        *,
        search: str | None = None,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        academic_session_id: uuid.UUID | None = None,
        scheme_year: int | None = None,
        language: ContentLanguage | None = None,
        status: ContentStatus | None = None,
        statuses: list[ContentStatus] | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[PairingScheme], int]:
        stmt = select(PairingScheme)
        if search:
            pattern = f"%{search.strip().lower()}%"
            stmt = stmt.where(
                or_(
                    func.lower(PairingScheme.title).like(pattern),
                    func.lower(func.coalesce(PairingScheme.description, "")).like(pattern),
                )
            )
        if board_id is not None:
            stmt = stmt.where(PairingScheme.board_id == board_id)
        if class_id is not None:
            stmt = stmt.where(PairingScheme.class_id == class_id)
        if subject_id is not None:
            stmt = stmt.where(PairingScheme.subject_id == subject_id)
        if academic_session_id is not None:
            stmt = stmt.where(PairingScheme.academic_session_id == academic_session_id)
        if scheme_year is not None:
            stmt = stmt.where(PairingScheme.scheme_year == scheme_year)
        if language is not None:
            stmt = stmt.where(PairingScheme.language == language)
        if status is not None:
            stmt = stmt.where(PairingScheme.status == status)
        elif statuses:
            stmt = stmt.where(PairingScheme.status.in_(statuses))

        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items_stmt = (
            stmt.options(*self._pairing_scheme_options())
            .order_by(PairingScheme.scheme_year.desc(), PairingScheme.created_at.desc())
            .limit(page_size)
            .offset((page - 1) * page_size)
        )
        return list(self.db.scalars(items_stmt).unique().all()), int(total)

    def save_pairing_scheme(self, item: PairingScheme) -> PairingScheme:
        self.db.add(item)
        self.db.flush()
        return item

    def delete_pairing_scheme(self, item: PairingScheme) -> None:
        self.db.delete(item)
        self.db.flush()

    # --- Bookmarks ---
    def list_student_bookmarks(self, student_profile_id: uuid.UUID) -> list[StudentBookmark]:
        stmt = (
            select(StudentBookmark)
            .where(StudentBookmark.student_id == student_profile_id)
            .order_by(StudentBookmark.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def get_bookmark_map(
        self, student_profile_id: uuid.UUID, resource_type: ResourceType | None = None
    ) -> dict[tuple[ResourceType, uuid.UUID], uuid.UUID]:
        stmt = select(StudentBookmark).where(StudentBookmark.student_id == student_profile_id)
        if resource_type is not None:
            stmt = stmt.where(StudentBookmark.resource_type == resource_type)
        rows = self.db.scalars(stmt).all()
        return {(row.resource_type, row.resource_id): row.id for row in rows}

    def get_bookmark(
        self,
        *,
        student_profile_id: uuid.UUID,
        resource_type: ResourceType,
        resource_id: uuid.UUID,
    ) -> StudentBookmark | None:
        stmt = select(StudentBookmark).where(
            StudentBookmark.student_id == student_profile_id,
            StudentBookmark.resource_type == resource_type,
            StudentBookmark.resource_id == resource_id,
        )
        return self.db.scalar(stmt)

    def get_bookmark_by_id(self, bookmark_id: uuid.UUID) -> StudentBookmark | None:
        return self.db.get(StudentBookmark, bookmark_id)

    def create_bookmark(
        self,
        *,
        student_profile_id: uuid.UUID,
        resource_type: ResourceType,
        resource_id: uuid.UUID,
    ) -> StudentBookmark:
        bm = StudentBookmark(
            student_id=student_profile_id,
            resource_type=resource_type,
            resource_id=resource_id,
        )
        self.db.add(bm)
        self.db.flush()
        return bm

    def delete_bookmark(self, bm: StudentBookmark) -> None:
        self.db.delete(bm)
        self.db.flush()

    # --- Aggregations for Statistics & Library Subject Cards ---
    def count_by_status(self, model_cls: type[Any]) -> dict[ContentStatus, int]:
        stmt = select(model_cls.status, func.count(model_cls.id)).group_by(model_cls.status)
        return {row[0]: int(row[1]) for row in self.db.execute(stmt).all()}

    def count_chapters_total(self) -> int:
        return int(self.db.scalar(select(func.count(Chapter.id))) or 0)

    def count_published_for_subject(
        self,
        model_cls: type[Any],
        *,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_ids: list[uuid.UUID],
    ) -> dict[uuid.UUID, int]:
        if not subject_ids:
            return {}
        stmt = (
            select(model_cls.subject_id, func.count(model_cls.id))
            .where(
                model_cls.board_id == board_id,
                model_cls.class_id == class_id,
                model_cls.subject_id.in_(subject_ids),
                model_cls.status == ContentStatus.PUBLISHED,
            )
            .group_by(model_cls.subject_id)
        )
        return {row[0]: int(row[1]) for row in self.db.execute(stmt).all()}

    def distribution_by_class(self) -> list[tuple[AcademicClass, int, int]]:
        classes = list(
            self.db.scalars(select(AcademicClass).order_by(AcademicClass.grade_number.asc())).all()
        )
        models = (Book, LearningMaterial, PastPaper, ModelPaper, PairingScheme)
        totals: dict[uuid.UUID, int] = {}
        published: dict[uuid.UUID, int] = {}
        for model_cls in models:
            rows = self.db.execute(
                select(model_cls.class_id, model_cls.status, func.count(model_cls.id)).group_by(
                    model_cls.class_id, model_cls.status
                )
            ).all()
            for cid, st, cnt in rows:
                totals[cid] = totals.get(cid, 0) + int(cnt)
                if st == ContentStatus.PUBLISHED:
                    published[cid] = published.get(cid, 0) + int(cnt)
        return [(cls, totals.get(cls.id, 0), published.get(cls.id, 0)) for cls in classes]

    def distribution_by_subject(self) -> list[tuple[Subject, int, int]]:
        subjects = list(self.db.scalars(select(Subject).order_by(Subject.name.asc())).all())
        models = (Book, LearningMaterial, PastPaper, ModelPaper, PairingScheme)
        totals: dict[uuid.UUID, int] = {}
        published: dict[uuid.UUID, int] = {}
        for model_cls in models:
            rows = self.db.execute(
                select(model_cls.subject_id, model_cls.status, func.count(model_cls.id)).group_by(
                    model_cls.subject_id, model_cls.status
                )
            ).all()
            for sid, st, cnt in rows:
                totals[sid] = totals.get(sid, 0) + int(cnt)
                if st == ContentStatus.PUBLISHED:
                    published[sid] = published.get(sid, 0) + int(cnt)
        # Return subjects that have content first, sorted by total desc
        result = [
            (subj, totals.get(subj.id, 0), published.get(subj.id, 0))
            for subj in subjects
            if totals.get(subj.id, 0) > 0
        ]
        result.sort(key=lambda item: (-item[1], item[0].name))
        return result
