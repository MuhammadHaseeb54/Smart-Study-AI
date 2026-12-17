from fastapi import APIRouter, Depends, Header, Request, Response, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.rate_limit import ip_rate_limit
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    LoginRequest,
    LogoutRequest,
    MessageResponse,
    RefreshTokenRequest,
    RegisterRequest,
    ResetPasswordRequest,
)
from app.schemas.user import UserResponse
from app.services.auth_service import AuthService, build_user_response

router = APIRouter(prefix="/auth", tags=["Authentication"])

auth_login_limit = ip_rate_limit("auth_login", max_requests=25, window_seconds=60)
auth_register_limit = ip_rate_limit("auth_register", max_requests=20, window_seconds=60)
auth_reset_limit = ip_rate_limit("auth_password_reset", max_requests=15, window_seconds=60)
auth_refresh_limit = ip_rate_limit("auth_refresh", max_requests=40, window_seconds=60)


def _set_auth_cookies(
    response: Response,
    *,
    access_token: str,
    access_max_age: int,
    refresh_token: str,
    refresh_max_age: int,
    remember_me: bool,
) -> None:
    settings = get_settings()
    response.set_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        value=access_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=access_max_age,
        path="/",
    )
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
        max_age=refresh_max_age if remember_me else None,
        path=f"{settings.API_V1_PREFIX}/auth",
    )


def _clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=settings.ACCESS_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        path=f"{settings.API_V1_PREFIX}/auth",
        httponly=True,
        secure=settings.COOKIE_SECURE,
        samesite=settings.COOKIE_SAMESITE,
    )


@router.post(
    "/register",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(auth_register_limit)],
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    x_client_type: str = Header(default="bearer"),
    db: Session = Depends(get_db),
) -> AuthResponse:
    service = AuthService(db)
    device_info = request.headers.get("User-Agent", "")[:250] or None
    auth_resp, access_token, refresh_token, refresh_max_age, remember_me = (
        service.register_student(payload, client_type=x_client_type, device_info=device_info)
    )
    _set_auth_cookies(
        response,
        access_token=access_token,
        access_max_age=auth_resp.expires_in,
        refresh_token=refresh_token,
        refresh_max_age=refresh_max_age,
        remember_me=remember_me,
    )
    return auth_resp


@router.post("/login", response_model=AuthResponse, dependencies=[Depends(auth_login_limit)])
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    x_client_type: str = Header(default="bearer"),
    db: Session = Depends(get_db),
) -> AuthResponse:
    service = AuthService(db)
    device_info = request.headers.get("User-Agent", "")[:250] or None
    auth_resp, access_token, refresh_token, refresh_max_age, remember_me = service.login(
        payload, client_type=x_client_type, device_info=device_info
    )
    _set_auth_cookies(
        response,
        access_token=access_token,
        access_max_age=auth_resp.expires_in,
        refresh_token=refresh_token,
        refresh_max_age=refresh_max_age,
        remember_me=remember_me,
    )
    return auth_resp


@router.post("/refresh", response_model=AuthResponse, dependencies=[Depends(auth_refresh_limit)])
def refresh_token(
    request: Request,
    response: Response,
    payload: RefreshTokenRequest | None = None,
    x_client_type: str = Header(default="bearer"),
    db: Session = Depends(get_db),
) -> AuthResponse:
    settings = get_settings()
    raw_token = (payload.refresh_token if payload else None) or request.cookies.get(
        settings.REFRESH_COOKIE_NAME
    )
    service = AuthService(db)
    device_info = request.headers.get("User-Agent", "")[:250] or None
    auth_resp, access_token, new_refresh, refresh_max_age, remember_me = service.refresh_session(
        raw_token, client_type=x_client_type, device_info=device_info
    )
    _set_auth_cookies(
        response,
        access_token=access_token,
        access_max_age=auth_resp.expires_in,
        refresh_token=new_refresh,
        refresh_max_age=refresh_max_age,
        remember_me=remember_me,
    )
    return auth_resp


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    payload: LogoutRequest | None = None,
    db: Session = Depends(get_db),
) -> MessageResponse:
    settings = get_settings()
    raw_token = (payload.refresh_token if payload else None) or request.cookies.get(
        settings.REFRESH_COOKIE_NAME
    )
    service = AuthService(db)
    service.logout(raw_token)
    _clear_auth_cookies(response)
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return build_user_response(current_user)


@router.post(
    "/forgot-password",
    response_model=ForgotPasswordResponse,
    dependencies=[Depends(auth_reset_limit)],
)
def forgot_password(
    payload: ForgotPasswordRequest,
    db: Session = Depends(get_db),
) -> ForgotPasswordResponse:
    service = AuthService(db)
    return service.request_password_reset(payload)


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    dependencies=[Depends(auth_reset_limit)],
)
def reset_password(
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
) -> MessageResponse:
    service = AuthService(db)
    service.reset_password(payload)
    return MessageResponse(message="Your password has been reset successfully. Please log in.")


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    service = AuthService(db)
    service.change_password(current_user, payload)
    _clear_auth_cookies(response)
    return MessageResponse(message="Password updated successfully. Please sign in again.")
