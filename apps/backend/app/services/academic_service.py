import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import ensure_utc
from app.models.academic import AcademicClass, AcademicSession, EducationBoard, Subject
from app.models.user import UserRole
from app.repositories.academic_repository import AcademicRepository
from app.repositories.user_repository import UserRepository
from app.schemas.academic import (
    AcademicClassCreate,
    AcademicClassResponse,
    AcademicClassUpdate,
    AcademicSessionCreate,
    AcademicSessionResponse,
    AcademicSessionUpdate,
    AdminDashboardStats,
    AdminStudentSummary,
    ClassStudentCount,
    EducationBoardCreate,
    EducationBoardResponse,
    EducationBoardUpdate,
    SubjectCreate,
    SubjectResponse,
    SubjectUpdate,
)


class AcademicService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AcademicRepository(db)
        self.user_repo = UserRepository(db)

    # --- Public / Academic Lookups ---
    def list_boards(self, *, active_only: bool = True) -> list[EducationBoardResponse]:
        return [
            EducationBoardResponse.model_validate(b)
            for b in self.repo.list_boards(active_only=active_only)
        ]

    def list_classes(self, *, active_only: bool = True) -> list[AcademicClassResponse]:
        return [
            AcademicClassResponse.model_validate(c)
            for c in self.repo.list_classes(active_only=active_only)
        ]

    def list_sessions(self, *, active_only: bool = True) -> list[AcademicSessionResponse]:
        return [
            AcademicSessionResponse.model_validate(s)
            for s in self.repo.list_sessions(active_only=active_only)
        ]

    def list_subjects(
        self,
        *,
        class_id: uuid.UUID | None = None,
        board_id: uuid.UUID | None = None,
        active_only: bool = True,
    ) -> list[SubjectResponse]:
        if class_id is not None and self.repo.get_class(class_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected class was not found.",
            )
        if board_id is not None and self.repo.get_board(board_id) is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Selected education board was not found.",
            )
        subjects = self.repo.list_subjects(
            class_id=class_id, board_id=board_id, active_only=active_only
        )
        return [SubjectResponse.model_validate(s) for s in subjects]

    # --- Admin Boards CRUD ---
    def create_board(self, payload: EducationBoardCreate) -> EducationBoardResponse:
        if self.repo.get_board_by_code_or_name(payload.code, payload.name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An education board with this name or code already exists.",
            )
        board = EducationBoard(
            name=payload.name,
            code=payload.code,
            authority_type=payload.authority_type,
            is_active=payload.is_active,
        )
        self.repo.create_board(board)
        self.db.commit()
        return EducationBoardResponse.model_validate(board)

    def update_board(
        self, board_id: uuid.UUID, payload: EducationBoardUpdate
    ) -> EducationBoardResponse:
        board = self.repo.get_board(board_id)
        if board is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Board not found.")

        updates = payload.model_dump(exclude_unset=True)
        new_code = updates.get("code", board.code)
        new_name = updates.get("name", board.name)
        duplicate = self.repo.get_board_by_code_or_name(new_code, new_name)
        if duplicate is not None and duplicate.id != board.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another education board already uses this name or code.",
            )

        for field, value in updates.items():
            setattr(board, field, value)
        self.db.commit()
        return EducationBoardResponse.model_validate(board)

    def delete_board(self, board_id: uuid.UUID) -> None:
        board = self.repo.get_board(board_id)
        if board is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Board not found.")
        if self.repo.has_students_for_board(board_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete a board currently assigned to student profiles. Deactivate it instead.",
            )
        self.repo.delete_board(board)
        self.db.commit()

    # --- Admin Classes CRUD ---
    def create_class(self, payload: AcademicClassCreate) -> AcademicClassResponse:
        if self.repo.get_class_by_name_or_grade(payload.name, payload.grade_number):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A class with this name or grade number already exists.",
            )
        academic_class = AcademicClass(
            name=payload.name.strip(),
            grade_number=payload.grade_number,
            is_active=payload.is_active,
        )
        self.repo.create_class(academic_class)
        self.db.commit()
        return AcademicClassResponse.model_validate(academic_class)

    def update_class(
        self, class_id: uuid.UUID, payload: AcademicClassUpdate
    ) -> AcademicClassResponse:
        academic_class = self.repo.get_class(class_id)
        if academic_class is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found.")

        updates = payload.model_dump(exclude_unset=True)
        new_name = updates.get("name", academic_class.name)
        new_grade = updates.get("grade_number", academic_class.grade_number)
        duplicate = self.repo.get_class_by_name_or_grade(new_name, new_grade)
        if duplicate is not None and duplicate.id != academic_class.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another class already uses this name or grade number.",
            )

        for field, value in updates.items():
            setattr(academic_class, field, value)
        self.db.commit()
        return AcademicClassResponse.model_validate(academic_class)

    def delete_class(self, class_id: uuid.UUID) -> None:
        academic_class = self.repo.get_class(class_id)
        if academic_class is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found.")
        if self.repo.has_students_for_class(class_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot delete a class currently assigned to student profiles. Deactivate it instead.",
            )
        self.repo.delete_class(academic_class)
        self.db.commit()

    # --- Admin Sessions CRUD ---
    def create_session(self, payload: AcademicSessionCreate) -> AcademicSessionResponse:
        if self.repo.get_session_by_name(payload.name):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An academic session with this name already exists.",
            )
        session = AcademicSession(
            name=payload.name.strip(),
            start_date=payload.start_date,
            end_date=payload.end_date,
            is_active=payload.is_active,
        )
        self.repo.create_session(session)
        self.db.commit()
        return AcademicSessionResponse.model_validate(session)

    def update_session(
        self, session_id: uuid.UUID, payload: AcademicSessionUpdate
    ) -> AcademicSessionResponse:
        session = self.repo.get_session(session_id)
        if session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Academic session not found."
            )

        updates = payload.model_dump(exclude_unset=True)
        new_name = updates.get("name", session.name)
        duplicate = self.repo.get_session_by_name(new_name)
        if duplicate is not None and duplicate.id != session.id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another academic session already uses this name.",
            )

        start = updates.get("start_date", session.start_date)
        end = updates.get("end_date", session.end_date)
        if start and end and end < start:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="End date cannot be earlier than start date.",
            )

        for field, value in updates.items():
            setattr(session, field, value)
        self.db.commit()
        return AcademicSessionResponse.model_validate(session)

    def delete_session(self, session_id: uuid.UUID) -> None:
        session = self.repo.get_session(session_id)
        if session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Academic session not found."
            )
        self.repo.delete_session(session)
        self.db.commit()

    # --- Admin Subjects CRUD ---
    def create_subject(self, payload: SubjectCreate) -> SubjectResponse:
        if self.repo.get_class(payload.class_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found.")
        if payload.board_id is not None and self.repo.get_board(payload.board_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Board not found.")

        duplicate = self.repo.find_duplicate_subject(
            class_id=payload.class_id, board_id=payload.board_id, name=payload.name
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="This subject already exists for the selected class and board configuration.",
            )

        subject = Subject(
            class_id=payload.class_id,
            board_id=payload.board_id,
            name=payload.name,
            code=payload.code,
            is_active=payload.is_active,
        )
        self.repo.create_subject(subject)
        self.db.commit()
        return SubjectResponse.model_validate(subject)

    def update_subject(
        self, subject_id: uuid.UUID, payload: SubjectUpdate
    ) -> SubjectResponse:
        subject = self.repo.get_subject(subject_id)
        if subject is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")

        updates = payload.model_dump(exclude_unset=True)
        clear_board = updates.pop("clear_board_id", False)

        new_class_id = updates.get("class_id", subject.class_id)
        new_board_id = None if clear_board else updates.get("board_id", subject.board_id)
        new_name = updates.get("name", subject.name)

        if self.repo.get_class(new_class_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class not found.")
        if new_board_id is not None and self.repo.get_board(new_board_id) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Board not found.")

        duplicate = self.repo.find_duplicate_subject(
            class_id=new_class_id,
            board_id=new_board_id,
            name=new_name,
            exclude_id=subject.id,
        )
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Another subject with this name already exists for this class and board.",
            )

        for field, value in updates.items():
            setattr(subject, field, value)
        if clear_board:
            subject.board_id = None
        self.db.commit()
        return SubjectResponse.model_validate(subject)

    def delete_subject(self, subject_id: uuid.UUID) -> None:
        subject = self.repo.get_subject(subject_id)
        if subject is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")
        self.repo.delete_subject(subject)
        self.db.commit()

    # --- Admin Dashboard & Students ---
    def _to_student_summary(self, user) -> AdminStudentSummary:
        profile = user.student_profile
        return AdminStudentSummary(
            id=user.id,
            full_name=user.full_name,
            email=user.email,
            is_active=user.is_active,
            is_verified=user.is_verified,
            onboarding_completed=bool(profile and profile.onboarding_completed),
            class_name=profile.academic_class.name if profile and profile.academic_class else None,
            board_name=profile.board.name if profile and profile.board else None,
            session_name=(
                profile.academic_session.name if profile and profile.academic_session else None
            ),
            subjects_count=len(profile.student_subjects) if profile else 0,
            created_at=ensure_utc(user.created_at),
        )

    def get_admin_stats(self) -> AdminDashboardStats:
        total_students, active_students, onboarded_students = self.user_repo.count_students()
        total_boards, active_boards = self.repo.count_boards()
        students_by_class = [
            ClassStudentCount(
                class_id=cls.id,
                class_name=cls.name,
                grade_number=cls.grade_number,
                student_count=count,
            )
            for cls, count in self.repo.get_students_by_class()
        ]
        recent_users = self.user_repo.list_students(limit=8, offset=0)
        return AdminDashboardStats(
            total_students=total_students,
            active_students=active_students,
            onboarded_students=onboarded_students,
            total_boards=total_boards,
            active_boards=active_boards,
            total_classes=self.repo.count_classes(),
            total_sessions=self.repo.count_sessions(),
            total_subjects=self.repo.count_subjects(),
            students_by_class=students_by_class,
            recent_students=[self._to_student_summary(u) for u in recent_users],
        )

    def list_students(
        self,
        *,
        search: str | None = None,
        class_id: uuid.UUID | None = None,
        onboarding_completed: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[AdminStudentSummary]:
        users = self.user_repo.list_students(
            search=search,
            class_id=class_id,
            onboarding_completed=onboarding_completed,
            limit=limit,
            offset=offset,
        )
        return [self._to_student_summary(u) for u in users]

    def set_student_active_status(
        self, student_user_id: uuid.UUID, is_active: bool
    ) -> AdminStudentSummary:
        user = self.user_repo.get_by_id(student_user_id)
        if user is None or user.role != UserRole.STUDENT:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Student account not found."
            )
        user.is_active = is_active
        self.user_repo.update_user(user)
        if not is_active:
            self.user_repo.revoke_all_user_tokens(user.id)
        self.db.commit()
        refreshed = self.user_repo.list_students(search=user.email, limit=1)
        return self._to_student_summary(refreshed[0] if refreshed else user)
