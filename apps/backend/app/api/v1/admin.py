import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin
from app.models.user import User
from app.schemas.academic import (
    AcademicClassCreate,
    AcademicClassResponse,
    AcademicClassUpdate,
    AcademicSessionCreate,
    AcademicSessionResponse,
    AcademicSessionUpdate,
    AdminDashboardStats,
    AdminStudentSummary,
    EducationBoardCreate,
    EducationBoardResponse,
    EducationBoardUpdate,
    SubjectCreate,
    SubjectResponse,
    SubjectUpdate,
)
from app.schemas.auth import MessageResponse
from app.schemas.user import UserStatusUpdateRequest
from app.services.academic_service import AcademicService

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_admin)],
)


@router.get("/stats", response_model=AdminDashboardStats)
def get_platform_stats(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminDashboardStats:
    return AcademicService(db).get_admin_stats()


@router.get("/students", response_model=list[AdminStudentSummary])
def list_students(
    search: str | None = Query(default=None),
    class_id: uuid.UUID | None = Query(default=None),
    onboarding_completed: bool | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[AdminStudentSummary]:
    return AcademicService(db).list_students(
        search=search,
        class_id=class_id,
        onboarding_completed=onboarding_completed,
        limit=limit,
        offset=offset,
    )


@router.patch("/students/{student_user_id}/status", response_model=AdminStudentSummary)
def update_student_status(
    student_user_id: uuid.UUID,
    payload: UserStatusUpdateRequest,
    db: Session = Depends(get_db),
) -> AdminStudentSummary:
    return AcademicService(db).set_student_active_status(student_user_id, payload.is_active)


# --- Boards ---
@router.get("/boards", response_model=list[EducationBoardResponse])
def admin_list_boards(db: Session = Depends(get_db)) -> list[EducationBoardResponse]:
    return AcademicService(db).list_boards(active_only=False)


@router.post("/boards", response_model=EducationBoardResponse, status_code=status.HTTP_201_CREATED)
def admin_create_board(
    payload: EducationBoardCreate,
    db: Session = Depends(get_db),
) -> EducationBoardResponse:
    return AcademicService(db).create_board(payload)


@router.put("/boards/{board_id}", response_model=EducationBoardResponse)
def admin_update_board(
    board_id: uuid.UUID,
    payload: EducationBoardUpdate,
    db: Session = Depends(get_db),
) -> EducationBoardResponse:
    return AcademicService(db).update_board(board_id, payload)


@router.delete("/boards/{board_id}", response_model=MessageResponse)
def admin_delete_board(
    board_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> MessageResponse:
    AcademicService(db).delete_board(board_id)
    return MessageResponse(message="Education board deleted.")


# --- Classes ---
@router.get("/classes", response_model=list[AcademicClassResponse])
def admin_list_classes(db: Session = Depends(get_db)) -> list[AcademicClassResponse]:
    return AcademicService(db).list_classes(active_only=False)


@router.post("/classes", response_model=AcademicClassResponse, status_code=status.HTTP_201_CREATED)
def admin_create_class(
    payload: AcademicClassCreate,
    db: Session = Depends(get_db),
) -> AcademicClassResponse:
    return AcademicService(db).create_class(payload)


@router.put("/classes/{class_id}", response_model=AcademicClassResponse)
def admin_update_class(
    class_id: uuid.UUID,
    payload: AcademicClassUpdate,
    db: Session = Depends(get_db),
) -> AcademicClassResponse:
    return AcademicService(db).update_class(class_id, payload)


@router.delete("/classes/{class_id}", response_model=MessageResponse)
def admin_delete_class(
    class_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> MessageResponse:
    AcademicService(db).delete_class(class_id)
    return MessageResponse(message="Class deleted.")


# --- Academic Sessions ---
@router.get("/sessions", response_model=list[AcademicSessionResponse])
def admin_list_sessions(db: Session = Depends(get_db)) -> list[AcademicSessionResponse]:
    return AcademicService(db).list_sessions(active_only=False)


@router.post(
    "/sessions", response_model=AcademicSessionResponse, status_code=status.HTTP_201_CREATED
)
def admin_create_session(
    payload: AcademicSessionCreate,
    db: Session = Depends(get_db),
) -> AcademicSessionResponse:
    return AcademicService(db).create_session(payload)


@router.put("/sessions/{session_id}", response_model=AcademicSessionResponse)
def admin_update_session(
    session_id: uuid.UUID,
    payload: AcademicSessionUpdate,
    db: Session = Depends(get_db),
) -> AcademicSessionResponse:
    return AcademicService(db).update_session(session_id, payload)


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
def admin_delete_session(
    session_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> MessageResponse:
    AcademicService(db).delete_session(session_id)
    return MessageResponse(message="Academic session deleted.")


# --- Subjects ---
@router.get("/subjects", response_model=list[SubjectResponse])
def admin_list_subjects(
    class_id: uuid.UUID | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[SubjectResponse]:
    return AcademicService(db).list_subjects(
        class_id=class_id,
        board_id=board_id,
        active_only=False,
    )


@router.post("/subjects", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
def admin_create_subject(
    payload: SubjectCreate,
    db: Session = Depends(get_db),
) -> SubjectResponse:
    return AcademicService(db).create_subject(payload)


@router.put("/subjects/{subject_id}", response_model=SubjectResponse)
def admin_update_subject(
    subject_id: uuid.UUID,
    payload: SubjectUpdate,
    db: Session = Depends(get_db),
) -> SubjectResponse:
    return AcademicService(db).update_subject(subject_id, payload)


@router.delete("/subjects/{subject_id}", response_model=MessageResponse)
def admin_delete_subject(
    subject_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> MessageResponse:
    AcademicService(db).delete_subject(subject_id)
    return MessageResponse(message="Subject deleted.")
