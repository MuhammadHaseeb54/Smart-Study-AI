import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.academic import (
    AcademicClassResponse,
    AcademicSessionResponse,
    EducationBoardResponse,
    SubjectResponse,
)
from app.services.academic_service import AcademicService

router = APIRouter(prefix="/academics", tags=["Academics"])


@router.get("/boards", response_model=list[EducationBoardResponse])
def list_boards(db: Session = Depends(get_db)) -> list[EducationBoardResponse]:
    return AcademicService(db).list_boards(active_only=True)


@router.get("/classes", response_model=list[AcademicClassResponse])
def list_classes(db: Session = Depends(get_db)) -> list[AcademicClassResponse]:
    return AcademicService(db).list_classes(active_only=True)


@router.get("/sessions", response_model=list[AcademicSessionResponse])
def list_sessions(db: Session = Depends(get_db)) -> list[AcademicSessionResponse]:
    return AcademicService(db).list_sessions(active_only=True)


@router.get("/subjects", response_model=list[SubjectResponse])
def list_subjects(
    class_id: uuid.UUID | None = Query(default=None),
    board_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[SubjectResponse]:
    return AcademicService(db).list_subjects(
        class_id=class_id,
        board_id=board_id,
        active_only=True,
    )
