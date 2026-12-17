from __future__ import annotations

import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.permissions import require_admin
from app.models.assessment import QuestionType
from app.models.user import User, UserRole
from app.repositories.student_repository import StudentRepository
from app.schemas.assessment import (
    AdminPastPaperAnalysisDashboardResponse,
    ChapterDistributionItemResponse,
    PastPaperAnalysisOverviewResponse,
    PastPaperProcessingStatusResponse,
    QuestionAdminResponse,
    QuestionTypeDistributionItemResponse,
    TopicFrequencyItemResponse,
    YearQuestionDistributionItem,
)
from app.services.past_paper_analysis_service import PastPaperAnalysisService
from app.services.past_paper_service import (
    PastPaperProcessingService,
    run_past_paper_job_in_background,
)

router = APIRouter(tags=["Past Paper Intelligence & Analysis"])


def _resolve_analysis_scope(
    *,
    db: Session,
    current_user: User,
    board_id: uuid.UUID | None,
    class_id: uuid.UUID | None,
    subject_id: uuid.UUID | None,
) -> tuple[uuid.UUID, uuid.UUID, list[uuid.UUID] | None]:
    if current_user.role == UserRole.ADMIN:
        if board_id is None or class_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Admin requests must specify board_id and class_id.",
            )
        return board_id, class_id, None

    profile = StudentRepository(db).get_by_user_id(current_user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete academic onboarding before viewing past paper analysis.",
        )
    selected_ids = [
        link.subject_id for link in profile.student_subjects if link.subject is not None
    ]
    if subject_id is not None and selected_ids and subject_id not in selected_ids:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Subject is not in your enrolled academic profile.",
        )
    return profile.board_id, profile.class_id, selected_ids or None


# ---------------------------------------------------------------------------
# Admin Past Paper Processing
# ---------------------------------------------------------------------------


