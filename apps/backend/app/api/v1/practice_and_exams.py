from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_student
from app.core.rate_limit import rate_limit
from app.models.assessment import AttemptType, QuizType
from app.models.user import User
from app.repositories.student_repository import StudentRepository
from app.schemas.assessment import (
    AnswerSaveRequest,
    AnswerSaveResponse,
    AssessmentHistoryItemResponse,
    AssessmentPerformanceOverviewResponse,
    AssessmentRecommendationResponse,
    AttemptSubmitRequest,
    ChapterAssessmentPerformanceResponse,
    MockTestStartRequest,
    PracticeGenerateAiRequest,
    PracticeStartRequest,
    QuizAttemptActiveResponse,
    QuizAttemptResultResponse,
    QuizSummaryResponse,
    ScheduleRevisionTaskRequest,
    ScheduleRevisionTaskResponse,
    SubjectAssessmentPerformanceResponse,
    TopicAssessmentPerformanceResponse,
)
from app.services.assessment_analytics_service import AssessmentAnalyticsService
from app.services.quiz_engine_service import QuizEngineService

router = APIRouter(tags=["Practice, Mock Examinations & Assessment Analytics"])

ai_generate_rate_limit = rate_limit("ai_question_generate", max_requests=15, window_seconds=60)


def _require_student_profile(db: Session, user: User):
    profile = StudentRepository(db).get_by_user_id(user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete academic onboarding before starting practice or mock examinations.",
        )
    return profile


# ---------------------------------------------------------------------------
# Practice & Quizzes
# ---------------------------------------------------------------------------


@router.post(
    "/practice/generate",
    response_model=QuizAttemptActiveResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(ai_generate_rate_limit)],
)
def generate_ai_practice(
    payload: PracticeGenerateAiRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuizAttemptActiveResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).generate_ai_practice(
        profile=profile, actor=current_user, payload=payload
    )


@router.post(
    "/practice/start",
    response_model=QuizAttemptActiveResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_practice_attempt(
    payload: PracticeStartRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuizAttemptActiveResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).start_practice(profile=profile, payload=payload)


@router.get("/practice/{attempt_id}", response_model=QuizAttemptActiveResponse)
def get_practice_attempt(
    attempt_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuizAttemptActiveResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).get_active_attempt(profile=profile, attempt_id=attempt_id)


@router.post("/practice/{attempt_id}/answers", response_model=AnswerSaveResponse)
def save_practice_answer(
    attempt_id: uuid.UUID,
    payload: AnswerSaveRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AnswerSaveResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).save_answer(
        profile=profile, attempt_id=attempt_id, payload=payload
    )


@router.post("/practice/{attempt_id}/submit", response_model=QuizAttemptResultResponse)
def submit_practice_attempt(
    attempt_id: uuid.UUID,
    payload: AttemptSubmitRequest | None = None,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuizAttemptResultResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).submit_attempt(
        profile=profile, attempt_id=attempt_id, payload=payload
    )


@router.get("/practice/{attempt_id}/result", response_model=QuizAttemptResultResponse)
def get_practice_result(
    attempt_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuizAttemptResultResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).get_attempt_result(profile=profile, attempt_id=attempt_id)


# ---------------------------------------------------------------------------
# Timed Mock Tests
# ---------------------------------------------------------------------------


@router.get("/mock-tests", response_model=list[QuizSummaryResponse])
def list_mock_tests(
    subject_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[QuizSummaryResponse]:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).list_quizzes_student(
        profile=profile, subject_id=subject_id, quiz_type=QuizType.MOCK_EXAM
    )


@router.post(
    "/mock-tests/start",
    response_model=QuizAttemptActiveResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_mock_test(
    payload: MockTestStartRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuizAttemptActiveResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).start_mock_test(profile=profile, payload=payload)


@router.get("/mock-tests/{attempt_id}", response_model=QuizAttemptActiveResponse)
def get_mock_test_attempt(
    attempt_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuizAttemptActiveResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).get_active_attempt(profile=profile, attempt_id=attempt_id)


@router.post("/mock-tests/{attempt_id}/answers", response_model=AnswerSaveResponse)
def save_mock_test_answer(
    attempt_id: uuid.UUID,
    payload: AnswerSaveRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AnswerSaveResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).save_answer(
        profile=profile, attempt_id=attempt_id, payload=payload
    )


@router.post("/mock-tests/{attempt_id}/submit", response_model=QuizAttemptResultResponse)
def submit_mock_test(
    attempt_id: uuid.UUID,
    payload: AttemptSubmitRequest | None = None,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuizAttemptResultResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).submit_attempt(
        profile=profile, attempt_id=attempt_id, payload=payload
    )


@router.get("/mock-tests/{attempt_id}/result", response_model=QuizAttemptResultResponse)
def get_mock_test_result(
    attempt_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> QuizAttemptResultResponse:
    profile = _require_student_profile(db, current_user)
    return QuizEngineService(db).get_attempt_result(profile=profile, attempt_id=attempt_id)


# ---------------------------------------------------------------------------
# Performance Analytics & Study Planner Revision Integration
# ---------------------------------------------------------------------------


@router.get("/assessment/performance", response_model=AssessmentPerformanceOverviewResponse)
def get_assessment_performance(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> AssessmentPerformanceOverviewResponse:
    profile = _require_student_profile(db, current_user)
    return AssessmentAnalyticsService(db).get_performance_overview(profile)


@router.get("/assessment/subjects", response_model=list[SubjectAssessmentPerformanceResponse])
def get_assessment_subjects(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[SubjectAssessmentPerformanceResponse]:
    profile = _require_student_profile(db, current_user)
    return AssessmentAnalyticsService(db).get_subject_performance(profile)


@router.get("/assessment/chapters", response_model=list[ChapterAssessmentPerformanceResponse])
def get_assessment_chapters(
    subject_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[ChapterAssessmentPerformanceResponse]:
    profile = _require_student_profile(db, current_user)
    return AssessmentAnalyticsService(db).get_chapter_performance(
        profile, subject_id=subject_id
    )


@router.get("/assessment/topics", response_model=list[TopicAssessmentPerformanceResponse])
def get_assessment_topics(
    subject_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[TopicAssessmentPerformanceResponse]:
    profile = _require_student_profile(db, current_user)
    return AssessmentAnalyticsService(db).get_topic_performance(
        profile, subject_id=subject_id
    )


@router.get("/assessment/history", response_model=list[AssessmentHistoryItemResponse])
def get_assessment_history(
    subject_id: uuid.UUID | None = Query(default=None),
    attempt_type: AttemptType | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[AssessmentHistoryItemResponse]:
    profile = _require_student_profile(db, current_user)
    return AssessmentAnalyticsService(db).get_history(
        profile, subject_id=subject_id, attempt_type=attempt_type, limit=limit
    )


@router.get("/assessment/recommendations", response_model=list[AssessmentRecommendationResponse])
def get_assessment_recommendations(
    subject_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[AssessmentRecommendationResponse]:
    profile = _require_student_profile(db, current_user)
    return AssessmentAnalyticsService(db).get_recommendations(
        profile, subject_id=subject_id
    )


@router.post(
    "/assessment/recommendations/schedule-task",
    response_model=ScheduleRevisionTaskResponse,
)
def schedule_assessment_revision_task(
    payload: ScheduleRevisionTaskRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> ScheduleRevisionTaskResponse:
    profile = _require_student_profile(db, current_user)
    return AssessmentAnalyticsService(db).schedule_revision_task(profile, payload)
