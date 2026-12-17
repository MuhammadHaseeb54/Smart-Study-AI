from __future__ import annotations

import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.paper_extractor import compute_question_content_hash
from app.ai.topic_mapper import QuestionTopicMapper
from app.core.security import utc_now
from app.models.assessment import (
    DifficultyLevel,
    Question,
    QuestionOption,
    QuestionSource,
    QuestionSourceType,
    QuestionType,
    Topic,
    VerificationStatus,
)
from app.models.content import ContentAuditLog
from app.models.student import StudentProfile
from app.models.user import User
from app.repositories.assessment_repository import AssessmentRepository
from app.schemas.assessment import (
    PaginatedQuestionsAdminResponse,
    PaginatedQuestionsStudentResponse,
    QuestionAdminResponse,
    QuestionCreateRequest,
    QuestionOptionAdminResponse,
    QuestionOptionPublicResponse,
    QuestionSourceAttachRequest,
    QuestionSourceResponse,
    QuestionStudentResponse,
    QuestionUpdateRequest,
    QuestionVerifyRequest,
    TopicCreateRequest,
    TopicResponse,
    TopicUpdateRequest,
)


def serialize_topic(topic: Topic) -> TopicResponse:
    ch_title = (
        f"Chapter {topic.chapter.chapter_number}: {topic.chapter.title}"
        if topic.chapter
        else None
    )
    return TopicResponse(
        id=topic.id,
        subject_id=topic.subject_id,
        subject_name=topic.subject.name if topic.subject else None,
        chapter_id=topic.chapter_id,
        chapter_title=ch_title,
        topic_name=topic.topic_name,
        description=topic.description,
        display_order=topic.display_order,
        is_active=topic.is_active,
        created_at=topic.created_at,
        updated_at=topic.updated_at,
    )


def serialize_question_admin(q: Question) -> QuestionAdminResponse:
    return QuestionAdminResponse(
        id=q.id,
        board_id=q.board_id,
        board_name=q.board.name if q.board else "",
        class_id=q.class_id,
        class_name=q.academic_class.name if q.academic_class else "",
        subject_id=q.subject_id,
        subject_name=q.subject.name if q.subject else "",
        chapter_id=q.chapter_id,
        chapter_title=(
            f"Chapter {q.chapter.chapter_number}: {q.chapter.title}" if q.chapter else None
        ),
        topic_id=q.topic_id,
        topic_name=q.topic.topic_name if q.topic else None,
        suggested_chapter_id=q.suggested_chapter_id,
        suggested_chapter_title=(
            f"Chapter {q.suggested_chapter.chapter_number}: {q.suggested_chapter.title}"
            if q.suggested_chapter
            else None
        ),
        suggested_topic_id=q.suggested_topic_id,
        suggested_topic_name=q.suggested_topic.topic_name if q.suggested_topic else None,
        mapping_confidence=q.mapping_confidence,
        mapping_method=q.mapping_method,
        question_text=q.question_text,
        question_type=q.question_type,
        difficulty_level=q.difficulty_level,
        marks=q.marks,
        language=q.language,
        explanation=q.explanation,
        correct_answer=q.correct_answer,
        has_diagram=q.has_diagram,
        diagram_note=q.diagram_note,
        source_type=q.source_type,
        source_paper_id=q.source_paper_id,
        source_year=q.source_year,
        source_page=q.source_page,
        source_section=q.source_section,
        source_question_number=q.source_question_number,
        source_book_id=q.source_book_id,
        verification_status=q.verification_status,
        is_active=q.is_active,
        options=[
            QuestionOptionAdminResponse(
                id=opt.id,
                option_text=opt.option_text,
                option_label=opt.option_label,
                display_order=opt.display_order,
                is_correct=opt.is_correct,
            )
            for opt in sorted(q.options, key=lambda o: o.display_order)
        ],
        sources=[
            QuestionSourceResponse(
                id=src.id,
                past_paper_id=src.past_paper_id,
                past_paper_title=src.past_paper.title if src.past_paper else None,
                exam_year=src.exam_year or (src.past_paper.exam_year if src.past_paper else None),
                source_question_number=src.source_question_number,
                source_page=src.source_page,
                source_section=src.source_section,
                marks=src.marks,
            )
            for src in q.sources
        ],
        created_at=q.created_at,
        updated_at=q.updated_at,
    )


