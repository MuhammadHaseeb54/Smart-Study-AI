from __future__ import annotations

from datetime import datetime, timezone
import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.assessment import (
    AttemptStatus,
    AttemptType,
    DifficultyLevel,
    PastPaperProcessingJob,
    Question,
    QuestionOption,
    QuestionSource,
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
    Topic,
    VerificationStatus,
)
from app.models.content import Book, Chapter, ContentStatus, PastPaper


def ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class AssessmentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # Topics
    # ------------------------------------------------------------------

    def get_topic(self, topic_id: uuid.UUID) -> Topic | None:
        return self.db.scalar(
            select(Topic)
            .options(selectinload(Topic.subject), selectinload(Topic.chapter))
            .where(Topic.id == topic_id)
            .execution_options(populate_existing=True)
        )

    def get_topic_by_chapter_and_name(
        self, chapter_id: uuid.UUID, topic_name: str
    ) -> Topic | None:
        return self.db.scalar(
            select(Topic).where(
                Topic.chapter_id == chapter_id,
                func.lower(Topic.topic_name) == topic_name.strip().lower(),
            )
        )

    def list_topics(
        self,
        *,
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        active_only: bool = True,
    ) -> list[Topic]:
        stmt = select(Topic).options(
            selectinload(Topic.subject),
            selectinload(Topic.chapter),
        )
        if subject_id is not None:
            stmt = stmt.where(Topic.subject_id == subject_id)
        if chapter_id is not None:
            stmt = stmt.where(Topic.chapter_id == chapter_id)
        if active_only:
            stmt = stmt.where(Topic.is_active.is_(True))
        stmt = stmt.order_by(Topic.display_order.asc(), Topic.topic_name.asc())
        return list(self.db.scalars(stmt).all())

    def get_chapter_with_book(self, chapter_id: uuid.UUID) -> Chapter | None:
        return self.db.scalar(
            select(Chapter)
            .options(selectinload(Chapter.book))
            .where(Chapter.id == chapter_id)
        )

    # ------------------------------------------------------------------
    # Past Papers & Processing Jobs
    # ------------------------------------------------------------------

    def get_past_paper_with_relations(self, paper_id: uuid.UUID) -> PastPaper | None:
        return self.db.scalar(
            select(PastPaper)
            .options(
                selectinload(PastPaper.board),
                selectinload(PastPaper.academic_class),
                selectinload(PastPaper.subject),
            )
            .where(PastPaper.id == paper_id)
            .execution_options(populate_existing=True)
        )

    def list_past_papers(
        self,
        *,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        published_only: bool = False,
    ) -> list[PastPaper]:
        stmt = select(PastPaper).options(
            selectinload(PastPaper.board),
            selectinload(PastPaper.academic_class),
            selectinload(PastPaper.subject),
        )
        if board_id is not None:
            stmt = stmt.where(PastPaper.board_id == board_id)
        if class_id is not None:
            stmt = stmt.where(PastPaper.class_id == class_id)
        if subject_id is not None:
            stmt = stmt.where(PastPaper.subject_id == subject_id)
        if published_only:
            stmt = stmt.where(PastPaper.status == ContentStatus.PUBLISHED)
        stmt = stmt.order_by(PastPaper.exam_year.desc(), PastPaper.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def get_processing_job(self, job_id: uuid.UUID) -> PastPaperProcessingJob | None:
        return self.db.scalar(
            select(PastPaperProcessingJob)
            .options(selectinload(PastPaperProcessingJob.past_paper))
            .where(PastPaperProcessingJob.id == job_id)
            .execution_options(populate_existing=True)
        )

    def get_latest_processing_job(self, paper_id: uuid.UUID) -> PastPaperProcessingJob | None:
        return self.db.scalar(
            select(PastPaperProcessingJob)
            .where(PastPaperProcessingJob.past_paper_id == paper_id)
            .order_by(PastPaperProcessingJob.created_at.desc())
            .limit(1)
            .execution_options(populate_existing=True)
        )

    # ------------------------------------------------------------------
    # Questions
    # ------------------------------------------------------------------

    def _question_eager_options(self):
        return (
            selectinload(Question.board),
            selectinload(Question.academic_class),
            selectinload(Question.subject),
            selectinload(Question.chapter),
            selectinload(Question.topic),
            selectinload(Question.suggested_chapter),
            selectinload(Question.suggested_topic),
            selectinload(Question.options),
            selectinload(Question.sources).selectinload(QuestionSource.past_paper),
        )

    def get_question(self, question_id: uuid.UUID) -> Question | None:
        return self.db.scalar(
            select(Question)
            .options(*self._question_eager_options())
            .where(Question.id == question_id)
            .execution_options(populate_existing=True)
        )

    def find_question_by_hash(
        self,
        *,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
        content_hash: str,
    ) -> Question | None:
        return self.db.scalar(
            select(Question)
            .options(*self._question_eager_options())
            .where(
                Question.board_id == board_id,
                Question.class_id == class_id,
                Question.subject_id == subject_id,
                Question.content_hash == content_hash,
            )
            .limit(1)
        )

    def list_questions(
        self,
        *,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        subject_ids: list[uuid.UUID] | None = None,
        chapter_id: uuid.UUID | None = None,
        topic_id: uuid.UUID | None = None,
        question_type: QuestionType | None = None,
        difficulty_level: DifficultyLevel | None = None,
        verification_status: VerificationStatus | None = None,
        source_type: QuestionSourceType | None = None,
        source_paper_id: uuid.UUID | None = None,
        source_year: int | None = None,
        search: str | None = None,
        active_only: bool = False,
        page: int = 1,
        page_size: int = 20,
    ) -> tuple[list[Question], int]:
        stmt = select(Question).options(*self._question_eager_options())
        count_stmt = select(func.count(func.distinct(Question.id))).select_from(Question)

        filters = []
        if board_id is not None:
            filters.append(Question.board_id == board_id)
        if class_id is not None:
            filters.append(Question.class_id == class_id)
        if subject_id is not None:
            filters.append(Question.subject_id == subject_id)
        if subject_ids is not None:
            filters.append(Question.subject_id.in_(subject_ids))
        if chapter_id is not None:
            filters.append(Question.chapter_id == chapter_id)
        if topic_id is not None:
            filters.append(Question.topic_id == topic_id)
        if question_type is not None:
            filters.append(Question.question_type == question_type)
        if difficulty_level is not None:
            filters.append(Question.difficulty_level == difficulty_level)
        if verification_status is not None:
            filters.append(Question.verification_status == verification_status)
        if source_type is not None:
            filters.append(Question.source_type == source_type)
        if source_year is not None:
            filters.append(Question.source_year == source_year)
        if active_only:
            filters.append(Question.is_active.is_(True))
        if search:
            like = f"%{search.strip()}%"
            filters.append(
                or_(
                    Question.question_text.ilike(like),
                    Question.explanation.ilike(like),
                )
            )
        if source_paper_id is not None:
            stmt = stmt.outerjoin(QuestionSource, QuestionSource.question_id == Question.id)
            count_stmt = count_stmt.outerjoin(
                QuestionSource, QuestionSource.question_id == Question.id
            )
            filters.append(
                or_(
                    Question.source_paper_id == source_paper_id,
                    QuestionSource.past_paper_id == source_paper_id,
                )
            )

        for flt in filters:
            stmt = stmt.where(flt)
            count_stmt = count_stmt.where(flt)

        total = int(self.db.scalar(count_stmt) or 0)
        offset = max(0, (page - 1) * page_size)
        rows = list(
            self.db.scalars(
                stmt.distinct()
                .order_by(Question.created_at.desc())
                .offset(offset)
                .limit(page_size)
            ).all()
        )
        return rows, total

    def list_questions_for_paper(self, paper_id: uuid.UUID) -> list[Question]:
        rows, _ = self.list_questions(source_paper_id=paper_id, page=1, page_size=500)
        return rows

    def list_verified_questions_for_practice(
        self,
        *,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
        chapter_id: uuid.UUID | None = None,
        topic_id: uuid.UUID | None = None,
        question_types: list[QuestionType] | None = None,
        difficulty: DifficultyLevel | None = None,
        source_type: QuestionSourceType | None = None,
        question_ids: list[uuid.UUID] | None = None,
    ) -> list[Question]:
        stmt = (
            select(Question)
            .options(*self._question_eager_options())
            .where(
                Question.board_id == board_id,
                Question.class_id == class_id,
                Question.subject_id == subject_id,
                Question.verification_status == VerificationStatus.VERIFIED,
                Question.is_active.is_(True),
            )
        )
        if chapter_id is not None:
            stmt = stmt.where(Question.chapter_id == chapter_id)
        if topic_id is not None:
            stmt = stmt.where(Question.topic_id == topic_id)
        if question_types:
            stmt = stmt.where(Question.question_type.in_(question_types))
        if difficulty is not None:
            stmt = stmt.where(Question.difficulty_level == difficulty)
        if source_type is not None:
            stmt = stmt.where(Question.source_type == source_type)
        if question_ids is not None:
            if not question_ids:
                return []
            stmt = stmt.where(Question.id.in_(question_ids))
        return list(self.db.scalars(stmt).all())

    def get_incorrect_question_ids_for_student(
        self,
        *,
        student_id: uuid.UUID,
        subject_id: uuid.UUID,
    ) -> list[uuid.UUID]:
        rows = self.db.scalars(
            select(StudentAnswer.question_id)
            .join(QuizAttempt, StudentAnswer.attempt_id == QuizAttempt.id)
            .where(
                QuizAttempt.student_id == student_id,
                QuizAttempt.subject_id == subject_id,
                QuizAttempt.status.in_([AttemptStatus.SUBMITTED, AttemptStatus.EXPIRED]),
                StudentAnswer.is_correct.is_(False),
            )
            .distinct()
        ).all()
        return list(rows)

    # ------------------------------------------------------------------
    # Quizzes
    # ------------------------------------------------------------------

    def get_quiz(self, quiz_id: uuid.UUID) -> Quiz | None:
        return self.db.scalar(
            select(Quiz)
            .options(
                selectinload(Quiz.board),
                selectinload(Quiz.academic_class),
                selectinload(Quiz.subject),
                selectinload(Quiz.chapter),
                selectinload(Quiz.topic),
                selectinload(Quiz.quiz_questions)
                .selectinload(QuizQuestion.question)
                .options(*self._question_eager_options()),
            )
            .where(Quiz.id == quiz_id)
            .execution_options(populate_existing=True)
        )

    def list_quizzes(
        self,
        *,
        board_id: uuid.UUID | None = None,
        class_id: uuid.UUID | None = None,
        subject_id: uuid.UUID | None = None,
        subject_ids: list[uuid.UUID] | None = None,
        chapter_id: uuid.UUID | None = None,
        quiz_type: QuizType | None = None,
        status: QuizStatus | None = None,
    ) -> list[Quiz]:
        stmt = select(Quiz).options(
            selectinload(Quiz.board),
            selectinload(Quiz.academic_class),
            selectinload(Quiz.subject),
            selectinload(Quiz.chapter),
            selectinload(Quiz.topic),
        )
        if board_id is not None:
            stmt = stmt.where(Quiz.board_id == board_id)
        if class_id is not None:
            stmt = stmt.where(Quiz.class_id == class_id)
        if subject_id is not None:
            stmt = stmt.where(Quiz.subject_id == subject_id)
        if subject_ids is not None:
            stmt = stmt.where(Quiz.subject_id.in_(subject_ids))
        if chapter_id is not None:
            stmt = stmt.where(Quiz.chapter_id == chapter_id)
        if quiz_type is not None:
            stmt = stmt.where(Quiz.quiz_type == quiz_type)
        if status is not None:
            stmt = stmt.where(Quiz.status == status)
        stmt = stmt.order_by(Quiz.created_at.desc())
        return list(self.db.scalars(stmt).all())

    # ------------------------------------------------------------------
    # Quiz Attempts & Student Answers
    # ------------------------------------------------------------------

    def get_attempt(
        self, attempt_id: uuid.UUID, *, student_id: uuid.UUID | None = None
    ) -> QuizAttempt | None:
        stmt = (
            select(QuizAttempt)
            .options(
                selectinload(QuizAttempt.subject),
                selectinload(QuizAttempt.chapter),
                selectinload(QuizAttempt.topic),
                selectinload(QuizAttempt.attempt_questions)
                .selectinload(QuizAttemptQuestion.question)
                .options(*self._question_eager_options()),
                selectinload(QuizAttempt.answers),
            )
            .where(QuizAttempt.id == attempt_id)
            .execution_options(populate_existing=True)
        )
        if student_id is not None:
            stmt = stmt.where(QuizAttempt.student_id == student_id)
        return self.db.scalar(stmt)

    def list_student_attempts(
        self,
        *,
        student_id: uuid.UUID,
        subject_id: uuid.UUID | None = None,
        attempt_type: AttemptType | None = None,
        completed_only: bool = False,
        limit: int = 50,
    ) -> list[QuizAttempt]:
        stmt = (
            select(QuizAttempt)
            .options(
                selectinload(QuizAttempt.subject),
                selectinload(QuizAttempt.chapter),
            )
            .where(QuizAttempt.student_id == student_id)
        )
        if subject_id is not None:
            stmt = stmt.where(QuizAttempt.subject_id == subject_id)
        if attempt_type is not None:
            stmt = stmt.where(QuizAttempt.attempt_type == attempt_type)
        if completed_only:
            stmt = stmt.where(
                QuizAttempt.status.in_([AttemptStatus.SUBMITTED, AttemptStatus.EXPIRED])
            )
        stmt = stmt.order_by(QuizAttempt.started_at.desc()).limit(limit)
        return list(self.db.scalars(stmt).all())

    def get_student_answer(
        self, attempt_id: uuid.UUID, question_id: uuid.UUID
    ) -> StudentAnswer | None:
        return self.db.scalar(
            select(StudentAnswer).where(
                StudentAnswer.attempt_id == attempt_id,
                StudentAnswer.question_id == question_id,
            )
        )

    def get_topic_performance_row(
        self, student_id: uuid.UUID, topic_id: uuid.UUID
    ) -> StudentTopicPerformance | None:
        return self.db.scalar(
            select(StudentTopicPerformance).where(
                StudentTopicPerformance.student_id == student_id,
                StudentTopicPerformance.topic_id == topic_id,
            )
        )

    def list_student_topic_performances(
        self,
        *,
        student_id: uuid.UUID,
        subject_id: uuid.UUID | None = None,
    ) -> list[StudentTopicPerformance]:
        stmt = (
            select(StudentTopicPerformance)
            .options(
                selectinload(StudentTopicPerformance.subject),
                selectinload(StudentTopicPerformance.chapter),
                selectinload(StudentTopicPerformance.topic),
            )
            .where(StudentTopicPerformance.student_id == student_id)
        )
        if subject_id is not None:
            stmt = stmt.where(StudentTopicPerformance.subject_id == subject_id)
        stmt = stmt.order_by(StudentTopicPerformance.accuracy_percentage.asc())
        return list(self.db.scalars(stmt).all())

    def list_completed_student_answers(
        self,
        *,
        student_id: uuid.UUID,
        subject_id: uuid.UUID | None = None,
    ) -> list[StudentAnswer]:
        stmt = (
            select(StudentAnswer)
            .join(QuizAttempt, StudentAnswer.attempt_id == QuizAttempt.id)
            .options(
                selectinload(StudentAnswer.question).options(
                    selectinload(Question.subject),
                    selectinload(Question.chapter),
                    selectinload(Question.topic),
                ),
                selectinload(StudentAnswer.attempt),
            )
            .where(
                QuizAttempt.student_id == student_id,
                QuizAttempt.status.in_([AttemptStatus.SUBMITTED, AttemptStatus.EXPIRED]),
            )
        )
        if subject_id is not None:
            stmt = stmt.where(QuizAttempt.subject_id == subject_id)
        return list(self.db.scalars(stmt).all())