@router.get(
    "/admin/past-papers/analysis-dashboard",
    response_model=AdminPastPaperAnalysisDashboardResponse,
)
def get_admin_past_paper_dashboard(
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    subject_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminPastPaperAnalysisDashboardResponse:
    return PastPaperProcessingService(db).get_admin_dashboard(
        board_id=board_id, class_id=class_id, subject_id=subject_id
    )


@router.post(
    "/admin/past-papers/{paper_id}/process",
    response_model=PastPaperProcessingStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def trigger_past_paper_processing(
    paper_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PastPaperProcessingStatusResponse:
    resp, job_id = PastPaperProcessingService(db).enqueue_processing(
        past_paper_id=paper_id, actor=current_user, is_retry=False
    )
    background_tasks.add_task(run_past_paper_job_in_background, db.get_bind(), job_id)
    return resp


@router.post(
    "/admin/past-papers/{paper_id}/retry-processing",
    response_model=PastPaperProcessingStatusResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def retry_past_paper_processing(
    paper_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PastPaperProcessingStatusResponse:
    resp, job_id = PastPaperProcessingService(db).enqueue_processing(
        past_paper_id=paper_id, actor=current_user, is_retry=True
    )
    background_tasks.add_task(run_past_paper_job_in_background, db.get_bind(), job_id)
    return resp


@router.get(
    "/admin/past-papers/{paper_id}/processing-status",
    response_model=PastPaperProcessingStatusResponse,
)
def get_past_paper_processing_status(
    paper_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PastPaperProcessingStatusResponse:
    return PastPaperProcessingService(db).get_processing_status(paper_id)


@router.get(
    "/admin/past-papers/{paper_id}/extracted-questions",
    response_model=list[QuestionAdminResponse],
)
def get_past_paper_extracted_questions(
    paper_id: uuid.UUID,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[QuestionAdminResponse]:
    return PastPaperProcessingService(db).get_extracted_questions(paper_id)


# ---------------------------------------------------------------------------
# Historical Past Paper Analysis (Student & Admin)
# ---------------------------------------------------------------------------


@router.get(
    "/past-paper-analysis/overview",
    response_model=PastPaperAnalysisOverviewResponse,
)
def get_past_paper_analysis_overview(
    subject_id: uuid.UUID | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    year_from: int | None = Query(default=None, ge=1980, le=2100),
    year_to: int | None = Query(default=None, ge=1980, le=2100),
    question_type: QuestionType | None = Query(default=None),
    paper_ids: list[uuid.UUID] | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PastPaperAnalysisOverviewResponse:
    resolved_board, resolved_class, allowed_subjects = _resolve_analysis_scope(
        db=db,
        current_user=current_user,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
    )
    return PastPaperAnalysisService(db).get_overview(
        board_id=resolved_board,
        class_id=resolved_class,
        subject_id=subject_id,
        subject_ids=allowed_subjects,
        year_from=year_from,
        year_to=year_to,
        paper_ids=paper_ids,
        question_type=question_type,
    )


@router.get(
    "/past-paper-analysis/topic-frequency",
    response_model=list[TopicFrequencyItemResponse],
)
def get_past_paper_topic_frequency(
    subject_id: uuid.UUID | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    year_from: int | None = Query(default=None, ge=1980, le=2100),
    year_to: int | None = Query(default=None, ge=1980, le=2100),
    question_type: QuestionType | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TopicFrequencyItemResponse]:
    resolved_board, resolved_class, allowed_subjects = _resolve_analysis_scope(
        db=db,
        current_user=current_user,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
    )
    return PastPaperAnalysisService(db).get_topic_frequency(
        board_id=resolved_board,
        class_id=resolved_class,
        subject_id=subject_id,
        subject_ids=allowed_subjects,
        year_from=year_from,
        year_to=year_to,
        question_type=question_type,
    )


@router.get(
    "/past-paper-analysis/chapter-distribution",
    response_model=list[ChapterDistributionItemResponse],
)
def get_past_paper_chapter_distribution(
    subject_id: uuid.UUID | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    year_from: int | None = Query(default=None, ge=1980, le=2100),
    year_to: int | None = Query(default=None, ge=1980, le=2100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChapterDistributionItemResponse]:
    resolved_board, resolved_class, allowed_subjects = _resolve_analysis_scope(
        db=db,
        current_user=current_user,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
    )
    return PastPaperAnalysisService(db).get_chapter_distribution(
        board_id=resolved_board,
        class_id=resolved_class,
        subject_id=subject_id,
        subject_ids=allowed_subjects,
        year_from=year_from,
        year_to=year_to,
    )


@router.get(
    "/past-paper-analysis/yearly-trends",
    response_model=list[YearQuestionDistributionItem],
)
def get_past_paper_yearly_trends(
    subject_id: uuid.UUID | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    year_from: int | None = Query(default=None, ge=1980, le=2100),
    year_to: int | None = Query(default=None, ge=1980, le=2100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[YearQuestionDistributionItem]:
    resolved_board, resolved_class, allowed_subjects = _resolve_analysis_scope(
        db=db,
        current_user=current_user,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
    )
    return PastPaperAnalysisService(db).get_yearly_trends(
        board_id=resolved_board,
        class_id=resolved_class,
        subject_id=subject_id,
        subject_ids=allowed_subjects,
        year_from=year_from,
        year_to=year_to,
    )


@router.get(
    "/past-paper-analysis/question-types",
    response_model=list[QuestionTypeDistributionItemResponse],
)
def get_past_paper_question_types(
    subject_id: uuid.UUID | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    year_from: int | None = Query(default=None, ge=1980, le=2100),
    year_to: int | None = Query(default=None, ge=1980, le=2100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[QuestionTypeDistributionItemResponse]:
    resolved_board, resolved_class, allowed_subjects = _resolve_analysis_scope(
        db=db,
        current_user=current_user,
        board_id=board_id,
        class_id=class_id,
        subject_id=subject_id,
    )
    return PastPaperAnalysisService(db).get_question_types(
        board_id=resolved_board,
        class_id=resolved_class,
        subject_id=subject_id,
        subject_ids=allowed_subjects,
        year_from=year_from,
        year_to=year_to,
    )
