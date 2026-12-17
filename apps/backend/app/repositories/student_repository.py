import uuid

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from app.models.student import StudentProfile, StudentSubject


class StudentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_user_id(self, user_id: uuid.UUID) -> StudentProfile | None:
        stmt = (
            select(StudentProfile)
            .options(
                joinedload(StudentProfile.user),
                joinedload(StudentProfile.board),
                joinedload(StudentProfile.academic_class),
                joinedload(StudentProfile.academic_session),
                joinedload(StudentProfile.student_subjects).joinedload(StudentSubject.subject),
            )
            .where(StudentProfile.user_id == user_id)
        )
        return self.db.scalar(stmt)

    def save_profile(self, profile: StudentProfile) -> StudentProfile:
        self.db.add(profile)
        self.db.flush()
        return profile

    def replace_subjects(
        self,
        student_profile: StudentProfile,
        subject_ids: list[uuid.UUID],
    ) -> None:
        self.db.execute(
            delete(StudentSubject).where(StudentSubject.student_id == student_profile.id)
        )
        self.db.flush()
        for subject_id in dict.fromkeys(subject_ids):
            self.db.add(
                StudentSubject(student_id=student_profile.id, subject_id=subject_id)
            )
        self.db.flush()
