from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_student
from app.models.user import User
from app.schemas.academic import SubjectResponse
from app.schemas.student import (
    StudentDashboardResponse,
    StudentOnboardingRequest,
    StudentProfileResponse,
    StudentProfileUpdateRequest,
)
from app.services.student_service import StudentService

router = APIRouter(prefix="/students", tags=["Students"])


@router.get("/profile", response_model=StudentProfileResponse)
def get_student_profile(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudentProfileResponse:
    return StudentService(db).get_profile(current_user)


@router.put("/profile", response_model=StudentProfileResponse)
def update_student_profile(
    payload: StudentProfileUpdateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudentProfileResponse:
    return StudentService(db).update_profile(current_user, payload)


@router.post(
    "/onboarding",
    response_model=StudentProfileResponse,
    status_code=status.HTTP_201_CREATED,
)
def complete_student_onboarding(
    payload: StudentOnboardingRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudentProfileResponse:
    return StudentService(db).complete_onboarding(current_user, payload)


@router.get("/dashboard", response_model=StudentDashboardResponse)
def get_student_dashboard(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudentDashboardResponse:
    return StudentService(db).get_dashboard(current_user)


@router.get("/subjects", response_model=list[SubjectResponse])
def get_student_subjects(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[SubjectResponse]:
    return StudentService(db).get_selected_subjects(current_user)
