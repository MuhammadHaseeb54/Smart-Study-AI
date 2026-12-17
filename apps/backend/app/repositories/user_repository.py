from datetime import datetime
import uuid

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, joinedload

from app.core.security import utc_now
from app.models.student import StudentProfile
from app.models.user import PasswordResetToken, RefreshToken, User, UserRole


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: uuid.UUID) -> User | None:
        stmt = (
            select(User)
            .options(joinedload(User.student_profile))
            .where(User.id == user_id)
        )
        return self.db.scalar(stmt)

    def get_by_email(self, email: str) -> User | None:
        stmt = (
            select(User)
            .options(joinedload(User.student_profile))
            .where(func.lower(User.email) == email.strip().lower())
        )
        return self.db.scalar(stmt)

    def create(
        self,
        *,
        full_name: str,
        email: str,
        password_hash: str,
        role: UserRole = UserRole.STUDENT,
        is_verified: bool = False,
    ) -> User:
        user = User(
            full_name=full_name,
            email=email.strip().lower(),
            password_hash=password_hash,
            role=role,
            is_active=True,
            is_verified=is_verified,
        )
        self.db.add(user)
        self.db.flush()
        return user

    def update_user(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user

    # --- Refresh tokens ---
    def create_refresh_token(
        self,
        *,
        user_id: uuid.UUID,
        token_hash: str,
        family_id: uuid.UUID,
        expires_at: datetime,
        remember_me: bool = False,
        device_info: str | None = None,
    ) -> RefreshToken:
        token = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            family_id=family_id,
            expires_at=expires_at,
            remember_me=remember_me,
            device_info=device_info,
        )
        self.db.add(token)
        self.db.flush()
        return token

    def get_refresh_token_by_hash(self, token_hash: str) -> RefreshToken | None:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        return self.db.scalar(stmt)

    def revoke_refresh_token(
        self,
        token: RefreshToken,
        replaced_by_token_id: uuid.UUID | None = None,
    ) -> None:
        token.revoked_at = utc_now()
        if replaced_by_token_id is not None:
            token.replaced_by_token_id = replaced_by_token_id
        self.db.add(token)
        self.db.flush()

    def revoke_token_family(self, family_id: uuid.UUID) -> None:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=utc_now())
        )
        self.db.execute(stmt)
        self.db.flush()

    def revoke_all_user_tokens(self, user_id: uuid.UUID) -> None:
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=utc_now())
        )
        self.db.execute(stmt)
        self.db.flush()

    # --- Password reset tokens ---
    def create_password_reset_token(
        self,
        *,
        user_id: uuid.UUID,
        token_hash: str,
        expires_at: datetime,
    ) -> PasswordResetToken:
        reset_token = PasswordResetToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
        )
        self.db.add(reset_token)
        self.db.flush()
        return reset_token

    def get_password_reset_token_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        stmt = select(PasswordResetToken).where(PasswordResetToken.token_hash == token_hash)
        return self.db.scalar(stmt)

    def invalidate_active_password_reset_tokens(self, user_id: uuid.UUID) -> None:
        stmt = (
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
            )
            .values(used_at=utc_now())
        )
        self.db.execute(stmt)
        self.db.flush()

    # --- Admin queries ---
    def list_students(
        self,
        *,
        search: str | None = None,
        class_id: uuid.UUID | None = None,
        onboarding_completed: bool | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[User]:
        stmt = (
            select(User)
            .options(
                joinedload(User.student_profile).joinedload(StudentProfile.academic_class),
                joinedload(User.student_profile).joinedload(StudentProfile.board),
                joinedload(User.student_profile).joinedload(StudentProfile.academic_session),
                joinedload(User.student_profile).joinedload(StudentProfile.student_subjects),
            )
            .where(User.role == UserRole.STUDENT)
            .order_by(User.created_at.desc())
        )

        if search:
            pattern = f"%{search.strip().lower()}%"
            stmt = stmt.where(
                func.lower(User.full_name).like(pattern) | func.lower(User.email).like(pattern)
            )

        if class_id is not None or onboarding_completed is not None:
            stmt = stmt.outerjoin(StudentProfile, StudentProfile.user_id == User.id)
            if class_id is not None:
                stmt = stmt.where(StudentProfile.class_id == class_id)
            if onboarding_completed is not None:
                if onboarding_completed:
                    stmt = stmt.where(StudentProfile.onboarding_completed.is_(True))
                else:
                    stmt = stmt.where(
                        (StudentProfile.id.is_(None))
                        | (StudentProfile.onboarding_completed.is_(False))
                    )

        stmt = stmt.limit(limit).offset(offset)
        return list(self.db.scalars(stmt).unique().all())

    def count_students(self) -> tuple[int, int, int]:
        total = (
            self.db.scalar(select(func.count(User.id)).where(User.role == UserRole.STUDENT)) or 0
        )
        active = (
            self.db.scalar(
                select(func.count(User.id)).where(
                    User.role == UserRole.STUDENT, User.is_active.is_(True)
                )
            )
            or 0
        )
        onboarded = (
            self.db.scalar(
                select(func.count(StudentProfile.id)).where(
                    StudentProfile.onboarding_completed.is_(True)
                )
            )
            or 0
        )
        return total, active, onboarded
