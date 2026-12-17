from __future__ import annotations

from datetime import timedelta
import json
import random
import re
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.question_generator import RagQuestionGenerator
from app.core.config import get_settings
from app.core.security import utc_now
from app.models.academic import Subject
from app.models.assessment import (
    AttemptStatus,
    AttemptType,
    DifficultyLevel,
    Question,
    QuestionLanguage,
    QuestionOption,
    QuestionSourceType,
    QuestionType,
    Quiz,
    QuizAttempt,
    QuizAttemptQuestion,
    QuizQuestion,
    QuizStatus,
    QuizType,
    StudentAnswer,
    StudentTopicPerformance,
    VerificationStatus,
)
from app.models.content import Chapter, ContentAuditLog
from app.models.student import PreferredLanguage, StudentProfile, StudyMedium
from app.models.user import User
from app.repositories.assessment_repository import AssessmentRepository, ensure_utc
from app.schemas.assessment import (
    AnswerSaveRequest,
    AnswerSaveResponse,
    AttemptQuestionPublicResponse,
    AttemptQuestionReviewResponse,
    AttemptSectionPerformanceItem,
    AttemptSubmitRequest,
    AttemptTopicPerformanceItem,
    MockTestStartRequest,
    PracticeGenerateAiRequest,
    PracticeStartRequest,
    QuestionOptionAdminResponse,
    QuestionOptionPublicResponse,
    QuizAttemptActiveResponse,
    QuizAttemptResultResponse,
    QuizCreateRequest,
    QuizDetailResponse,
    QuizSummaryResponse,
    QuizUpdateRequest,
)
from app.services.assessment_analytics_service import AssessmentAnalyticsService
from app.services.question_bank_service import serialize_question_student
from app.services.retrieval_service import RetrievalService

OBJECTIVE_TYPES = {QuestionType.MCQ, QuestionType.TRUE_FALSE}


def serialize_quiz_summary(quiz: Quiz) -> QuizSummaryResponse:
    return QuizSummaryResponse(
        id=quiz.id,
        title=quiz.title,
        description=quiz.description,
        board_id=quiz.board_id,
        board_name=quiz.board.name if quiz.board else "",
        class_id=quiz.class_id,
        class_name=quiz.academic_class.name if quiz.academic_class else "",
        subject_id=quiz.subject_id,
        subject_name=quiz.subject.name if quiz.subject else "",
        chapter_id=quiz.chapter_id,
        chapter_title=(
            f"Chapter {quiz.chapter.chapter_number}: {quiz.chapter.title}"
            if quiz.chapter
            else None
        ),
        topic_id=quiz.topic_id,
        topic_name=quiz.topic.topic_name if quiz.topic else None,
        quiz_type=quiz.quiz_type,
        exam_type=quiz.exam_type,
        difficulty=quiz.difficulty,
        total_questions=quiz.total_questions,
        total_marks=quiz.total_marks,
        duration_minutes=quiz.duration_minutes,
        is_timed=quiz.is_timed,
        status=quiz.status,
        created_at=quiz.created_at,
    )


