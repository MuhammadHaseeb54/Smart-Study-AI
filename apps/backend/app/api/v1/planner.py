from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_student
from app.models.user import User
from app.schemas.planner import (
    StudyPlanGenerateRequest,
    StudyPlanRegenerateDayRequest,
    StudyPlanResponse,
    StudyPlanSummaryResponse,
    StudyPlanTaskResponse,
    StudyPreferencesResponse,
    StudyPreferencesUpdateRequest,
    StudySessionFinishRequest,
    StudySessionResponse,
    StudySessionStartRequest,
    StudyTaskCompleteRequest,
    StudyTaskCreateRequest,
    StudyTaskRescheduleRequest,
    StudyTaskUpdateRequest,
)
from app.services.planner_service import PlannerService

router = APIRouter(tags=["Smart Study Planner & Study Sessions"])


# -----------------------------------------------------------------------------
# Study Preferences
# -----------------------------------------------------------------------------
@router.get("/study-preferences", response_model=StudyPreferencesResponse)
def get_study_preferences(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPreferencesResponse:
    return PlannerService(db).get_preferences(current_user)


@router.put("/study-preferences", response_model=StudyPreferencesResponse)
def update_study_preferences(
    payload: StudyPreferencesUpdateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPreferencesResponse:
    return PlannerService(db).update_preferences(current_user, payload)


# -----------------------------------------------------------------------------
# Study Plans
# -----------------------------------------------------------------------------
@router.post(
    "/study-plans/generate",
    response_model=StudyPlanResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_study_plan(
    payload: StudyPlanGenerateRequest | None = None,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanResponse:
    return PlannerService(db).generate_study_plan(
        current_user, payload or StudyPlanGenerateRequest()
    )


@router.get("/study-plans/active", response_model=StudyPlanResponse | None)
def get_active_study_plan(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanResponse | None:
    return PlannerService(db).get_active_plan(current_user)


@router.get("/study-plans", response_model=list[StudyPlanSummaryResponse])
def list_study_plans(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[StudyPlanSummaryResponse]:
    return PlannerService(db).list_plans(current_user)


@router.get("/study-plans/{plan_id}", response_model=StudyPlanResponse)
def get_study_plan(
    plan_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanResponse:
    return PlannerService(db).get_plan_by_id(current_user, plan_id)


@router.post("/study-plans/{plan_id}/pause", response_model=StudyPlanResponse)
def pause_study_plan(
    plan_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanResponse:
    return PlannerService(db).pause_plan(current_user, plan_id)


@router.post("/study-plans/{plan_id}/resume", response_model=StudyPlanResponse)
def resume_study_plan(
    plan_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanResponse:
    return PlannerService(db).resume_plan(current_user, plan_id)


@router.post("/study-plans/{plan_id}/regenerate-day", response_model=StudyPlanResponse)
def regenerate_study_plan_day(
    plan_id: uuid.UUID,
    payload: StudyPlanRegenerateDayRequest | None = None,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanResponse:
    return PlannerService(db).regenerate_day(
        current_user, plan_id, payload or StudyPlanRegenerateDayRequest()
    )


# -----------------------------------------------------------------------------
# Study Tasks
# -----------------------------------------------------------------------------
@router.get("/study-tasks/today", response_model=list[StudyPlanTaskResponse])
def get_today_study_tasks(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[StudyPlanTaskResponse]:
    return PlannerService(db).get_today_tasks(current_user)


@router.post(
    "/study-tasks",
    response_model=StudyPlanTaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_study_task(
    payload: StudyTaskCreateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanTaskResponse:
    return PlannerService(db).create_task(current_user, payload)


@router.patch("/study-tasks/{task_id}", response_model=StudyPlanTaskResponse)
def update_study_task(
    task_id: uuid.UUID,
    payload: StudyTaskUpdateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanTaskResponse:
    return PlannerService(db).update_task(current_user, task_id, payload)


@router.delete("/study-tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_study_task(
    task_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> None:
    PlannerService(db).delete_task(current_user, task_id)


@router.post("/study-tasks/{task_id}/complete", response_model=StudyPlanTaskResponse)
def complete_study_task(
    task_id: uuid.UUID,
    payload: StudyTaskCompleteRequest | None = None,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanTaskResponse:
    return PlannerService(db).complete_task(
        current_user, task_id, payload or StudyTaskCompleteRequest()
    )


@router.post("/study-tasks/{task_id}/skip", response_model=StudyPlanTaskResponse)
def skip_study_task(
    task_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanTaskResponse:
    return PlannerService(db).skip_task(current_user, task_id)


@router.post("/study-tasks/{task_id}/reschedule", response_model=StudyPlanTaskResponse)
def reschedule_study_task(
    task_id: uuid.UUID,
    payload: StudyTaskRescheduleRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyPlanTaskResponse:
    return PlannerService(db).reschedule_task(current_user, task_id, payload)


# -----------------------------------------------------------------------------
# Study Sessions
# -----------------------------------------------------------------------------
@router.post(
    "/study-sessions/start",
    response_model=StudySessionResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_study_session(
    payload: StudySessionStartRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudySessionResponse:
    return PlannerService(db).start_session(current_user, payload)


@router.get("/study-sessions/active", response_model=StudySessionResponse | None)
def get_active_study_session(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudySessionResponse | None:
    return PlannerService(db).get_active_session(current_user)


@router.post("/study-sessions/{session_id}/pause", response_model=StudySessionResponse)
def pause_study_session(
    session_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudySessionResponse:
    return PlannerService(db).pause_session(current_user, session_id)


@router.post("/study-sessions/{session_id}/resume", response_model=StudySessionResponse)
def resume_study_session(
    session_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudySessionResponse:
    return PlannerService(db).resume_session(current_user, session_id)


@router.post("/study-sessions/{session_id}/finish", response_model=StudySessionResponse)
def finish_study_session(
    session_id: uuid.UUID,
    payload: StudySessionFinishRequest | None = None,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudySessionResponse:
    return PlannerService(db).finish_session(
        current_user, session_id, payload or StudySessionFinishRequest()
    )


@router.get("/study-sessions", response_model=list[StudySessionResponse])
def list_study_sessions(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[StudySessionResponse]:
    return PlannerService(db).list_sessions(current_user, limit=limit)
