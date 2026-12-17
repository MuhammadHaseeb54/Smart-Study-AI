from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin, require_student
from app.models.assessment import (
    DifficultyLevel,
    QuestionSourceType,
    QuestionType,
    QuizStatus,
    QuizType,
    VerificationStatus,
)
from app.models.user import User, UserRole
from app.repositories.student_repository import StudentRepository
from app.schemas.assessment import (
    PaginatedQuestionsAdminResponse,
    PaginatedQuestionsStudentResponse,
    QuestionAdminResponse,
    QuestionCreateRequest,
    QuestionSourceAttachRequest,
    QuestionStudentResponse,
    QuestionUpdateRequest,
    QuestionVerifyRequest,
    QuizCreateRequest,
    QuizDetailResponse,
    QuizSummaryResponse,
    QuizUpdateRequest,
    TopicCreateRequest,
    TopicResponse,
    TopicUpdateRequest,
)
from app.schemas.auth import MessageResponse
from app.services.question_bank_service import QuestionBankService
from app.services.quiz_engine_service import QuizEngineService

router = APIRouter(tags=["Topics, Question Bank & Quizzes"])


def _require_student_profile(db: Session, user: User):
    profile = StudentRepository(db).get_by_user_id(user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete academic onboarding first.",
        )
    return profile


# ---------------------------------------------------------------------------
# Topics
# ---------------------------------------------------------------------------


@router.get("/topics", response_model=list[TopicResponse])
def list_topics(
    subject_id: uuid.UUID | None = Query(default=None),
    chapter_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TopicResponse]:
    return QuestionBankService(db).list_topics(
        subject_id=subject_id,
        chapter_id=chapter_id,
        active_only=(current_user.role != UserRole.ADMIN),
    )