class QuizEngineService:
    """Manages quizzes, practice sessions, AI RAG practice generation, and timed mock exams."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AssessmentRepository(db)

    # ------------------------------------------------------------------
    # Admin Quiz CRUD & Publishing
    # ------------------------------------------------------------------

    def list_quizzes_admin(
        self,
        *,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        quiz_type: QuizType | None = None,
        status_filter: QuizStatus | None = None,
    ) -> list[QuizSummaryResponse]:
        quizzes = self.repo.list_quizzes(
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            quiz_type=quiz_type,
            status=status_filter,
        )
        return [serialize_quiz_summary(q) for q in quizzes]

    def create_quiz(self, payload: QuizCreateRequest, actor: User) -> QuizSummaryResponse:
        if payload.is_timed and not payload.duration_minutes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="duration_minutes is required when is_timed is true.",
            )

        quiz = Quiz(
            title=payload.title.strip(),
            description=payload.description.strip() if payload.description else None,
            board_id=payload.board_id,
            class_id=payload.class_id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            topic_id=payload.topic_id,
            quiz_type=payload.quiz_type,
            exam_type=payload.exam_type,
            difficulty=payload.difficulty,
            duration_minutes=payload.duration_minutes,
            is_timed=payload.is_timed,
            status=QuizStatus.DRAFT,
            created_by=actor.id,
        )
        self.db.add(quiz)
        self.db.flush()

        total_marks = 0.0
        seen_q_ids: set[uuid.UUID] = set()
        for idx, q_inp in enumerate(payload.questions):
            if q_inp.question_id in seen_q_ids:
                continue
            q_obj = self.repo.get_question(q_inp.question_id)
            if q_obj is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Question {q_inp.question_id} not found.",
                )
            if q_obj.verification_status != VerificationStatus.VERIFIED or not q_obj.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Only verified active questions can be added to a quiz.",
                )
            marks_val = float(q_inp.marks if q_inp.marks is not None else (q_obj.marks or 1.0))
            self.db.add(
                QuizQuestion(
                    quiz_id=quiz.id,
                    question_id=q_obj.id,
                    section_label=q_inp.section_label,
                    display_order=q_inp.display_order if q_inp.display_order else idx,
                    marks=marks_val,
                )
            )
            seen_q_ids.add(q_obj.id)
            total_marks += marks_val

        quiz.total_questions = len(seen_q_ids)
        quiz.total_marks = round(total_marks, 2)
        self.db.add(
            ContentAuditLog(
                resource_type="quiz",
                resource_id=quiz.id,
                action="quiz_created",
                actor_id=actor.id,
                details=f"Created quiz '{quiz.title}' with {quiz.total_questions} question(s)",
            )
        )
        self.db.commit()
        loaded = self.repo.get_quiz(quiz.id)
        assert loaded is not None
        return serialize_quiz_summary(loaded)

    def update_quiz(
        self, quiz_id: uuid.UUID, payload: QuizUpdateRequest, actor: User
    ) -> QuizSummaryResponse:
        quiz = self.repo.get_quiz(quiz_id)
        if quiz is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")

        if payload.title is not None:
            quiz.title = payload.title.strip()
        if payload.description is not None:
            quiz.description = payload.description.strip() or None
        if payload.chapter_id is not None:
            quiz.chapter_id = payload.chapter_id
        if payload.topic_id is not None:
            quiz.topic_id = payload.topic_id
        if payload.quiz_type is not None:
            quiz.quiz_type = payload.quiz_type
        if payload.exam_type is not None:
            quiz.exam_type = payload.exam_type
        if payload.difficulty is not None:
            quiz.difficulty = payload.difficulty
        if payload.duration_minutes is not None:
            quiz.duration_minutes = payload.duration_minutes
        if payload.is_timed is not None:
            quiz.is_timed = payload.is_timed
        if payload.status is not None:
            if payload.status == QuizStatus.PUBLISHED and quiz.total_questions == 0 and not payload.questions:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot publish a quiz with zero questions.",
                )
            quiz.status = payload.status

        if payload.questions is not None:
            quiz.quiz_questions.clear()
            self.db.flush()
            total_marks = 0.0
            seen_q_ids: set[uuid.UUID] = set()
            for idx, q_inp in enumerate(payload.questions):
                if q_inp.question_id in seen_q_ids:
                    continue
                q_obj = self.repo.get_question(q_inp.question_id)
                if q_obj is None or q_obj.verification_status != VerificationStatus.VERIFIED or not q_obj.is_active:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Question {q_inp.question_id} must exist and be verified.",
                    )
                marks_val = float(q_inp.marks if q_inp.marks is not None else (q_obj.marks or 1.0))
                quiz.quiz_questions.append(
                    QuizQuestion(
                        quiz_id=quiz.id,
                        question_id=q_obj.id,
                        section_label=q_inp.section_label,
                        display_order=q_inp.display_order if q_inp.display_order else idx,
                        marks=marks_val,
                    )
                )
                seen_q_ids.add(q_obj.id)
                total_marks += marks_val
            quiz.total_questions = len(seen_q_ids)
            quiz.total_marks = round(total_marks, 2)

        self.db.commit()
        loaded = self.repo.get_quiz(quiz.id)
        assert loaded is not None
        return serialize_quiz_summary(loaded)

    def publish_quiz(self, quiz_id: uuid.UUID, actor: User) -> QuizSummaryResponse:
        quiz = self.repo.get_quiz(quiz_id)
        if quiz is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")
        if not quiz.quiz_questions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot publish an empty quiz. Add at least one verified question first.",
            )
        for qq in quiz.quiz_questions:
            if qq.question.verification_status != VerificationStatus.VERIFIED or not qq.question.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="All quiz questions must be verified and active before publishing.",
                )
        quiz.status = QuizStatus.PUBLISHED
        self.db.add(
            ContentAuditLog(
                resource_type="quiz",
                resource_id=quiz.id,
                action="quiz_published",
                actor_id=actor.id,
                details=f"Published quiz '{quiz.title}'",
            )
        )
        self.db.commit()
        loaded = self.repo.get_quiz(quiz.id)
        assert loaded is not None
        return serialize_quiz_summary(loaded)

    # ------------------------------------------------------------------
    # Student Quiz & Mock Test Discovery
    # ------------------------------------------------------------------

    def list_quizzes_student(
        self,
        *,
        profile: StudentProfile,
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        quiz_type: QuizType | None = None,
    ) -> list[QuizSummaryResponse]:
        selected_subject_ids = self._assert_student_subject_scope(profile, subject_id)
        quizzes = self.repo.list_quizzes(
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_id=subject_id,
            subject_ids=selected_subject_ids or None,
            chapter_id=chapter_id,
            quiz_type=quiz_type,
            status=QuizStatus.PUBLISHED,
        )
        return [serialize_quiz_summary(q) for q in quizzes]

    def get_quiz_student(
        self, *, profile: StudentProfile, quiz_id: uuid.UUID
    ) -> QuizDetailResponse:
        quiz = self.repo.get_quiz(quiz_id)
        selected_ids = {
            link.subject_id for link in profile.student_subjects if link.subject is not None
        }
        if (
            quiz is None
            or quiz.status != QuizStatus.PUBLISHED
            or quiz.board_id != profile.board_id
            or quiz.class_id != profile.class_id
            or (selected_ids and quiz.subject_id not in selected_ids)
        ):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Quiz not found.")
        summary = serialize_quiz_summary(quiz)
        return QuizDetailResponse(
            **summary.model_dump(),
            questions=[serialize_question_student(qq.question) for qq in quiz.quiz_questions],
        )

    # ------------------------------------------------------------------
    # Practice Start, AI RAG Practice Generation & Mock Exam Start
    # ------------------------------------------------------------------

    def start_practice(
        self, *, profile: StudentProfile, payload: PracticeStartRequest
    ) -> QuizAttemptActiveResponse:
        self._assert_student_subject_scope(profile, payload.subject_id)

        if payload.quiz_id is not None:
            quiz = self.repo.get_quiz(payload.quiz_id)
            if (
                quiz is None
                or quiz.status != QuizStatus.PUBLISHED
                or quiz.board_id != profile.board_id
                or quiz.class_id != profile.class_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Published quiz not found."
                )
            entries = [
                (qq.question, qq.section_label, float(qq.marks))
                for qq in quiz.quiz_questions
                if qq.question.verification_status == VerificationStatus.VERIFIED
                and qq.question.is_active
            ]
            if not entries:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected quiz currently has no active verified questions.",
                )
            if payload.shuffle_questions:
                random.shuffle(entries)
            att_type = (
                AttemptType.MOCK_EXAM
                if quiz.quiz_type == QuizType.MOCK_EXAM
                else AttemptType.CHAPTER_QUIZ
                if quiz.quiz_type == QuizType.CHAPTER_QUIZ
                else AttemptType.TOPIC_QUIZ
                if quiz.quiz_type == QuizType.TOPIC_QUIZ
                else AttemptType.PAST_PAPER_MCQ
                if quiz.quiz_type == QuizType.PAST_PAPER_QUIZ
                else AttemptType.PRACTICE
            )
            is_timed = quiz.is_timed or payload.is_timed
            duration_min = quiz.duration_minutes or payload.duration_minutes
            return self._create_attempt(
                profile=profile,
                quiz_id=quiz.id,
                subject_id=quiz.subject_id,
                chapter_id=quiz.chapter_id,
                topic_id=quiz.topic_id,
                title=quiz.title,
                attempt_type=att_type,
                entries=entries,
                is_timed=is_timed,
                duration_minutes=duration_min,
                shuffle_options=payload.shuffle_options,
            )

        # Dynamic practice assembly from verified Question Bank
        subject = self.db.get(Subject, payload.subject_id)
        if subject is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

        q_types: list[QuestionType] | None = (
            [QuestionType.SHORT_ANSWER, QuestionType.LONG_ANSWER, QuestionType.NUMERICAL]
            if payload.mode == "subjective_practice"
            else [QuestionType.MCQ, QuestionType.TRUE_FALSE]
        )
        difficulty_filter = (
            DifficultyLevel.HARD if payload.mode == "difficult" else payload.difficulty
        )
        source_filter = (
            QuestionSourceType.PAST_PAPER if payload.mode == "past_paper_mcq" else None
        )
        question_ids_filter: list[uuid.UUID] | None = None
        if payload.mode == "previously_incorrect":
            question_ids_filter = self.repo.get_incorrect_question_ids_for_student(
                student_id=profile.id, subject_id=payload.subject_id
            )
            if not question_ids_filter:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No previously incorrect questions found for this subject yet.",
                )

        pool = self.repo.list_verified_questions_for_practice(
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            topic_id=payload.topic_id,
            question_types=q_types,
            difficulty=difficulty_filter,
            source_type=source_filter,
            question_ids=question_ids_filter,
        )

        # Enforce student's selected language / medium — and ALWAYS keep English subject in English!
        is_english_subject = "english" in subject.name.lower()
        target_lang = (
            PreferredLanguage.ENGLISH
            if is_english_subject
            else (
                payload.language
                or (
                    PreferredLanguage.URDU
                    if profile.medium == StudyMedium.URDU
                    else profile.preferred_language
                )
            )
        )
        lang_map = {
            PreferredLanguage.URDU: QuestionLanguage.URDU,
            PreferredLanguage.ROMAN_URDU: QuestionLanguage.ROMAN_URDU,
            PreferredLanguage.ENGLISH: QuestionLanguage.ENGLISH,
        }
        desired_q_lang = lang_map.get(target_lang, QuestionLanguage.ENGLISH)

        # If chapter/past-paper filter yielded no rows in the target language, gracefully widen
        # to verified questions in the same subject & exact target language so quizzes stay reliable.
        lang_matched_pool = [q for q in pool if q.language == desired_q_lang]
        if not lang_matched_pool and payload.mode != "previously_incorrect":
            broad_pool = self.repo.list_verified_questions_for_practice(
                board_id=profile.board_id,
                class_id=profile.class_id,
                subject_id=payload.subject_id,
                chapter_id=None,
                topic_id=None,
                question_types=q_types,
                difficulty=None,
                source_type=None,
                question_ids=None,
            )
            lang_matched_pool = [q for q in broad_pool if q.language == desired_q_lang]
            if not lang_matched_pool and broad_pool and desired_q_lang == QuestionLanguage.ENGLISH:
                lang_matched_pool = broad_pool

        if lang_matched_pool:
            pool = lang_matched_pool
        elif payload.language is not None and target_lang != PreferredLanguage.ENGLISH:
            pool = []

        if not pool:
            if payload.mode == "previously_incorrect":
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No previously incorrect questions found for this subject yet.",
                )
            # Seamlessly auto-generate an AI practice quiz in the requested language when indexed
            ai_payload = PracticeGenerateAiRequest(
                subject_id=payload.subject_id,
                chapter_id=payload.chapter_id,
                topic_id=payload.topic_id,
                question_type=(
                    QuestionType.SHORT_ANSWER
                    if payload.mode == "subjective_practice"
                    else QuestionType.MCQ
                ),
                difficulty=payload.difficulty or DifficultyLevel.MEDIUM,
                language=target_lang,
                question_count=max(1, min(10, payload.question_count)),
                is_timed=payload.is_timed,
                duration_minutes=payload.duration_minutes,
            )
            actor_user = self.db.get(User, profile.user_id)
            if actor_user is not None:
                return self.generate_ai_practice(
                    profile=profile,
                    actor=actor_user,
                    payload=ai_payload,
                )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No verified questions match your selected filters yet. Try using AI Quiz Practice.",
            )

        if payload.shuffle_questions or payload.mode == "random":
            random.shuffle(pool)
        selected = pool[: payload.question_count]

        entries = [
            (
                q,
                "Subjective Practice"
                if payload.mode == "subjective_practice"
                else "Objective MCQs",
                float(q.marks if q.marks is not None else (2.0 if payload.mode == "subjective_practice" else 1.0)),
            )
            for q in selected
        ]

        mode_titles = {
            "subject": f"{subject.name} Practice Quiz",
            "chapter": f"{subject.name} Chapter Practice",
            "topic": f"{subject.name} Topic Drill",
            "random": f"{subject.name} Mixed Practice",
            "difficult": f"{subject.name} Hard Questions Challenge",
            "previously_incorrect": f"{subject.name} Mistake Recovery Drill",
            "past_paper_mcq": f"{subject.name} Past Paper MCQ Drill",
            "subjective_practice": f"{subject.name} Subjective Practice",
        }
        attempt_type_map = {
            "chapter": AttemptType.CHAPTER_QUIZ,
            "topic": AttemptType.TOPIC_QUIZ,
            "past_paper_mcq": AttemptType.PAST_PAPER_MCQ,
            "subjective_practice": AttemptType.SUBJECTIVE_PRACTICE,
        }
        return self._create_attempt(
            profile=profile,
            quiz_id=None,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            topic_id=payload.topic_id,
            title=mode_titles.get(payload.mode, f"{subject.name} Practice"),
            attempt_type=attempt_type_map.get(payload.mode, AttemptType.PRACTICE),
            entries=entries,
            is_timed=payload.is_timed,
            duration_minutes=payload.duration_minutes,
            shuffle_options=payload.shuffle_options,
        )

    def generate_ai_practice(
        self,
        *,
        profile: StudentProfile,
        actor: User,
        payload: PracticeGenerateAiRequest,
    ) -> QuizAttemptActiveResponse:
        """Generates RAG-grounded AI practice questions labeled 'ai_generated' (pending admin approval)."""
        self._assert_student_subject_scope(profile, payload.subject_id)
        subject = self.db.get(Subject, payload.subject_id)
        if subject is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

        chapter = self.db.get(Chapter, payload.chapter_id) if payload.chapter_id else None
        topic = self.repo.get_topic(payload.topic_id) if payload.topic_id else None
        chapter_title = (
            f"Chapter {chapter.chapter_number}: {chapter.title}" if chapter else None
        )
        topic_name = topic.topic_name if topic else None

        query_text = " ".join(
            part for part in [subject.name, chapter_title, topic_name, "key definitions formulas concepts"] if part
        )
        retrieval = RetrievalService(self.db).retrieve(
            profile=profile,
            query=query_text,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            top_k=6,
            force_chapter_only=payload.chapter_id is not None,
        )
        hits = list(retrieval.hits)
        if not hits:
            # When generating a broad subject/chapter quiz (e.g. "key definitions formulas"),
            # directly pull verified, published, AI-enabled chunks strictly scoped to this student's
            # selected board/class/subject/chapter — NEVER falling back outside the approved textbook.
            from app.repositories.ai_repository import AiRepository
            from app.services.retrieval_service import RetrievedChunkHit

            scoped_chunks = AiRepository(self.db).query_candidate_chunks(
                board_id=profile.board_id,
                class_id=profile.class_id,
                subject_ids=[payload.subject_id],
                academic_session_id=profile.academic_session_id,
                subject_id=payload.subject_id,
                chapter_id=payload.chapter_id,
            )
            for ch in scoped_chunks[:6]:
                if ch.book_id is None:
                    continue
                res_title = ch.book.title if ch.book else subject.name
                ch_title = (
                    f"Chapter {ch.chapter.chapter_number}: {ch.chapter.title}"
                    if ch.chapter
                    else chapter_title
                )
                hits.append(
                    RetrievedChunkHit(
                        chunk=ch,
                        resource_title=res_title,
                        chapter_title=ch_title,
                        semantic_score=1.0,
                        lexical_score=1.0,
                        combined_score=1.0,
                        open_url=f"/dashboard/library/books/{ch.book_id}"
                        + (f"?page={ch.page_start}" if ch.page_start else ""),
                    )
                )

        if not hits:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No verified textbook content is available for this chapter yet. Please try another chapter or contact your administrator.",
            )

        effective_lang = (
            PreferredLanguage.ENGLISH
            if "english" in subject.name.lower()
            else payload.language
        )
        drafts = RagQuestionGenerator().generate(
            hits=hits,
            subject_name=subject.name,
            chapter_title=chapter_title,
            topic_name=topic_name,
            question_type=payload.question_type,
            difficulty=payload.difficulty,
            language=effective_lang,
            count=payload.question_count,
        )
        if not drafts:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No verified textbook content is available for this chapter yet. Please try another chapter or contact your administrator.",
            )

        # Persist as AI_GENERATED + PENDING verification (never enters shared verified question bank automatically!)
        created_entries: list[tuple[Question, str | None, float]] = []
        for draft in drafts:
            q = Question(
                board_id=profile.board_id,
                class_id=profile.class_id,
                subject_id=payload.subject_id,
                chapter_id=payload.chapter_id,
                topic_id=payload.topic_id,
                question_text=draft.question_text,
                question_type=draft.question_type,
                difficulty_level=draft.difficulty_level,
                marks=draft.marks,
                language=draft.language,
                explanation=draft.explanation,
                correct_answer=draft.correct_answer,
                source_type=QuestionSourceType.AI_GENERATED,
                source_book_id=draft.source_book_id,
                source_page=draft.source_page,
                content_hash=draft.content_hash,
                verification_status=VerificationStatus.PENDING,
                is_active=True,
                created_by=actor.id,
            )
            self.db.add(q)
            self.db.flush()
            for idx, opt in enumerate(draft.options):
                self.db.add(
                    QuestionOption(
                        question_id=q.id,
                        option_label=opt.label,
                        option_text=opt.text,
                        display_order=idx,
                        is_correct=opt.is_correct,
                    )
                )
            self.db.flush()
            loaded_q = self.repo.get_question(q.id)
            assert loaded_q is not None
            created_entries.append((loaded_q, "AI Textbook Practice", float(draft.marks)))

        scope_label = topic_name or chapter_title or subject.name
        return self._create_attempt(
            profile=profile,
            quiz_id=None,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            topic_id=payload.topic_id,
            title=f"AI Practice: {scope_label}",
            attempt_type=AttemptType.AI_GENERATED_PRACTICE,
            entries=created_entries,
            is_timed=payload.is_timed,
            duration_minutes=payload.duration_minutes,
            shuffle_options=True,
        )

    def start_mock_test(
        self, *, profile: StudentProfile, payload: MockTestStartRequest
    ) -> QuizAttemptActiveResponse:
        if payload.quiz_id is not None:
            quiz = self.repo.get_quiz(payload.quiz_id)
            if (
                quiz is None
                or quiz.status != QuizStatus.PUBLISHED
                or quiz.board_id != profile.board_id
                or quiz.class_id != profile.class_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Mock test not found."
                )
            self._assert_student_subject_scope(profile, quiz.subject_id)
            entries = [
                (
                    qq.question,
                    qq.section_label
                    or (
                        "Section A - Objective (MCQs)"
                        if qq.question.question_type in OBJECTIVE_TYPES
                        else "Section B - Subjective"
                    ),
                    float(qq.marks),
                )
                for qq in quiz.quiz_questions
                if qq.question.verification_status == VerificationStatus.VERIFIED
                and qq.question.is_active
            ]
            if not entries:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="This mock test has no verified active questions.",
                )
            return self._create_attempt(
                profile=profile,
                quiz_id=quiz.id,
                subject_id=quiz.subject_id,
                chapter_id=quiz.chapter_id,
                topic_id=quiz.topic_id,
                title=quiz.title,
                attempt_type=AttemptType.MOCK_EXAM,
                entries=entries,
                is_timed=True,
                duration_minutes=quiz.duration_minutes or payload.duration_minutes,
                shuffle_options=payload.shuffle_options,
            )

        if payload.subject_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Provide either quiz_id or subject_id to start a mock examination.",
            )
        self._assert_student_subject_scope(profile, payload.subject_id)
        subject = self.db.get(Subject, payload.subject_id)
        if subject is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

        # Resolve effective language for Mock Exam (English subject ALWAYS stays in English!)
        is_english_subject = "english" in subject.name.lower()
        mock_target_lang = (
            PreferredLanguage.ENGLISH
            if is_english_subject
            else (
                payload.language
                or (
                    PreferredLanguage.URDU
                    if profile.medium == StudyMedium.URDU
                    else profile.preferred_language
                )
            )
        )
        lang_enum_map = {
            PreferredLanguage.URDU: QuestionLanguage.URDU,
            PreferredLanguage.ROMAN_URDU: QuestionLanguage.ROMAN_URDU,
            PreferredLanguage.ENGLISH: QuestionLanguage.ENGLISH,
        }
        desired_mock_q_lang = lang_enum_map.get(mock_target_lang, QuestionLanguage.ENGLISH)

        def _filter_by_lang(items: list[Question]) -> list[Question]:
            matched = [q for q in items if q.language == desired_mock_q_lang]
            return matched if matched else items

        entries: list[tuple[Question, str | None, float]] = []

        if payload.mcq_count > 0:
            mcqs = _filter_by_lang(
                self.repo.list_verified_questions_for_practice(
                    board_id=profile.board_id,
                    class_id=profile.class_id,
                    subject_id=payload.subject_id,
                    question_types=[QuestionType.MCQ, QuestionType.TRUE_FALSE],
                )
            )
            if payload.shuffle_questions:
                random.shuffle(mcqs)
            for q in mcqs[: payload.mcq_count]:
                entries.append(
                    (q, "Section A - Objective (MCQs)", float(q.marks if q.marks is not None else 1.0))
                )

        if payload.short_count > 0:
            shorts = _filter_by_lang(
                self.repo.list_verified_questions_for_practice(
                    board_id=profile.board_id,
                    class_id=profile.class_id,
                    subject_id=payload.subject_id,
                    question_types=[QuestionType.SHORT_ANSWER, QuestionType.NUMERICAL],
                )
            )
            if payload.shuffle_questions:
                random.shuffle(shorts)
            for q in shorts[: payload.short_count]:
                entries.append(
                    (q, "Section B - Short Questions", float(q.marks if q.marks is not None else 2.0))
                )

        if payload.long_count > 0:
            longs = _filter_by_lang(
                self.repo.list_verified_questions_for_practice(
                    board_id=profile.board_id,
                    class_id=profile.class_id,
                    subject_id=payload.subject_id,
                    question_types=[QuestionType.LONG_ANSWER],
                )
            )
            if payload.shuffle_questions:
                random.shuffle(longs)
            for q in longs[: payload.long_count]:
                entries.append(
                    (q, "Section C - Long Questions", float(q.marks if q.marks is not None else 4.0))
                )

        if not entries:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Not enough verified questions are available to assemble a mock test for this subject.",
            )

        return self._create_attempt(
            profile=profile,
            quiz_id=None,
            subject_id=payload.subject_id,
            chapter_id=None,
            topic_id=None,
            title=payload.title or f"{subject.name} Timed Mock Examination",
            attempt_type=AttemptType.MOCK_EXAM,
            entries=entries,
            is_timed=True,
            duration_minutes=payload.duration_minutes,
            shuffle_options=payload.shuffle_options,
        )

    # ------------------------------------------------------------------
    # Active Attempt, Answer Persistence, Server-Side Timer & Scoring
    # ------------------------------------------------------------------

    def get_active_attempt(
        self, *, profile: StudentProfile, attempt_id: uuid.UUID
    ) -> QuizAttemptActiveResponse:
        attempt = self.repo.get_attempt(attempt_id, student_id=profile.id)
        if attempt is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Quiz attempt not found."
            )
        # Auto-finalize if timed exam expired on the server
        if attempt.status == AttemptStatus.IN_PROGRESS and self._is_server_expired(attempt):
            self._finalize_attempt(attempt, expired=True, request_ai_feedback=False)
            attempt = self.repo.get_attempt(attempt_id, student_id=profile.id)
            assert attempt is not None
        return self._serialize_active_attempt(attempt)

    def save_answer(
        self,
        *,
        profile: StudentProfile,
        attempt_id: uuid.UUID,
        payload: AnswerSaveRequest,
    ) -> AnswerSaveResponse:
        attempt = self.repo.get_attempt(attempt_id, student_id=profile.id)
        if attempt is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Quiz attempt not found."
            )
        if attempt.status != AttemptStatus.IN_PROGRESS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This attempt has already been finalized and answers can no longer be changed.",
            )
        if self._is_server_expired(attempt):
            self._finalize_attempt(attempt, expired=True, request_ai_feedback=False)
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The exam time limit has expired. Your saved answers were automatically submitted.",
            )

        aq_map = {aq.question_id: aq for aq in attempt.attempt_questions}
        aq = aq_map.get(payload.question_id)
        if aq is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Question does not belong to this attempt.",
            )

        # Validate selected_option_id belongs to this exact question
        if payload.selected_option_id is not None:
            valid_option_ids = {opt.id for opt in aq.question.options}
            if payload.selected_option_id not in valid_option_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected option does not belong to the specified question.",
                )

        existing = self.repo.get_student_answer(attempt.id, payload.question_id)
        now = utc_now()
        if existing is None:
            ans = StudentAnswer(
                attempt_id=attempt.id,
                question_id=payload.question_id,
                selected_option_id=payload.selected_option_id,
                answer_text=payload.answer_text.strip() if payload.answer_text else None,
                is_marked_for_review=payload.is_marked_for_review,
                time_spent_seconds=payload.time_spent_seconds,
                submitted_at=now,
            )
            self.db.add(ans)
        else:
            existing.selected_option_id = payload.selected_option_id
            existing.answer_text = payload.answer_text.strip() if payload.answer_text else None
            existing.is_marked_for_review = payload.is_marked_for_review
            existing.time_spent_seconds = payload.time_spent_seconds
            existing.submitted_at = now

        self.db.commit()
        return AnswerSaveResponse(
            attempt_id=attempt.id,
            question_id=payload.question_id,
            saved=True,
            is_marked_for_review=payload.is_marked_for_review,
            remaining_seconds=self._compute_remaining_seconds(attempt),
            attempt_status=attempt.status,
        )

    def submit_attempt(
        self,
        *,
        profile: StudentProfile,
        attempt_id: uuid.UUID,
        payload: AttemptSubmitRequest | None = None,
    ) -> QuizAttemptResultResponse:
        attempt = self.repo.get_attempt(attempt_id, student_id=profile.id)
        if attempt is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Quiz attempt not found."
            )
        if attempt.status != AttemptStatus.IN_PROGRESS:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This attempt has already been submitted. Duplicate submissions are not permitted.",
            )

        is_expired = self._is_server_expired(attempt)
        req_ai = bool(payload.request_indicative_ai_feedback) if payload else False
        self._finalize_attempt(attempt, expired=is_expired, request_ai_feedback=req_ai)

        reloaded = self.repo.get_attempt(attempt.id, student_id=profile.id)
        assert reloaded is not None
        return self._serialize_result(profile, reloaded)

    def get_attempt_result(
        self, *, profile: StudentProfile, attempt_id: uuid.UUID
    ) -> QuizAttemptResultResponse:
        attempt = self.repo.get_attempt(attempt_id, student_id=profile.id)
        if attempt is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Quiz attempt not found."
            )
        if attempt.status == AttemptStatus.IN_PROGRESS:
            if self._is_server_expired(attempt):
                self._finalize_attempt(attempt, expired=True, request_ai_feedback=False)
                attempt = self.repo.get_attempt(attempt_id, student_id=profile.id)
                assert attempt is not None
            else:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Results and answer keys are only available after submitting the attempt.",
                )
        return self._serialize_result(profile, attempt)

    # ------------------------------------------------------------------
    # Internal Creation, Scoring & Serialization
    # ------------------------------------------------------------------

    def _create_attempt(
        self,
        *,
        profile: StudentProfile,
        quiz_id: uuid.UUID | None,
        subject_id: uuid.UUID,
        chapter_id: uuid.UUID | None,
        topic_id: uuid.UUID | None,
        title: str,
        attempt_type: AttemptType,
        entries: list[tuple[Question, str | None, float]],
        is_timed: bool,
        duration_minutes: int | None,
        shuffle_options: bool,
    ) -> QuizAttemptActiveResponse:
        started_at = utc_now()
        duration_limit_seconds = (
            max(60, int(duration_minutes) * 60)
            if is_timed and duration_minutes
            else (max(60, len(entries) * 60) if is_timed else None)
        )
        expires_at = (
            started_at + timedelta(seconds=duration_limit_seconds)
            if duration_limit_seconds is not None
            else None
        )
        total_marks = round(sum(m for _, _, m in entries), 2)

        attempt = QuizAttempt(
            student_id=profile.id,
            quiz_id=quiz_id,
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_id=subject_id,
            chapter_id=chapter_id,
            topic_id=topic_id,
            title=title[:255],
            attempt_type=attempt_type,
            is_timed=is_timed,
            duration_limit_seconds=duration_limit_seconds,
            started_at=started_at,
            expires_at=expires_at,
            total_questions=len(entries),
            unanswered_questions=len(entries),
            total_marks=total_marks,
            status=AttemptStatus.IN_PROGRESS,
        )
        self.db.add(attempt)
        self.db.flush()

        for idx, (question, section_label, marks_val) in enumerate(entries):
            opt_ids = [
                str(opt.id) for opt in sorted(question.options, key=lambda o: o.display_order)
            ]
            if shuffle_options and len(opt_ids) > 1:
                random.shuffle(opt_ids)
            self.db.add(
                QuizAttemptQuestion(
                    attempt_id=attempt.id,
                    question_id=question.id,
                    section_label=section_label,
                    display_order=idx,
                    marks=marks_val,
                    option_order_json=json.dumps(opt_ids) if opt_ids else None,
                )
            )

        self.db.commit()
        loaded = self.repo.get_attempt(attempt.id, student_id=profile.id)
        assert loaded is not None
        return self._serialize_active_attempt(loaded)

    def _finalize_attempt(
        self, attempt: QuizAttempt, *, expired: bool, request_ai_feedback: bool
    ) -> None:
        """Authoritative server-side scoring + transactional student_topic_performance update."""
        now = utc_now()
        started_utc = ensure_utc(attempt.started_at) or now
        elapsed = max(0, int((now - started_utc).total_seconds()))
        if attempt.duration_limit_seconds is not None:
            elapsed = min(elapsed, attempt.duration_limit_seconds)

        answers_by_q = {ans.question_id: ans for ans in attempt.answers}

        correct_count = 0
        incorrect_count = 0
        unanswered_count = 0
        total_marks = 0.0
        obtained_marks = 0.0
        objective_total_marks = 0.0
        objective_obtained_marks = 0.0

        # Track topic increments for transactional update
        topic_deltas: dict[uuid.UUID, dict[str, object]] = {}

        for aq in attempt.attempt_questions:
            q = aq.question
            marks = float(aq.marks)
            total_marks += marks
            ans = answers_by_q.get(q.id)

            if q.question_type in OBJECTIVE_TYPES:
                objective_total_marks += marks
                if ans is None or ans.selected_option_id is None:
                    unanswered_count += 1
                    continue

                correct_opt = next((o for o in q.options if o.is_correct), None)
                is_right = correct_opt is not None and ans.selected_option_id == correct_opt.id
                ans.is_correct = is_right
                ans.obtained_marks = marks if is_right else 0.0
                if is_right:
                    correct_count += 1
                    obtained_marks += marks
                    objective_obtained_marks += marks
                else:
                    incorrect_count += 1

                if q.topic_id is not None:
                    td = topic_deltas.setdefault(
                        q.topic_id,
                        {
                            "subject_id": q.subject_id,
                            "chapter_id": q.chapter_id,
                            "attempted": 0,
                            "correct": 0,
                            "incorrect": 0,
                        },
                    )
                    td["attempted"] = int(td["attempted"]) + 1  # type: ignore[arg-type]
                    if is_right:
                        td["correct"] = int(td["correct"]) + 1  # type: ignore[arg-type]
                    else:
                        td["incorrect"] = int(td["incorrect"]) + 1  # type: ignore[arg-type]
            else:
                # Subjective questions: save response, NEVER fabricate authoritative board marks!
                if ans is None or not (ans.answer_text and ans.answer_text.strip()):
                    unanswered_count += 1
                    continue
                ans.is_correct = None
                ans.obtained_marks = 0.0
                if request_ai_feedback:
                    ans.ai_indicative_feedback = self._build_indicative_subjective_feedback(
                        student_text=ans.answer_text,
                        reference_guide=q.correct_answer or q.explanation,
                    )

        # Compute percentage honestly over scorable objective marks when present
        if objective_total_marks > 0:
            pct = round((objective_obtained_marks / objective_total_marks) * 100.0, 1)
        else:
            pct = 0.0

        attempt.status = AttemptStatus.EXPIRED if expired else AttemptStatus.SUBMITTED
        attempt.submitted_at = now
        attempt.duration_seconds = elapsed
        attempt.correct_answers = correct_count
        attempt.incorrect_answers = incorrect_count
        attempt.unanswered_questions = unanswered_count
        attempt.total_marks = round(total_marks, 2)
        attempt.obtained_marks = round(obtained_marks, 2)
        attempt.objective_total_marks = round(objective_total_marks, 2)
        attempt.objective_obtained_marks = round(objective_obtained_marks, 2)
        attempt.percentage = pct

        # Transactional StudentTopicPerformance update
        for topic_id, delta in topic_deltas.items():
            perf = self.repo.get_topic_performance_row(attempt.student_id, topic_id)
            if perf is None:
                att_n = int(delta["attempted"])  # type: ignore[arg-type]
                cor_n = int(delta["correct"])  # type: ignore[arg-type]
                inc_n = int(delta["incorrect"])  # type: ignore[arg-type]
                perf = StudentTopicPerformance(
                    student_id=attempt.student_id,
                    subject_id=delta["subject_id"],  # type: ignore[arg-type]
                    chapter_id=delta["chapter_id"],  # type: ignore[arg-type]
                    topic_id=topic_id,
                    total_attempted=att_n,
                    correct_answers=cor_n,
                    incorrect_answers=inc_n,
                    accuracy_percentage=round((cor_n / att_n) * 100.0, 1) if att_n > 0 else 0.0,
                    last_attempted_at=now,
                )
                self.db.add(perf)
            else:
                perf.total_attempted += int(delta["attempted"])  # type: ignore[arg-type]
                perf.correct_answers += int(delta["correct"])  # type: ignore[arg-type]
                perf.incorrect_answers += int(delta["incorrect"])  # type: ignore[arg-type]
                perf.accuracy_percentage = (
                    round((perf.correct_answers / perf.total_attempted) * 100.0, 1)
                    if perf.total_attempted > 0
                    else 0.0
                )
                perf.last_attempted_at = now

        # Phase 6: Award quiz/mock points, update streak & evaluate achievements transactionally
        self.db.flush()
        from app.services.gamification_service import GamificationService

        gamif = GamificationService(self.db)
        is_mock = attempt.attempt_type == AttemptType.MOCK_EXAM
        gamif.award_points(
            student_id=attempt.student_id,
            rule_activity_type="mock_test_complete" if is_mock else "quiz_complete",
            source_type="mock_test" if is_mock else "quiz_attempt",
            source_id=str(attempt.id),
            idempotency_key=f"quiz_complete:{attempt.id}",
            description=f"Completed {attempt.title}",
        )
        if correct_count > 0:
            gamif.award_points(
                student_id=attempt.student_id,
                rule_activity_type="quiz_correct_answer",
                source_type="quiz_correct_answers",
                source_id=str(attempt.id),
                idempotency_key=f"quiz_correct:{attempt.id}",
                description=f"{attempt.title}: {correct_count} correct answer(s)",
                multiplier=correct_count,
            )
        gamif.record_learning_event(
            student_id=attempt.student_id,
            activity_type="mock_test" if is_mock else "quiz",
            source_id=str(attempt.id),
            occurred_at=now,
            metadata={"percentage": pct, "correct_answers": correct_count},
        )
        gamif.evaluate_achievements(attempt.student_id)

        self.db.commit()

    def _serialize_active_attempt(self, attempt: QuizAttempt) -> QuizAttemptActiveResponse:
        """Builds active attempt payload — STRICTLY strips all answer keys & explanations."""
        answers_by_q = {ans.question_id: ans for ans in attempt.answers}
        questions_out: list[AttemptQuestionPublicResponse] = []

        for aq in sorted(attempt.attempt_questions, key=lambda x: x.display_order):
            q = aq.question
            ans = answers_by_q.get(q.id)
            ordered_opts = self._order_options(q.options, aq.option_order_json)

            questions_out.append(
                AttemptQuestionPublicResponse(
                    question_id=q.id,
                    display_order=aq.display_order,
                    section_label=aq.section_label,
                    marks=aq.marks,
                    question_text=q.question_text,
                    question_type=q.question_type,
                    difficulty_level=q.difficulty_level,
                    language=q.language,
                    source_type=q.source_type,
                    source_year=q.source_year,
                    has_diagram=q.has_diagram,
                    diagram_note=q.diagram_note,
                    chapter_title=(
                        f"Chapter {q.chapter.chapter_number}: {q.chapter.title}"
                        if q.chapter
                        else None
                    ),
                    topic_name=q.topic.topic_name if q.topic else None,
                    options=[
                        QuestionOptionPublicResponse(
                            id=opt.id,
                            option_text=opt.option_text,
                            option_label=chr(65 + idx) if idx < 26 else opt.option_label,
                            display_order=idx,
                        )
                        for idx, opt in enumerate(ordered_opts)
                    ],
                    selected_option_id=ans.selected_option_id if ans else None,
                    answer_text=ans.answer_text if ans else None,
                    is_marked_for_review=ans.is_marked_for_review if ans else False,
                )
            )

        return QuizAttemptActiveResponse(
            attempt_id=attempt.id,
            quiz_id=attempt.quiz_id,
            title=attempt.title,
            attempt_type=attempt.attempt_type,
            subject_id=attempt.subject_id,
            subject_name=attempt.subject.name if attempt.subject else "",
            chapter_title=(
                f"Chapter {attempt.chapter.chapter_number}: {attempt.chapter.title}"
                if attempt.chapter
                else None
            ),
            is_timed=attempt.is_timed,
            duration_limit_seconds=attempt.duration_limit_seconds,
            remaining_seconds=self._compute_remaining_seconds(attempt),
            started_at=attempt.started_at,
            expires_at=attempt.expires_at,
            status=attempt.status,
            total_questions=attempt.total_questions,
            total_marks=attempt.total_marks,
            questions=questions_out,
        )

    def _serialize_result(
        self, profile: StudentProfile, attempt: QuizAttempt
    ) -> QuizAttemptResultResponse:
        answers_by_q = {ans.question_id: ans for ans in attempt.answers}

        section_map: dict[str, dict[str, float | int]] = {}
        topic_map: dict[str, dict[str, object]] = {}
        review_items: list[AttemptQuestionReviewResponse] = []
        has_subjective = False

        for aq in sorted(attempt.attempt_questions, key=lambda x: x.display_order):
            q = aq.question
            ans = answers_by_q.get(q.id)
            ordered_opts = self._order_options(q.options, aq.option_order_json)
            correct_opt = next((o for o in ordered_opts if o.is_correct), None)

            if q.question_type not in OBJECTIVE_TYPES:
                has_subjective = True

            sec_name = aq.section_label or (
                "Objective Section" if q.question_type in OBJECTIVE_TYPES else "Subjective Section"
            )
            sec_entry = section_map.setdefault(
                sec_name,
                {"total_questions": 0, "correct": 0, "obtained_marks": 0.0, "total_marks": 0.0},
            )
            sec_entry["total_questions"] = int(sec_entry["total_questions"]) + 1
            sec_entry["total_marks"] = float(sec_entry["total_marks"]) + float(aq.marks)
            if ans and ans.is_correct is True:
                sec_entry["correct"] = int(sec_entry["correct"]) + 1
                sec_entry["obtained_marks"] = float(sec_entry["obtained_marks"]) + float(ans.obtained_marks)

            if q.question_type in OBJECTIVE_TYPES and ans is not None and ans.selected_option_id is not None:
                t_key = str(q.topic.id) if q.topic else f"ch:{q.chapter_id}"
                t_name = (
                    q.topic.topic_name
                    if q.topic
                    else (
                        f"Chapter {q.chapter.chapter_number}: {q.chapter.title}"
                        if q.chapter
                        else "General"
                    )
                )
                t_entry = topic_map.setdefault(
                    t_key,
                    {
                        "topic_id": q.topic.id if q.topic else None,
                        "topic_name": t_name,
                        "chapter_title": (
                            f"Chapter {q.chapter.chapter_number}: {q.chapter.title}"
                            if q.chapter
                            else None
                        ),
                        "attempted": 0,
                        "correct": 0,
                    },
                )
                t_entry["attempted"] = int(t_entry["attempted"]) + 1  # type: ignore[arg-type]
                if ans.is_correct:
                    t_entry["correct"] = int(t_entry["correct"]) + 1  # type: ignore[arg-type]

            review_items.append(
                AttemptQuestionReviewResponse(
                    question_id=q.id,
                    display_order=aq.display_order,
                    section_label=aq.section_label,
                    marks=aq.marks,
                    obtained_marks=ans.obtained_marks if ans else 0.0,
                    question_text=q.question_text,
                    question_type=q.question_type,
                    source_type=q.source_type,
                    source_year=q.source_year,
                    source_book_id=q.source_book_id,
                    source_page=q.source_page,
                    chapter_title=(
                        f"Chapter {q.chapter.chapter_number}: {q.chapter.title}"
                        if q.chapter
                        else None
                    ),
                    topic_name=q.topic.topic_name if q.topic else None,
                    options=[
                        QuestionOptionAdminResponse(
                            id=opt.id,
                            option_text=opt.option_text,
                            option_label=chr(65 + idx) if idx < 26 else opt.option_label,
                            display_order=idx,
                            is_correct=opt.is_correct,
                        )
                        for idx, opt in enumerate(ordered_opts)
                    ],
                    selected_option_id=ans.selected_option_id if ans else None,
                    correct_option_id=correct_opt.id if correct_opt else None,
                    answer_text=ans.answer_text if ans else None,
                    correct_answer_guide=q.correct_answer,
                    explanation=q.explanation,
                    ai_indicative_feedback=ans.ai_indicative_feedback if ans else None,
                    is_correct=ans.is_correct if ans else None,
                )
            )

        attempted_obj = attempt.correct_answers + attempt.incorrect_answers
        mcq_accuracy = (
            round((attempt.correct_answers / attempted_obj) * 100.0, 1)
            if attempted_obj > 0
            else 0.0
        )

        section_perf = [
            AttemptSectionPerformanceItem(
                section=sec,
                total_questions=int(d["total_questions"]),
                correct=int(d["correct"]),
                obtained_marks=round(float(d["obtained_marks"]), 2),
                total_marks=round(float(d["total_marks"]), 2),
            )
            for sec, d in section_map.items()
        ]
        topic_perf = [
            AttemptTopicPerformanceItem(
                topic_id=d["topic_id"],  # type: ignore[arg-type]
                topic_name=str(d["topic_name"]),
                chapter_title=d["chapter_title"],  # type: ignore[arg-type]
                attempted=int(d["attempted"]),  # type: ignore[arg-type]
                correct=int(d["correct"]),  # type: ignore[arg-type]
                accuracy_percentage=round(
                    (int(d["correct"]) / int(d["attempted"])) * 100.0, 1  # type: ignore[arg-type]
                )
                if int(d["attempted"]) > 0  # type: ignore[arg-type]
                else 0.0,
            )
            for d in topic_map.values()
        ]

        recs = AssessmentAnalyticsService(self.db).get_recommendations(
            profile, subject_id=attempt.subject_id
        )

        return QuizAttemptResultResponse(
            attempt_id=attempt.id,
            quiz_id=attempt.quiz_id,
            title=attempt.title,
            attempt_type=attempt.attempt_type,
            subject_id=attempt.subject_id,
            subject_name=attempt.subject.name if attempt.subject else "",
            status=attempt.status,
            started_at=attempt.started_at,
            submitted_at=attempt.submitted_at,
            duration_seconds=attempt.duration_seconds,
            total_questions=attempt.total_questions,
            correct_answers=attempt.correct_answers,
            incorrect_answers=attempt.incorrect_answers,
            unanswered_questions=attempt.unanswered_questions,
            total_marks=attempt.total_marks,
            obtained_marks=attempt.obtained_marks,
            objective_total_marks=attempt.objective_total_marks,
            objective_obtained_marks=attempt.objective_obtained_marks,
            percentage=attempt.percentage,
            mcq_accuracy_percentage=mcq_accuracy,
            has_subjective_questions=has_subjective,
            section_performance=section_perf,
            topic_performance=topic_perf,
            questions=review_items,
            recommendations=recs[:4],
        )

    def _is_server_expired(self, attempt: QuizAttempt) -> bool:
        if not attempt.is_timed or attempt.expires_at is None:
            return False
        grace = get_settings().ASSESSMENT_TIMER_GRACE_SECONDS
        exp_utc = ensure_utc(attempt.expires_at)
        assert exp_utc is not None
        return utc_now() > (exp_utc + timedelta(seconds=grace))

    @staticmethod
    def _compute_remaining_seconds(attempt: QuizAttempt) -> int | None:
        if not attempt.is_timed or attempt.expires_at is None:
            return None
        if attempt.status != AttemptStatus.IN_PROGRESS:
            return 0
        exp_utc = ensure_utc(attempt.expires_at)
        assert exp_utc is not None
        return max(0, int((exp_utc - utc_now()).total_seconds()))

    @staticmethod
    def _order_options(
        options: list[QuestionOption], option_order_json: str | None
    ) -> list[QuestionOption]:
        if not options:
            return []
        if option_order_json:
            try:
                id_order = json.loads(option_order_json)
                by_id = {str(o.id): o for o in options}
                ordered = [by_id[oid] for oid in id_order if oid in by_id]
                if len(ordered) == len(options):
                    return ordered
            except Exception:
                pass
        return sorted(options, key=lambda o: o.display_order)

    @staticmethod
    def _build_indicative_subjective_feedback(
        *, student_text: str, reference_guide: str | None
    ) -> str:
        prefix = "Indicative self-check feedback (not authoritative board marking): "
        if not reference_guide:
            return (
                prefix
                + "Your written response has been saved. Compare it against your textbook chapter notes and ask the AI Tutor for feedback."
            )
        ref_words = {
            w.lower() for w in re.findall(r"[A-Za-z\u0600-\u06FF]{4,}", reference_guide)
        }
        stu_words = {
            w.lower() for w in re.findall(r"[A-Za-z\u0600-\u06FF]{4,}", student_text)
        }
        if not ref_words:
            return prefix + "Compare your response carefully with the verified reference guide below."
        overlap_ratio = len(ref_words & stu_words) / len(ref_words)
        missing = sorted(ref_words - stu_words)[:5]
        if overlap_ratio >= 0.55:
            return (
                prefix
                + "Your answer covers many key terms from the verified marking guide. Check formatting, formulas, and units against the reference solution."
            )
        hint = f" Consider checking key concepts such as: {', '.join(missing)}." if missing else ""
        return (
            prefix
            + "Several key concepts from the verified reference guide appear brief or missing in your response."
            + hint
        )

    @staticmethod
    def _assert_student_subject_scope(
        profile: StudentProfile, subject_id: uuid.UUID | None
    ) -> list[uuid.UUID]:
        selected_subject_ids = [
            link.subject_id for link in profile.student_subjects if link.subject is not None
        ]
        if subject_id is not None and selected_subject_ids and subject_id not in selected_subject_ids:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Subject is not in your enrolled academic profile.",
            )
        return selected_subject_ids