def serialize_question_student(q: Question) -> QuestionStudentResponse:
    """Strictly omits is_correct, correct_answer, and explanation before attempt submission."""
    return QuestionStudentResponse(
        id=q.id,
        subject_id=q.subject_id,
        subject_name=q.subject.name if q.subject else "",
        chapter_id=q.chapter_id,
        chapter_title=(
            f"Chapter {q.chapter.chapter_number}: {q.chapter.title}" if q.chapter else None
        ),
        topic_id=q.topic_id,
        topic_name=q.topic.topic_name if q.topic else None,
        question_text=q.question_text,
        question_type=q.question_type,
        difficulty_level=q.difficulty_level,
        marks=q.marks,
        language=q.language,
        has_diagram=q.has_diagram,
        diagram_note=q.diagram_note,
        source_type=q.source_type,
        source_year=q.source_year,
        source_page=q.source_page,
        options=[
            QuestionOptionPublicResponse(
                id=opt.id,
                option_text=opt.option_text,
                option_label=opt.option_label,
                display_order=opt.display_order,
            )
            for opt in sorted(q.options, key=lambda o: o.display_order)
        ],
        sources=[
            QuestionSourceResponse(
                id=src.id,
                past_paper_id=src.past_paper_id,
                past_paper_title=src.past_paper.title if src.past_paper else None,
                exam_year=src.exam_year or (src.past_paper.exam_year if src.past_paper else None),
                source_question_number=src.source_question_number,
                source_page=src.source_page,
                source_section=src.source_section,
                marks=src.marks,
            )
            for src in q.sources
        ],
    )


