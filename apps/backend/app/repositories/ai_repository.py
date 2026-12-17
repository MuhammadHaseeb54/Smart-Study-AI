from __future__ import annotations

from datetime import datetime
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.ai_tutor import (
    AiConversation,
    AiIndexedResource,
    AiMessage,
    AiMessageFeedback,
    DocumentChunk,
    DocumentProcessingJob,
    DocumentProcessingStatus,
)
from app.models.content import Book, Chapter, ContentStatus, LearningMaterial
from app.models.student import StudentProfile, StudentSubject


class AiRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # -------------------------------------------------------------------------
    # Student Profile & Published Resource Helpers
    # -------------------------------------------------------------------------
    def get_student_profile_by_user_id(self, user_id: uuid.UUID) -> StudentProfile | None:
        stmt = (
            select(StudentProfile)
            .options(
                joinedload(StudentProfile.user),
                joinedload(StudentProfile.board),
                joinedload(StudentProfile.academic_class),
                joinedload(StudentProfile.academic_session),
                selectinload(StudentProfile.student_subjects).joinedload(StudentSubject.subject),
            )
            .where(StudentProfile.user_id == user_id)
        )
        return self.db.scalar(stmt)

    def get_book_with_chapters(self, book_id: uuid.UUID) -> Book | None:
        stmt = (
            select(Book)
            .options(
                joinedload(Book.board),
                joinedload(Book.academic_class),
                joinedload(Book.subject),
                joinedload(Book.academic_session),
                selectinload(Book.chapters),
            )
            .where(Book.id == book_id)
        )
        return self.db.scalar(stmt)

    def get_material_with_relations(self, material_id: uuid.UUID) -> LearningMaterial | None:
        stmt = (
            select(LearningMaterial)
            .options(
                joinedload(LearningMaterial.board),
                joinedload(LearningMaterial.academic_class),
                joinedload(LearningMaterial.subject),
                joinedload(LearningMaterial.academic_session),
                joinedload(LearningMaterial.chapter),
            )
            .where(LearningMaterial.id == material_id)
        )
        return self.db.scalar(stmt)

    def get_chapter_with_book(self, chapter_id: uuid.UUID) -> Chapter | None:
        stmt = (
            select(Chapter)
            .options(joinedload(Chapter.book).joinedload(Book.subject))
            .where(Chapter.id == chapter_id)
        )
        return self.db.scalar(stmt)

    def list_indexable_books(self) -> list[Book]:
        stmt = (
            select(Book)
            .options(
                joinedload(Book.board),
                joinedload(Book.academic_class),
                joinedload(Book.subject),
                joinedload(Book.academic_session),
            )
            .order_by(Book.updated_at.desc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def list_indexable_materials(self) -> list[LearningMaterial]:
        stmt = (
            select(LearningMaterial)
            .options(
                joinedload(LearningMaterial.board),
                joinedload(LearningMaterial.academic_class),
                joinedload(LearningMaterial.subject),
                joinedload(LearningMaterial.academic_session),
            )
            .order_by(LearningMaterial.updated_at.desc())
        )
        return list(self.db.scalars(stmt).unique().all())

    # -------------------------------------------------------------------------
    # AI Indexed Resources & Processing Jobs
    # -------------------------------------------------------------------------
    def get_indexed_resource(
        self, resource_type: str, resource_id: uuid.UUID
    ) -> AiIndexedResource | None:
        stmt = (
            select(AiIndexedResource)
            .options(selectinload(AiIndexedResource.jobs))
            .where(
                AiIndexedResource.resource_type == resource_type,
                AiIndexedResource.resource_id == resource_id,
            )
            .execution_options(populate_existing=True)
        )
        return self.db.scalar(stmt)

    def get_indexed_resource_by_resource_id(
        self, resource_id: uuid.UUID, resource_type: str | None = None
    ) -> AiIndexedResource | None:
        stmt = (
            select(AiIndexedResource)
            .options(selectinload(AiIndexedResource.jobs))
            .where(AiIndexedResource.resource_id == resource_id)
        )
        if resource_type:
            stmt = stmt.where(AiIndexedResource.resource_type == resource_type)
        return self.db.scalar(stmt)

    def list_indexed_resources(self) -> list[AiIndexedResource]:
        stmt = select(AiIndexedResource).options(selectinload(AiIndexedResource.jobs))
        return list(self.db.scalars(stmt).unique().all())

    def get_job_by_id(self, job_id: uuid.UUID) -> DocumentProcessingJob | None:
        return self.db.get(DocumentProcessingJob, job_id)

    def list_active_chunks_for_resource(
        self, indexed_resource_id: uuid.UUID
    ) -> list[DocumentChunk]:
        stmt = (
            select(DocumentChunk)
            .options(joinedload(DocumentChunk.chapter))
            .where(
                DocumentChunk.indexed_resource_id == indexed_resource_id,
                DocumentChunk.is_active.is_(True),
            )
            .order_by(DocumentChunk.chunk_index.asc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def deactivate_old_chunks(
        self, indexed_resource_id: uuid.UUID, *, keep_version: int
    ) -> None:
        old_chunks = list(
            self.db.scalars(
                select(DocumentChunk).where(
                    DocumentChunk.indexed_resource_id == indexed_resource_id,
                    DocumentChunk.document_version != keep_version,
                )
            ).all()
        )
        for chunk in old_chunks:
            self.db.delete(chunk)
        self.db.flush()

    def count_active_chunks_for_student(
        self,
        *,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_ids: list[uuid.UUID],
        academic_session_id: uuid.UUID | None,
    ) -> tuple[int, int]:
        """Return (distinct indexed resource count, active chunk count) for student's live published scope."""
        if not subject_ids:
            return 0, 0
        chunks = self.query_candidate_chunks(
            board_id=board_id,
            class_id=class_id,
            subject_ids=subject_ids,
            academic_session_id=academic_session_id,
        )
        distinct_docs = {c.document_id for c in chunks}
        return len(distinct_docs), len(chunks)

    def query_candidate_chunks(
        self,
        *,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_ids: list[uuid.UUID],
        academic_session_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        resource_types: list[str] | None = None,
    ) -> list[DocumentChunk]:
        """Fetch active chunks strictly scoped to board/class/subject + LIVE published & ai_enabled resources."""
        if not subject_ids:
            return []

        allowed_subjects = [subject_id] if (subject_id and subject_id in subject_ids) else subject_ids
        stmt = (
            select(DocumentChunk)
            .join(AiIndexedResource, DocumentChunk.indexed_resource_id == AiIndexedResource.id)
            .options(
                joinedload(DocumentChunk.book),
                joinedload(DocumentChunk.chapter),
                joinedload(DocumentChunk.subject),
            )
            .where(
                DocumentChunk.is_active.is_(True),
                AiIndexedResource.ai_enabled.is_(True),
                AiIndexedResource.processing_status.in_(
                    [DocumentProcessingStatus.INDEXED, DocumentProcessingStatus.NEEDS_REVIEW]
                ),
                DocumentChunk.board_id == board_id,
                DocumentChunk.class_id == class_id,
                DocumentChunk.subject_id.in_(allowed_subjects),
            )
        )
        if chapter_id is not None:
            stmt = stmt.where(DocumentChunk.chapter_id == chapter_id)
        if resource_types:
            stmt = stmt.where(DocumentChunk.resource_type.in_(resource_types))
        if academic_session_id is not None:
            # Match student's academic session OR session-agnostic published resources
            stmt = stmt.where(
                (DocumentChunk.academic_session_id == academic_session_id)
                | (DocumentChunk.academic_session_id.is_(None))
            )

        candidates = list(self.db.scalars(stmt).unique().all())
        if not candidates:
            return []

        # Live retrieval-time publication verification against Phase 2 tables!
        book_ids = {c.document_id for c in candidates if c.resource_type == "book"}
        mat_ids = {c.document_id for c in candidates if c.resource_type == "learning_material"}

        published_books: set[uuid.UUID] = set()
        if book_ids:
            published_books = set(
                self.db.scalars(
                    select(Book.id).where(
                        Book.id.in_(book_ids), Book.status == ContentStatus.PUBLISHED
                    )
                ).all()
            )

        published_mats: set[uuid.UUID] = set()
        if mat_ids:
            published_mats = set(
                self.db.scalars(
                    select(LearningMaterial.id).where(
                        LearningMaterial.id.in_(mat_ids),
                        LearningMaterial.status == ContentStatus.PUBLISHED,
                    )
                ).all()
            )

        verified: list[DocumentChunk] = []
        for chunk in candidates:
            if chunk.resource_type == "book" and chunk.document_id in published_books:
                verified.append(chunk)
            elif (
                chunk.resource_type == "learning_material"
                and chunk.document_id in published_mats
            ):
                verified.append(chunk)

        return verified

    def get_material_titles_map(self, material_ids: list[uuid.UUID]) -> dict[uuid.UUID, str]:
        if not material_ids:
            return {}
        rows = self.db.execute(
            select(LearningMaterial.id, LearningMaterial.title).where(
                LearningMaterial.id.in_(material_ids)
            )
        ).all()
        return {row[0]: str(row[1]) for row in rows}

    # -------------------------------------------------------------------------
    # Conversations, Messages & Feedback (Strictly Student-Scoped)
    # -------------------------------------------------------------------------
    def list_conversations(
        self, student_id: uuid.UUID, *, limit: int = 50
    ) -> list[AiConversation]:
        stmt = (
            select(AiConversation)
            .options(
                joinedload(AiConversation.subject),
                joinedload(AiConversation.chapter),
                selectinload(AiConversation.messages),
            )
            .where(AiConversation.student_id == student_id)
            .order_by(AiConversation.last_message_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique().all())

    def get_conversation_by_id(
        self, student_id: uuid.UUID, conversation_id: uuid.UUID
    ) -> AiConversation | None:
        stmt = (
            select(AiConversation)
            .options(
                joinedload(AiConversation.subject),
                joinedload(AiConversation.chapter),
                selectinload(AiConversation.messages).selectinload(AiMessage.sources),
                selectinload(AiConversation.messages).selectinload(AiMessage.feedback_entries),
            )
            .where(
                AiConversation.id == conversation_id,
                AiConversation.student_id == student_id,
            )
            .execution_options(populate_existing=True)
        )
        return self.db.scalars(stmt).unique().first()

    def get_message_for_student(
        self, student_id: uuid.UUID, message_id: uuid.UUID
    ) -> AiMessage | None:
        stmt = (
            select(AiMessage)
            .join(AiConversation, AiMessage.conversation_id == AiConversation.id)
            .options(selectinload(AiMessage.feedback_entries))
            .where(
                AiMessage.id == message_id,
                AiConversation.student_id == student_id,
            )
        )
        return self.db.scalars(stmt).unique().first()

    def get_feedback_for_message(
        self, student_id: uuid.UUID, message_id: uuid.UUID
    ) -> AiMessageFeedback | None:
        stmt = select(AiMessageFeedback).where(
            AiMessageFeedback.student_id == student_id,
            AiMessageFeedback.message_id == message_id,
        )
        return self.db.scalar(stmt)

    def get_aggregated_feedback_counts(self) -> dict[str, int]:
        rows = self.db.execute(
            select(AiMessageFeedback.feedback_type, func.count(AiMessageFeedback.id)).group_by(
                AiMessageFeedback.feedback_type
            )
        ).all()
        return {row[0].value: int(row[1]) for row in rows}

    def get_last_indexing_timestamp(self) -> datetime | None:
        return self.db.scalar(select(func.max(AiIndexedResource.last_indexed_at)))
