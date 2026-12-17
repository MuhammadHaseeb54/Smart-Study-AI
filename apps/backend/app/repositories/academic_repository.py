import uuid

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.academic import AcademicClass, AcademicSession, EducationBoard, Subject
from app.models.student import StudentProfile


class AcademicRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # --- Education Boards ---
    def list_boards(self, *, active_only: bool = True) -> list[EducationBoard]:
        stmt = select(EducationBoard).order_by(EducationBoard.name.asc())
        if active_only:
            stmt = stmt.where(EducationBoard.is_active.is_(True))
        return list(self.db.scalars(stmt).all())

    def get_board(self, board_id: uuid.UUID) -> EducationBoard | None:
        return self.db.get(EducationBoard, board_id)

    def get_board_by_code_or_name(self, code: str, name: str) -> EducationBoard | None:
        stmt = select(EducationBoard).where(
            or_(
                func.lower(EducationBoard.code) == code.strip().lower(),
                func.lower(EducationBoard.name) == name.strip().lower(),
            )
        )
        return self.db.scalar(stmt)

    def create_board(self, board: EducationBoard) -> EducationBoard:
        self.db.add(board)
        self.db.flush()
        return board

    def delete_board(self, board: EducationBoard) -> None:
        self.db.delete(board)
        self.db.flush()

    def count_boards(self) -> tuple[int, int]:
        total = self.db.scalar(select(func.count(EducationBoard.id))) or 0
        active = (
            self.db.scalar(
                select(func.count(EducationBoard.id)).where(EducationBoard.is_active.is_(True))
            )
            or 0
        )
        return total, active

    # --- Academic Classes ---
    def list_classes(self, *, active_only: bool = True) -> list[AcademicClass]:
        stmt = select(AcademicClass).order_by(AcademicClass.grade_number.asc())
        if active_only:
            stmt = stmt.where(AcademicClass.is_active.is_(True))
        return list(self.db.scalars(stmt).all())

    def get_class(self, class_id: uuid.UUID) -> AcademicClass | None:
        return self.db.get(AcademicClass, class_id)

    def get_class_by_name_or_grade(self, name: str, grade_number: int) -> AcademicClass | None:
        stmt = select(AcademicClass).where(
            or_(
                func.lower(AcademicClass.name) == name.strip().lower(),
                AcademicClass.grade_number == grade_number,
            )
        )
        return self.db.scalar(stmt)

    def create_class(self, academic_class: AcademicClass) -> AcademicClass:
        self.db.add(academic_class)
        self.db.flush()
        return academic_class

    def delete_class(self, academic_class: AcademicClass) -> None:
        self.db.delete(academic_class)
        self.db.flush()

    def count_classes(self) -> int:
        return self.db.scalar(select(func.count(AcademicClass.id))) or 0

    def get_students_by_class(self) -> list[tuple[AcademicClass, int]]:
        stmt = (
            select(AcademicClass, func.count(StudentProfile.id))
            .outerjoin(StudentProfile, StudentProfile.class_id == AcademicClass.id)
            .group_by(AcademicClass.id)
            .order_by(AcademicClass.grade_number.asc())
        )
        return [(row[0], int(row[1])) for row in self.db.execute(stmt).all()]

    # --- Academic Sessions ---
    def list_sessions(self, *, active_only: bool = True) -> list[AcademicSession]:
        stmt = select(AcademicSession).order_by(AcademicSession.name.desc())
        if active_only:
            stmt = stmt.where(AcademicSession.is_active.is_(True))
        return list(self.db.scalars(stmt).all())

    def get_session(self, session_id: uuid.UUID) -> AcademicSession | None:
        return self.db.get(AcademicSession, session_id)

    def get_session_by_name(self, name: str) -> AcademicSession | None:
        stmt = select(AcademicSession).where(
            func.lower(AcademicSession.name) == name.strip().lower()
        )
        return self.db.scalar(stmt)

    def create_session(self, session: AcademicSession) -> AcademicSession:
        self.db.add(session)
        self.db.flush()
        return session

    def delete_session(self, session: AcademicSession) -> None:
        self.db.delete(session)
        self.db.flush()

    def count_sessions(self) -> int:
        return self.db.scalar(select(func.count(AcademicSession.id))) or 0

    # --- Subjects ---
    def list_subjects(
        self,
        *,
        class_id: uuid.UUID | None = None,
        board_id: uuid.UUID | None = None,
        active_only: bool = True,
    ) -> list[Subject]:
        stmt = select(Subject).order_by(Subject.name.asc())
        if active_only:
            stmt = stmt.where(Subject.is_active.is_(True))
        if class_id is not None:
            stmt = stmt.where(Subject.class_id == class_id)
        if board_id is not None:
            stmt = stmt.where(or_(Subject.board_id.is_(None), Subject.board_id == board_id))
        return list(self.db.scalars(stmt).all())

    def get_subject(self, subject_id: uuid.UUID) -> Subject | None:
        return self.db.get(Subject, subject_id)

    def get_subjects_by_ids(self, subject_ids: list[uuid.UUID]) -> list[Subject]:
        if not subject_ids:
            return []
        stmt = select(Subject).where(Subject.id.in_(subject_ids))
        return list(self.db.scalars(stmt).all())

    def find_duplicate_subject(
        self,
        *,
        class_id: uuid.UUID,
        board_id: uuid.UUID | None,
        name: str,
        exclude_id: uuid.UUID | None = None,
    ) -> Subject | None:
        stmt = select(Subject).where(
            Subject.class_id == class_id,
            func.lower(Subject.name) == name.strip().lower(),
        )
        if board_id is None:
            stmt = stmt.where(Subject.board_id.is_(None))
        else:
            stmt = stmt.where(Subject.board_id == board_id)
        if exclude_id is not None:
            stmt = stmt.where(Subject.id != exclude_id)
        return self.db.scalar(stmt)

    def create_subject(self, subject: Subject) -> Subject:
        self.db.add(subject)
        self.db.flush()
        return subject

    def delete_subject(self, subject: Subject) -> None:
        self.db.delete(subject)
        self.db.flush()

    def count_subjects(self) -> int:
        return self.db.scalar(select(func.count(Subject.id))) or 0

    def has_students_for_board(self, board_id: uuid.UUID) -> bool:
        count = (
            self.db.scalar(
                select(func.count(StudentProfile.id)).where(StudentProfile.board_id == board_id)
            )
            or 0
        )
        return count > 0

    def has_students_for_class(self, class_id: uuid.UUID) -> bool:
        count = (
            self.db.scalar(
                select(func.count(StudentProfile.id)).where(StudentProfile.class_id == class_id)
            )
            or 0
        )
        return count > 0