class QuestionBankService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AssessmentRepository(db)

    # ------------------------------------------------------------------
    # Topics CRUD
    # ------------------------------------------------------------------

    def list_topics(
        self,
        *,
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        active_only: bool = True,
    ) -> list[TopicResponse]:
        topics = self.repo.list_topics(
            subject_id=subject_id, chapter_id=chapter_id, active_only=active_only
        )
        return [serialize_topic(t) for t in topics]

    def get_topic(self, topic_id: uuid.UUID) -> TopicResponse:
        topic = self.repo.get_topic(topic_id)
        if topic is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")
        return serialize_topic(topic)

    def create_topic(self, payload: TopicCreateRequest, actor: User) -> TopicResponse:
        chapter = self.repo.get_chapter_with_book(payload.chapter_id)
        if chapter is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chapter not found.")
        if chapter.book and chapter.book.subject_id != payload.subject_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected chapter does not belong to the specified subject.",
            )
        existing = self.repo.get_topic_by_chapter_and_name(payload.chapter_id, payload.topic_name)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A topic with this name already exists in the selected chapter.",
            )
        topic = Topic(
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            topic_name=payload.topic_name.strip(),
            description=payload.description.strip() if payload.description else None,
            display_order=payload.display_order,
        )
        self.db.add(topic)
        self.db.commit()
        loaded = self.repo.get_topic(topic.id)
        assert loaded is not None
        return serialize_topic(loaded)

    def update_topic(
        self, topic_id: uuid.UUID, payload: TopicUpdateRequest, actor: User
    ) -> TopicResponse:
        topic = self.repo.get_topic(topic_id)
        if topic is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")
        if payload.topic_name is not None:
            conflict = self.repo.get_topic_by_chapter_and_name(topic.chapter_id, payload.topic_name)
            if conflict is not None and conflict.id != topic.id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Another topic with this name already exists in the chapter.",
                )
            topic.topic_name = payload.topic_name.strip()
        if payload.description is not None:
            topic.description = payload.description.strip() or None
        if payload.display_order is not None:
            topic.display_order = payload.display_order
        if payload.is_active is not None:
            topic.is_active = payload.is_active
        self.db.commit()
        loaded = self.repo.get_topic(topic.id)
        assert loaded is not None
        return serialize_topic(loaded)

    def delete_topic(self, topic_id: uuid.UUID) -> None:
        topic = self.repo.get_topic(topic_id)
        if topic is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Topic not found.")
        self.db.delete(topic)
        self.db.commit()

    # ------------------------------------------------------------------
    # Admin Question Bank CRUD & Verification
    # ------------------------------------------------------------------

    def list_questions_admin(
        self,
        *,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        topic_id: uuid.UUID | None = None,
        question_type: QuestionType | None = None,
        difficulty_level: DifficultyLevel | None = None,
        verification_status: VerificationStatus | None = None,
        source_type: QuestionSourceType | None = None,
        source_paper_id: uuid.UUID | None = None,
        source_year: int | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedQuestionsAdminResponse:
        rows, total = self.repo.list_questions(
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            chapter_id=chapter_id,
            topic_id=topic_id,
            question_type=question_type,
            difficulty_level=difficulty_level,
            verification_status=verification_status,
            source_type=source_type,
            source_paper_id=source_paper_id,
            source_year=source_year,
            search=search,
            page=page,
            page_size=page_size,
        )
        return PaginatedQuestionsAdminResponse(
            items=[serialize_question_admin(q) for q in rows],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_question_admin(self, question_id: uuid.UUID) -> QuestionAdminResponse:
        q = self.repo.get_question(question_id)
        if q is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
        return serialize_question_admin(q)

    def create_question(self, payload: QuestionCreateRequest, actor: User) -> QuestionAdminResponse:
        source_paper = None
        if payload.source_paper_id is not None:
            source_paper = self.repo.get_past_paper_with_relations(payload.source_paper_id)
            if source_paper is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Referenced source past paper does not exist.",
                )

        self._validate_topic_chapter_consistency(payload.chapter_id, payload.topic_id)

        if payload.verification_status == VerificationStatus.VERIFIED:
            self._assert_verifiable_options(payload.question_type, payload.options)

        c_hash = compute_question_content_hash(
            payload.question_text,
            [o.option_text for o in payload.options] if payload.options else None,
        )

        # Auto-suggest chapter/topic if admin didn't supply them yet
        sug_ch_id = None
        sug_topic_id = None
        map_conf = None
        map_method = None
        if payload.chapter_id is None and payload.topic_id is None:
            sug = QuestionTopicMapper(self.db).suggest_for_batch(
                question_texts=[payload.question_text],
                board_id=payload.board_id,
                class_id=payload.class_id,
                subject_id=payload.subject_id,
            )[0]
            sug_ch_id = sug.suggested_chapter_id
            sug_topic_id = sug.suggested_topic_id
            map_conf = sug.confidence
            map_method = sug.method

        q = Question(
            board_id=payload.board_id,
            class_id=payload.class_id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            topic_id=payload.topic_id,
            suggested_chapter_id=sug_ch_id,
            suggested_topic_id=sug_topic_id,
            mapping_confidence=map_conf,
            mapping_method=map_method,
            question_text=payload.question_text.strip(),
            question_type=payload.question_type,
            difficulty_level=payload.difficulty_level,
            marks=payload.marks,
            language=payload.language,
            explanation=payload.explanation.strip() if payload.explanation else None,
            correct_answer=payload.correct_answer.strip() if payload.correct_answer else None,
            has_diagram=payload.has_diagram,
            diagram_note=payload.diagram_note.strip() if payload.diagram_note else None,
            source_type=payload.source_type,
            source_paper_id=payload.source_paper_id,
            source_year=payload.source_year or (source_paper.exam_year if source_paper else None),
            source_page=payload.source_page,
            source_section=payload.source_section,
            source_question_number=payload.source_question_number,
            source_book_id=payload.source_book_id,
            content_hash=c_hash,
            verification_status=payload.verification_status,
            is_active=True,
            created_by=actor.id,
            verified_by=actor.id if payload.verification_status == VerificationStatus.VERIFIED else None,
            verified_at=utc_now() if payload.verification_status == VerificationStatus.VERIFIED else None,
        )
        self.db.add(q)
        self.db.flush()

        for idx, opt in enumerate(payload.options):
            self.db.add(
                QuestionOption(
                    question_id=q.id,
                    option_label=opt.option_label.strip().upper(),
                    option_text=opt.option_text.strip(),
                    display_order=opt.display_order if opt.display_order else idx,
                    is_correct=opt.is_correct,
                )
            )
            if opt.is_correct and not q.correct_answer:
                q.correct_answer = opt.option_text.strip()

        if source_paper is not None:
            self.db.add(
                QuestionSource(
                    question_id=q.id,
                    past_paper_id=source_paper.id,
                    source_question_number=payload.source_question_number,
                    source_page=payload.source_page,
                    source_section=payload.source_section,
                    exam_year=payload.source_year or source_paper.exam_year,
                    marks=payload.marks,
                )
            )

        self.db.add(
            ContentAuditLog(
                resource_type="question",
                resource_id=q.id,
                action="question_created",
                actor_id=actor.id,
                details=f"Created {q.question_type.value} question ({q.verification_status.value})",
            )
        )
        self.db.commit()
        loaded = self.repo.get_question(q.id)
        assert loaded is not None
        return serialize_question_admin(loaded)

    def update_question(
        self, question_id: uuid.UUID, payload: QuestionUpdateRequest, actor: User
    ) -> QuestionAdminResponse:
        q = self.repo.get_question(question_id)
        if q is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

        new_ch = payload.chapter_id if payload.chapter_id is not None else q.chapter_id
        new_topic = payload.topic_id if payload.topic_id is not None else q.topic_id
        self._validate_topic_chapter_consistency(new_ch, new_topic)

        if payload.chapter_id is not None:
            q.chapter_id = payload.chapter_id
        if payload.topic_id is not None:
            q.topic_id = payload.topic_id
            topic_obj = self.repo.get_topic(payload.topic_id)
            if topic_obj and q.chapter_id is None:
                q.chapter_id = topic_obj.chapter_id
        if payload.question_text is not None:
            q.question_text = payload.question_text.strip()
        if payload.question_type is not None:
            q.question_type = payload.question_type
        if payload.difficulty_level is not None:
            q.difficulty_level = payload.difficulty_level
        if payload.marks is not None:
            q.marks = payload.marks
        if payload.language is not None:
            q.language = payload.language
        if payload.explanation is not None:
            q.explanation = payload.explanation.strip() or None
        if payload.correct_answer is not None:
            q.correct_answer = payload.correct_answer.strip() or None
        if payload.has_diagram is not None:
            q.has_diagram = payload.has_diagram
        if payload.diagram_note is not None:
            q.diagram_note = payload.diagram_note.strip() or None
        if payload.source_year is not None:
            q.source_year = payload.source_year
        if payload.source_page is not None:
            q.source_page = payload.source_page
        if payload.source_section is not None:
            q.source_section = payload.source_section
        if payload.source_question_number is not None:
            q.source_question_number = payload.source_question_number
        if payload.source_book_id is not None:
            q.source_book_id = payload.source_book_id
        if payload.is_active is not None:
            q.is_active = payload.is_active

        if payload.options is not None:
            if q.verification_status == VerificationStatus.VERIFIED:
                self._assert_verifiable_options(q.question_type, payload.options)
            q.options.clear()
            self.db.flush()
            for idx, opt in enumerate(payload.options):
                q.options.append(
                    QuestionOption(
                        question_id=q.id,
                        option_label=opt.option_label.strip().upper(),
                        option_text=opt.option_text.strip(),
                        display_order=opt.display_order if opt.display_order else idx,
                        is_correct=opt.is_correct,
                    )
                )
                if opt.is_correct:
                    q.correct_answer = opt.option_text.strip()

        q.content_hash = compute_question_content_hash(
            q.question_text,
            [o.option_text for o in q.options] if q.options else None,
        )
        self.db.add(
            ContentAuditLog(
                resource_type="question",
                resource_id=q.id,
                action="question_updated",
                actor_id=actor.id,
                details="Updated question metadata/content",
            )
        )
        self.db.commit()
        loaded = self.repo.get_question(q.id)
        assert loaded is not None
        return serialize_question_admin(loaded)

    def verify_question(
        self,
        question_id: uuid.UUID,
        payload: QuestionVerifyRequest | None,
        actor: User,
    ) -> QuestionAdminResponse:
        q = self.repo.get_question(question_id)
        if q is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")

        if payload is not None:
            if payload.accept_suggested_mapping:
                if q.chapter_id is None and q.suggested_chapter_id is not None:
                    q.chapter_id = q.suggested_chapter_id
                if q.topic_id is None and q.suggested_topic_id is not None:
                    q.topic_id = q.suggested_topic_id
            if payload.chapter_id is not None:
                q.chapter_id = payload.chapter_id
            if payload.topic_id is not None:
                q.topic_id = payload.topic_id
                topic_obj = self.repo.get_topic(payload.topic_id)
                if topic_obj and q.chapter_id is None:
                    q.chapter_id = topic_obj.chapter_id
            if payload.difficulty_level is not None:
                q.difficulty_level = payload.difficulty_level
            if payload.marks is not None:
                q.marks = payload.marks
            if payload.explanation is not None:
                q.explanation = payload.explanation.strip() or None
            if payload.correct_answer is not None:
                q.correct_answer = payload.correct_answer.strip() or None

        self._validate_topic_chapter_consistency(q.chapter_id, q.topic_id)

        if q.question_type == QuestionType.MCQ:
            if len(q.options) < 2:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot verify MCQ with fewer than 2 options.",
                )
            correct_opts = [o for o in q.options if o.is_correct]
            if len(correct_opts) != 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot verify MCQ unless exactly 1 option is marked as correct.",
                )
            if not q.correct_answer:
                q.correct_answer = correct_opts[0].option_text

        q.verification_status = VerificationStatus.VERIFIED
        q.is_active = True
        q.verified_by = actor.id
        q.verified_at = utc_now()
        self.db.add(
            ContentAuditLog(
                resource_type="question",
                resource_id=q.id,
                action="question_verified",
                actor_id=actor.id,
                details="Verified question for student question bank",
            )
        )
        self.db.commit()

        # Sync parent past paper job status if applicable
        if q.source_paper_id is not None:
            from app.services.past_paper_service import PastPaperProcessingService

            PastPaperProcessingService(self.db).sync_paper_verification_status(q.source_paper_id)

        loaded = self.repo.get_question(q.id)
        assert loaded is not None
        return serialize_question_admin(loaded)

    def reject_question(self, question_id: uuid.UUID, actor: User) -> QuestionAdminResponse:
        q = self.repo.get_question(question_id)
        if q is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
        q.verification_status = VerificationStatus.REJECTED
        q.is_active = False
        q.verified_by = actor.id
        q.verified_at = utc_now()
        self.db.add(
            ContentAuditLog(
                resource_type="question",
                resource_id=q.id,
                action="question_rejected",
                actor_id=actor.id,
                details="Rejected question during admin review",
            )
        )
        self.db.commit()
        if q.source_paper_id is not None:
            from app.services.past_paper_service import PastPaperProcessingService

            PastPaperProcessingService(self.db).sync_paper_verification_status(q.source_paper_id)
        loaded = self.repo.get_question(q.id)
        assert loaded is not None
        return serialize_question_admin(loaded)

    def archive_question(self, question_id: uuid.UUID, actor: User) -> QuestionAdminResponse:
        q = self.repo.get_question(question_id)
        if q is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
        q.verification_status = VerificationStatus.ARCHIVED
        q.is_active = False
        self.db.add(
            ContentAuditLog(
                resource_type="question",
                resource_id=q.id,
                action="question_archived",
                actor_id=actor.id,
                details="Archived question",
            )
        )
        self.db.commit()
        loaded = self.repo.get_question(q.id)
        assert loaded is not None
        return serialize_question_admin(loaded)

    def attach_source(
        self,
        question_id: uuid.UUID,
        payload: QuestionSourceAttachRequest,
        actor: User,
    ) -> QuestionAdminResponse:
        q = self.repo.get_question(question_id)
        if q is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
        paper = self.repo.get_past_paper_with_relations(payload.past_paper_id)
        if paper is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Past paper not found."
            )
        already = any(
            s.past_paper_id == paper.id
            and (s.source_question_number or "") == (payload.source_question_number or "")
            for s in q.sources
        )
        if already:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This past paper source reference is already linked to the question.",
            )
        self.db.add(
            QuestionSource(
                question_id=q.id,
                past_paper_id=paper.id,
                source_question_number=payload.source_question_number,
                source_page=payload.source_page,
                source_section=payload.source_section,
                exam_year=payload.exam_year or paper.exam_year,
                marks=payload.marks,
            )
        )
        if q.source_paper_id is None:
            q.source_paper_id = paper.id
            q.source_year = payload.exam_year or paper.exam_year
            q.source_type = QuestionSourceType.PAST_PAPER
        self.db.commit()
        loaded = self.repo.get_question(q.id)
        assert loaded is not None
        return serialize_question_admin(loaded)

    def delete_question(self, question_id: uuid.UUID, actor: User) -> None:
        q = self.repo.get_question(question_id)
        if q is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
        self.db.add(
            ContentAuditLog(
                resource_type="question",
                resource_id=q.id,
                action="question_deleted",
                actor_id=actor.id,
                details="Deleted question from question bank",
            )
        )
        self.db.delete(q)
        self.db.commit()

    # ------------------------------------------------------------------
    # Student-Safe Verified Question Bank Access
    # ------------------------------------------------------------------

    def list_questions_student(
        self,
        *,
        profile: StudentProfile,
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        topic_id: uuid.UUID | None = None,
        question_type: QuestionType | None = None,
        difficulty_level: DifficultyLevel | None = None,
        source_year: int | None = None,
        search: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> PaginatedQuestionsStudentResponse:
        selected_subject_ids = [
            link.subject_id for link in profile.student_subjects if link.subject is not None
        ]
        if subject_id is not None and selected_subject_ids and subject_id not in selected_subject_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Subject is not in your enrolled academic profile.",
            )
        rows, total = self.repo.list_questions(
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_id=subject_id,
            subject_ids=selected_subject_ids or None,
            chapter_id=chapter_id,
            topic_id=topic_id,
            question_type=question_type,
            difficulty_level=difficulty_level,
            verification_status=VerificationStatus.VERIFIED,
            source_year=source_year,
            search=search,
            active_only=True,
            page=page,
            page_size=page_size,
        )
        return PaginatedQuestionsStudentResponse(
            items=[serialize_question_student(q) for q in rows],
            total=total,
            page=page,
            page_size=page_size,
        )

    def get_question_student(
        self, *, profile: StudentProfile, question_id: uuid.UUID
    ) -> QuestionStudentResponse:
        q = self.repo.get_question(question_id)
        selected_subject_ids = {
            link.subject_id for link in profile.student_subjects if link.subject is not None
        }
        if (
            q is None
            or q.verification_status != VerificationStatus.VERIFIED
            or not q.is_active
            or q.board_id != profile.board_id
            or q.class_id != profile.class_id
            or (selected_subject_ids and q.subject_id not in selected_subject_ids)
        ):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
        return serialize_question_student(q)

    # ------------------------------------------------------------------
    # Validation Helpers
    # ------------------------------------------------------------------

    def _validate_topic_chapter_consistency(
        self, chapter_id: uuid.UUID | None, topic_id: uuid.UUID | None
    ) -> None:
        if topic_id is not None:
            topic = self.repo.get_topic(topic_id)
            if topic is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Selected topic does not exist."
                )
            if chapter_id is not None and topic.chapter_id != chapter_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected topic does not belong to the selected chapter.",
                )

    @staticmethod
    def _assert_verifiable_options(q_type: QuestionType, options: list) -> None:
        if q_type == QuestionType.MCQ:
            if len(options) < 2:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Verified MCQ questions require at least 2 options.",
                )
            if sum(1 for o in options if o.is_correct) != 1:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Verified MCQ questions require exactly 1 correct option.",
                )
