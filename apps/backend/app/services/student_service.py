from datetime import date
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import ensure_utc
from app.models.student import StudentProfile
from app.models.user import User
from app.repositories.academic_repository import AcademicRepository
from app.repositories.student_repository import StudentRepository
from app.repositories.user_repository import UserRepository
from app.schemas.academic import (
    AcademicClassResponse,
    AcademicSessionResponse,
    EducationBoardResponse,
    SubjectResponse,
)
from app.schemas.student import (
    StudentDashboardResponse,
    StudentOnboardingRequest,
    StudentProfileResponse,
    StudentProfileUpdateRequest,
)


class StudentService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.student_repo = StudentRepository(db)
        self.academic_repo = AcademicRepository(db)
        self.user_repo = UserRepository(db)

    def _validate_academic_configuration(
        self,
        *,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        academic_session_id: uuid.UUID | None,
        subject_ids: list[uuid.UUID],
    ) -> None:
        board = self.academic_repo.get_board(board_id)
        if board is None or not board.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected education board is invalid or inactive.",
            )

        academic_class = self.academic_repo.get_class(class_id)
        if academic_class is None or not academic_class.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected class is invalid or inactive.",
            )

        if academic_session_id is not None:
            session = self.academic_repo.get_session(academic_session_id)
            if session is None or not session.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected academic session is invalid or inactive.",
                )

        if not subject_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Please select at least one subject.",
            )

        unique_ids = list(dict.fromkeys(subject_ids))
        found_subjects = self.academic_repo.get_subjects_by_ids(unique_ids)
        if len(found_subjects) != len(unique_ids):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="One or more selected subjects do not exist.",
            )

        for subject in found_subjects:
            if not subject.is_active:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Subject '{subject.name}' is currently inactive.",
                )
            if subject.class_id != class_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Subject '{subject.name}' does not belong to the selected class.",
                )
            if subject.board_id is not None and subject.board_id != board_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Subject '{subject.name}' is not available for the selected education board.",
                )

    def _to_profile_response(self, profile: StudentProfile) -> StudentProfileResponse:
        subjects = sorted(
            [
                SubjectResponse.model_validate(link.subject)
                for link in profile.student_subjects
                if link.subject is not None
            ],
            key=lambda s: s.name,
        )
        return StudentProfileResponse(
            id=profile.id,
            user_id=profile.user_id,
            full_name=profile.user.full_name,
            email=profile.user.email,
            board_id=profile.board_id,
            class_id=profile.class_id,
            academic_session_id=profile.academic_session_id,
            board=EducationBoardResponse.model_validate(profile.board),
            academic_class=AcademicClassResponse.model_validate(profile.academic_class),
            academic_session=(
                AcademicSessionResponse.model_validate(profile.academic_session)
                if profile.academic_session
                else None
            ),
            medium=profile.medium,
            preferred_language=profile.preferred_language,
            target_marks=profile.target_marks,
            daily_study_minutes=profile.daily_study_minutes,
            exam_date=profile.exam_date,
            onboarding_completed=profile.onboarding_completed,
            subjects=subjects,
            created_at=ensure_utc(profile.created_at),
            updated_at=ensure_utc(profile.updated_at),
        )

    def complete_onboarding(
        self, user: User, payload: StudentOnboardingRequest
    ) -> StudentProfileResponse:
        self._validate_academic_configuration(
            board_id=payload.board_id,
            class_id=payload.class_id,
            academic_session_id=payload.academic_session_id,
            subject_ids=payload.subject_ids,
        )

        profile = self.student_repo.get_by_user_id(user.id)
        if profile is None:
            profile = StudentProfile(
                user_id=user.id,
                board_id=payload.board_id,
                class_id=payload.class_id,
                academic_session_id=payload.academic_session_id,
                medium=payload.medium,
                preferred_language=payload.preferred_language,
                target_marks=payload.target_marks,
                daily_study_minutes=payload.daily_study_minutes,
                exam_date=payload.exam_date,
                onboarding_completed=True,
            )
            self.student_repo.save_profile(profile)
        else:
            profile.board_id = payload.board_id
            profile.class_id = payload.class_id
            profile.academic_session_id = payload.academic_session_id
            profile.medium = payload.medium
            profile.preferred_language = payload.preferred_language
            profile.target_marks = payload.target_marks
            profile.daily_study_minutes = payload.daily_study_minutes
            profile.exam_date = payload.exam_date
            profile.onboarding_completed = True
            self.student_repo.save_profile(profile)

        self.student_repo.replace_subjects(profile, payload.subject_ids)
        self.db.commit()

        self.db.expire_all()
        refreshed = self.student_repo.get_by_user_id(user.id)
        assert refreshed is not None
        return self._to_profile_response(refreshed)

    def get_profile(self, user: User) -> StudentProfileResponse:
        profile = self.student_repo.get_by_user_id(user.id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student profile not found. Please complete onboarding first.",
            )
        return self._to_profile_response(profile)

    def update_profile(
        self, user: User, payload: StudentProfileUpdateRequest
    ) -> StudentProfileResponse:
        profile = self.student_repo.get_by_user_id(user.id)
        if profile is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Student profile not found. Please complete onboarding first.",
            )

        updates = payload.model_dump(exclude_unset=True)

        if "full_name" in updates and updates["full_name"] is not None:
            user.full_name = updates["full_name"]
            self.user_repo.update_user(user)

        new_board_id = updates.get("board_id", profile.board_id)
        new_class_id = updates.get("class_id", profile.class_id)
        new_session_id = (
            updates["academic_session_id"]
            if "academic_session_id" in updates
            else profile.academic_session_id
        )
        current_subject_ids = [link.subject_id for link in profile.student_subjects]
        new_subject_ids = (
            updates["subject_ids"] if "subject_ids" in updates else current_subject_ids
        )

        self._validate_academic_configuration(
            board_id=new_board_id,
            class_id=new_class_id,
            academic_session_id=new_session_id,
            subject_ids=new_subject_ids,
        )

        profile.board_id = new_board_id
        profile.class_id = new_class_id
        profile.academic_session_id = new_session_id

        if "medium" in updates and updates["medium"] is not None:
            profile.medium = updates["medium"]
        if "preferred_language" in updates and updates["preferred_language"] is not None:
            profile.preferred_language = updates["preferred_language"]
        if "daily_study_minutes" in updates:
            profile.daily_study_minutes = updates["daily_study_minutes"]
        if "target_marks" in updates:
            profile.target_marks = updates["target_marks"]
        if "exam_date" in updates:
            profile.exam_date = updates["exam_date"]

        self.student_repo.save_profile(profile)
        if "subject_ids" in updates and updates["subject_ids"] is not None:
            self.student_repo.replace_subjects(profile, updates["subject_ids"])

        self.db.commit()
        self.db.expire_all()
        refreshed = self.student_repo.get_by_user_id(user.id)
        assert refreshed is not None
        return self._to_profile_response(refreshed)

    def get_selected_subjects(self, user: User) -> list[SubjectResponse]:
        profile = self.get_profile(user)
        return profile.subjects

    def get_dashboard(self, user: User) -> StudentDashboardResponse:
        profile = self.get_profile(user)
        first_name = user.full_name.strip().split()[0] if user.full_name.strip() else "Student"

        # Calculate meaningful profile completion percentage across core + optional goal fields
        checks = [
            bool(profile.class_id),
            bool(profile.board_id),
            bool(profile.academic_session_id),
            bool(profile.medium),
            bool(profile.preferred_language),
            len(profile.subjects) > 0,
            profile.daily_study_minutes is not None,
            profile.target_marks is not None,
            profile.exam_date is not None,
        ]
        completion_pct = round((sum(1 for item in checks if item) / len(checks)) * 100)

        days_until_exam: int | None = None
        if profile.exam_date is not None:
            delta_days = (profile.exam_date - date.today()).days
            days_until_exam = max(delta_days, 0)

        return StudentDashboardResponse(
            first_name=first_name,
            full_name=profile.full_name,
            email=profile.email,
            onboarding_completed=profile.onboarding_completed,
            profile_completion_percentage=completion_pct,
            academic_class=profile.academic_class,
            board=profile.board,
            academic_session=profile.academic_session,
            medium=profile.medium,
            preferred_language=profile.preferred_language,
            daily_study_minutes=profile.daily_study_minutes,
            target_marks=profile.target_marks,
            exam_date=profile.exam_date,
            days_until_exam=days_until_exam,
            subjects=profile.subjects,
        )
