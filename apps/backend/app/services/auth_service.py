from datetime import timedelta
import logging
import smtplib
from email.message import EmailMessage
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    ensure_utc,
    generate_opaque_token,
    hash_password,
    hash_token,
    needs_password_rehash,
    utc_now,
    verify_password,
)
from app.models.user import User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.schemas.user import UserResponse

logger = logging.getLogger(__name__)


def build_user_response(user: User) -> UserResponse:
    onboarding_completed = bool(
        user.student_profile and user.student_profile.onboarding_completed
    )
    return UserResponse(
        id=user.id,
        full_name=user.full_name,
        email=user.email,
        role=user.role,
        is_active=user.is_active,
        is_verified=user.is_verified,
        onboarding_completed=onboarding_completed,
        created_at=ensure_utc(user.created_at),
        updated_at=ensure_utc(user.updated_at),
    )


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)
        self.settings = get_settings()

    def _issue_session_tokens(
        self,
        *,
        user: User,
        remember_me: bool,
        client_type: str,
        family_id: uuid.UUID | None = None,
        device_info: str | None = None,
    ) -> tuple[AuthResponse, str, str, int]:
        access_token, expires_in = create_access_token(user.id, user.role.value)
        raw_refresh_token = generate_opaque_token()
        refresh_hash = hash_token(raw_refresh_token)
        token_family = family_id or uuid.uuid4()

        if remember_me:
            refresh_delta = timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS)
        else:
            refresh_delta = timedelta(hours=self.settings.SESSION_REFRESH_TOKEN_EXPIRE_HOURS)

        refresh_expires_at = utc_now() + refresh_delta
        refresh_max_age = int(refresh_delta.total_seconds())

        self.repo.create_refresh_token(
            user_id=user.id,
            token_hash=refresh_hash,
            family_id=token_family,
            expires_at=refresh_expires_at,
            remember_me=remember_me,
            device_info=device_info,
        )

        is_cookie_client = client_type.lower() == "web"
        auth_response = AuthResponse(
            user=build_user_response(user),
            token_type="cookie" if is_cookie_client else "bearer",
            expires_in=expires_in,
            access_token=None if is_cookie_client else access_token,
            refresh_token=None if is_cookie_client else raw_refresh_token,
        )
        return auth_response, access_token, raw_refresh_token, refresh_max_age

    def register_student(
        self,
        payload: RegisterRequest,
        *,
        client_type: str = "bearer",
        device_info: str | None = None,
    ) -> tuple[AuthResponse, str, str, int, bool]:
        existing = self.repo.get_by_email(str(payload.email))
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email address already exists.",
            )

        user = self.repo.create(
            full_name=payload.full_name,
            email=str(payload.email),
            password_hash=hash_password(payload.password),
            role=UserRole.STUDENT,
            is_verified=False,
        )
        auth_response, access_token, raw_refresh, refresh_max_age = self._issue_session_tokens(
            user=user,
            remember_me=True,
            client_type=client_type,
            device_info=device_info,
        )
        self.db.commit()
        return auth_response, access_token, raw_refresh, refresh_max_age, True

    def login(
        self,
        payload: LoginRequest,
        *,
        client_type: str = "bearer",
        device_info: str | None = None,
    ) -> tuple[AuthResponse, str, str, int, bool]:
        user = self.repo.get_by_email(str(payload.email))
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email address or password.",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Your account has been deactivated. Please contact support.",
            )

        if needs_password_rehash(user.password_hash):
            user.password_hash = hash_password(payload.password)
            self.repo.update_user(user)

        auth_response, access_token, raw_refresh, refresh_max_age = self._issue_session_tokens(
            user=user,
            remember_me=payload.remember_me,
            client_type=client_type,
            device_info=device_info,
        )
        self.db.commit()
        return auth_response, access_token, raw_refresh, refresh_max_age, payload.remember_me

    def refresh_session(
        self,
        raw_refresh_token: str | None,
        *,
        client_type: str = "bearer",
        device_info: str | None = None,
    ) -> tuple[AuthResponse, str, str, int, bool]:
        if not raw_refresh_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token is missing.",
            )

        token_hash = hash_token(raw_refresh_token)
        stored_token = self.repo.get_refresh_token_by_hash(token_hash)

        if stored_token is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token.",
            )

        # Reuse detection: if a previously rotated/revoked token is replayed, revoke entire family.
        if stored_token.revoked_at is not None:
            self.repo.revoke_token_family(stored_token.family_id)
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has already been revoked. Please sign in again.",
            )

        if ensure_utc(stored_token.expires_at) <= utc_now():
            self.repo.revoke_refresh_token(stored_token)
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token has expired. Please sign in again.",
            )

        user = self.repo.get_by_id(stored_token.user_id)
        if user is None or not user.is_active:
            self.repo.revoke_token_family(stored_token.family_id)
            self.db.commit()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User account is inactive or no longer exists.",
            )

        remember_me = stored_token.remember_me
        access_token, expires_in = create_access_token(user.id, user.role.value)
        new_raw_refresh = generate_opaque_token()
        new_refresh_hash = hash_token(new_raw_refresh)

        if remember_me:
            refresh_delta = timedelta(days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS)
        else:
            refresh_delta = timedelta(hours=self.settings.SESSION_REFRESH_TOKEN_EXPIRE_HOURS)

        new_refresh = self.repo.create_refresh_token(
            user_id=user.id,
            token_hash=new_refresh_hash,
            family_id=stored_token.family_id,
            expires_at=utc_now() + refresh_delta,
            remember_me=remember_me,
            device_info=device_info or stored_token.device_info,
        )
        self.repo.revoke_refresh_token(stored_token, replaced_by_token_id=new_refresh.id)
        self.db.commit()

        is_cookie_client = client_type.lower() == "web"
        auth_response = AuthResponse(
            user=build_user_response(user),
            token_type="cookie" if is_cookie_client else "bearer",
            expires_in=expires_in,
            access_token=None if is_cookie_client else access_token,
            refresh_token=None if is_cookie_client else new_raw_refresh,
        )
        return (
            auth_response,
            access_token,
            new_raw_refresh,
            int(refresh_delta.total_seconds()),
            remember_me,
        )

    def logout(self, raw_refresh_token: str | None) -> None:
        if raw_refresh_token:
            stored_token = self.repo.get_refresh_token_by_hash(hash_token(raw_refresh_token))
            if stored_token is not None:
                self.repo.revoke_token_family(stored_token.family_id)
                self.db.commit()

    def request_password_reset(self, payload: ForgotPasswordRequest) -> ForgotPasswordResponse:
        generic_msg = (
            "If an account with that email exists, password reset instructions have been prepared."
        )
        user = self.repo.get_by_email(str(payload.email))
        if user is None or not user.is_active:
            return ForgotPasswordResponse(
                message=generic_msg,
                email_delivery_configured=self.settings.is_smtp_configured,
                dev_reset_token=None,
            )

        self.repo.invalidate_active_password_reset_tokens(user.id)
        raw_reset_token = generate_opaque_token()
        self.repo.create_password_reset_token(
            user_id=user.id,
            token_hash=hash_token(raw_reset_token),
            expires_at=utc_now() + timedelta(minutes=30),
        )
        self.db.commit()

        if self.settings.is_smtp_configured:
            self._send_reset_email(user.email, raw_reset_token)
            return ForgotPasswordResponse(
                message=generic_msg,
                email_delivery_configured=True,
                dev_reset_token=None,
            )

        if self.settings.is_development:
            logger.info("Development password reset token generated for %s", user.email)
            return ForgotPasswordResponse(
                message=(
                    "SMTP email delivery is not configured in this local environment. "
                    "Use the development reset token below to complete your password reset."
                ),
                email_delivery_configured=False,
                dev_reset_token=raw_reset_token,
            )

        return ForgotPasswordResponse(
            message=generic_msg,
            email_delivery_configured=False,
            dev_reset_token=None,
        )

    def reset_password(self, payload: ResetPasswordRequest) -> None:
        stored = self.repo.get_password_reset_token_by_hash(hash_token(payload.token))
        if stored is None or stored.used_at is not None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password reset token is invalid or has already been used.",
            )

        if ensure_utc(stored.expires_at) <= utc_now():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Password reset token has expired. Please request a new one.",
            )

        user = self.repo.get_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Account associated with this token is not active.",
            )

        user.password_hash = hash_password(payload.new_password)
        stored.used_at = utc_now()
        self.repo.update_user(user)
        self.repo.revoke_all_user_tokens(user.id)
        self.db.commit()

    def change_password(self, user: User, payload: ChangePasswordRequest) -> None:
        if not verify_password(payload.current_password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect.",
            )
        if payload.current_password == payload.new_password:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different from your current password.",
            )
        user.password_hash = hash_password(payload.new_password)
        self.repo.update_user(user)
        self.repo.revoke_all_user_tokens(user.id)
        self.db.commit()

    def _send_reset_email(self, recipient: str, token: str) -> None:
        if not self.settings.SMTP_HOST:
            return
        msg = EmailMessage()
        msg["Subject"] = "SmartStudy AI — Reset Your Password"
        msg["From"] = self.settings.SMTP_FROM_EMAIL
        msg["To"] = recipient
        msg.set_content(
            "You requested a password reset for your SmartStudy AI account.\n\n"
            f"Reset token: {token}\n\n"
            "This token expires in 30 minutes. If you did not request this, ignore this email."
        )
        try:
            with smtplib.SMTP(self.settings.SMTP_HOST, self.settings.SMTP_PORT, timeout=10) as smtp:
                smtp.starttls()
                if self.settings.SMTP_USER and self.settings.SMTP_PASSWORD:
                    smtp.login(self.settings.SMTP_USER, self.settings.SMTP_PASSWORD)
                smtp.send_message(msg)
        except Exception as exc:
            logger.error("Failed to send password reset email: %s", exc)