@router.get("/topics/{topic_id}", response_model=TopicResponse)
def get_topic(
    topic_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TopicResponse:
    return QuestionBankService(db).get_topic(topic_id)


@router.get("/subjects/{subject_id}/topics", response_model=list[TopicResponse])
def list_subject_topics(
    subject_id: uuid.UUID,
    chapter_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TopicResponse]:
    return QuestionBankService(db).list_topics(
        subject_id=subject_id,
        chapter_id=chapter_id,
        active_only=(current_user.role != UserRole.ADMIN),
    )


@router.post(
    "/admin/topics",
    response_model=TopicResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_topic(
    payload: TopicCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> TopicResponse:
    return QuestionBankService(db).create_topic(payload, current_user)


@router.patch("/admin/topics/{topic_id}", response_model=TopicResponse)
def update_topic(
    topic_id: uuid.UUID,
    payload: TopicUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> TopicResponse:
    return QuestionBankService(db).update_topic(topic_id, payload, current_user)


@router.delete("/admin/topics/{topic_id}", response_model=MessageResponse)
def delete_topic(
    topic_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    QuestionBankService(db).delete_topic(topic_id)
    return MessageResponse(message="Topic deleted.")


# ---------------------------------------------------------------------------
# Question Bank — Student-Safe Verified Access
# ---------------------------------------------------------------------------


@router.get("/questions", response_model=PaginatedQuestionsStudentResponse)
def list_student_questions(
    subject_id: uuid.UUID | None = Query(default=None),
    chapter_id: uuid.UUID | None = Query(default=None),
    topic_id: uuid.UUID | None = Query(default=None),
    question_type: QuestionType | None = Query(default=None),
    difficulty_level: DifficultyLevel | None = Query(default=None),
    source_year: int | None = Query(default=None, ge=1980, le=2100),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> PaginatedQuestionsStudentResponse:
    profile = _require_student_profile(db, current_user)
    return QuestionBankService(db).list_questions_student(
        profile=profile,
        subject_id=subject_id,
        chapter_id=chapter_id,
        topic_id=topic_id,
        question_type=question_type,
        difficulty_level=difficulty_level,
        source_year=source_year,
        search=search,
        page=page,
        page_size=page_size,
    )


@router.get("/questions/{question_id}", response_model=QuestionStudentResponse)
def get_student_question(
    question_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuestionStudentResponse:
    profile = _require_student_profile(db, current_user)
    return QuestionBankService(db).get_question_student(
        profile=profile, question_id=question_id
    )


# ---------------------------------------------------------------------------
# Question Bank — Admin Management & Verification
# ---------------------------------------------------------------------------


@router.get("/admin/questions", response_model=PaginatedQuestionsAdminResponse)
def list_admin_questions(
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    chapter_id: uuid.UUID | None = Query(default=None),
    topic_id: uuid.UUID | None = Query(default=None),
    question_type: QuestionType | None = Query(default=None),
    difficulty_level: DifficultyLevel | None = Query(default=None),
    verification_status: VerificationStatus | None = Query(default=None),
    source_type: QuestionSourceType | None = Query(default=None),
    source_paper_id: uuid.UUID | None = Query(default=None),
    source_year: int | None = Query(default=None, ge=1980, le=2100),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PaginatedQuestionsAdminResponse:
    return QuestionBankService(db).list_questions_admin(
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


@router.get("/admin/questions/{question_id}", response_model=QuestionAdminResponse)
def get_admin_question(
    question_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> QuestionAdminResponse:
    return QuestionBankService(db).get_question_admin(question_id)


@router.post(
    "/admin/questions",
    response_model=QuestionAdminResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_question(
    payload: QuestionCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> QuestionAdminResponse:
    return QuestionBankService(db).create_question(payload, current_user)


@router.patch("/admin/questions/{question_id}", response_model=QuestionAdminResponse)
def update_admin_question(
    question_id: uuid.UUID,
    payload: QuestionUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> QuestionAdminResponse:
    return QuestionBankService(db).update_question(question_id, payload, current_user)


@router.post("/admin/questions/{question_id}/verify", response_model=QuestionAdminResponse)
def verify_admin_question(
    question_id: uuid.UUID,
    payload: QuestionVerifyRequest | None = None,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> QuestionAdminResponse:
    return QuestionBankService(db).verify_question(question_id, payload, current_user)


@router.post("/admin/questions/{question_id}/reject", response_model=QuestionAdminResponse)
def reject_admin_question(
    question_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> QuestionAdminResponse:
    return QuestionBankService(db).reject_question(question_id, current_user)


@router.post("/admin/questions/{question_id}/archive", response_model=QuestionAdminResponse)
def archive_admin_question(
    question_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> QuestionAdminResponse:
    return QuestionBankService(db).archive_question(question_id, current_user)


@router.post("/admin/questions/{question_id}/sources", response_model=QuestionAdminResponse)
def attach_question_source(
    question_id: uuid.UUID,
    payload: QuestionSourceAttachRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> QuestionAdminResponse:
    return QuestionBankService(db).attach_source(question_id, payload, current_user)


@router.delete("/admin/questions/{question_id}", response_model=MessageResponse)
def delete_admin_question(
    question_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    QuestionBankService(db).delete_question(question_id, current_user)
    return MessageResponse(message="Question deleted.")


# ---------------------------------------------------------------------------
# Quizzes (Admin Management + Student Discovery)
# ---------------------------------------------------------------------------


@router.get("/admin/quizzes", response_model=list[QuizSummaryResponse])
def list_admin_quizzes(
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    quiz_type: QuizType | None = Query(default=None),
    status_filter: QuizStatus | None = Query(default=None, alias="status"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[QuizSummaryResponse]:
    return QuizEngineService(db).list_quizzes_admin(
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
        quiz_type=quiz_type,
        status_filter=status_filter,
    )


@router.post(
    "/admin/quizzes",
    response_model=QuizSummaryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_quiz(
    payload: QuizCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> QuizSummaryResponse:
    return QuizEngineService(db).create_quiz(payload, current_user)


@router.patch("/admin/quizzes/{quiz_id}", response_model=QuizSummaryResponse)
def update_admin_quiz(
    quiz_id: uuid.UUID,
    payload: QuizUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> QuizSummaryResponse:
    return QuizEngineService(db).update_quiz(quiz_id, payload, current_user)


@router.post("/admin/quizzes/{quiz_id}/publish", response_model=QuizSummaryResponse)
def publish_admin_quiz(
    quiz_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> QuizSummaryResponse:
    return QuizEngineService(db).publish_quiz(quiz_id, current_user)


@router.get("/quizzes", response_model=list[QuizSummaryResponse])
def list_quizzes(
    subject_id: uuid.UUID | None = Query(default=None),
    chapter_id: uuid.UUID | None = Query(default=None),
    quiz_type: QuizType | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[QuizSummaryResponse]:
    if current_user.role == UserRole.ADMIN:
        return QuizEngineService(db).list_quizzes_admin(
            subject_id=subject_id, quiz_type=quiz_type
        )
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).list_quizzes_student(
        profile=profile,
        subject_id=subject_id,
        chapter_id=chapter_id,
        quiz_type=quiz_type,
    )


@router.get("/quizzes/{quiz_id}", response_model=QuizDetailResponse)
def get_quiz_detail(
    quiz_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuizDetailResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).get_quiz_student(profile=profile, quiz_id=quiz_id)
