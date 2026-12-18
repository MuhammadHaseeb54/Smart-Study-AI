from __future__ import annotations

from contextlib import asynccontextmanager
import logging
import time
from typing import Any
import uuid

from fastapi import Depends, FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.database import get_db
from app.core.logging_config import configure_logging, request_id_ctx_var
from app.core.redis import check_redis_health

settings = get_settings()
configure_logging(app_env=settings.APP_ENV, log_level=settings.LOG_LEVEL)
logger = logging.getLogger("smartstudy.api")


def _init_optional_sentry() -> None:
    if not settings.SENTRY_DSN:
        return
    try:
        import sentry_sdk  # type: ignore[import-not-found]

        sentry_sdk.init(
            dsn=settings.SENTRY_DSN,
            environment=settings.APP_ENV,
            traces_sample_rate=0.1,
            send_default_pii=False,
        )
        logger.info("Sentry error monitoring initialized.")
    except ImportError:
        logger.warning("SENTRY_DSN is configured, but sentry-sdk is not installed.")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    runtime_settings = get_settings()
    errors = runtime_settings.validate_for_runtime()
    if errors:
        joined = "; ".join(errors)
        logger.error("Production startup configuration validation failed: %s", joined)
        raise RuntimeError(f"Invalid production configuration: {joined}")
    _init_optional_sentry()
    logger.info(
        "SmartStudy AI API starting up",
        extra={"event": "startup"},
    )
    yield
    logger.info("SmartStudy AI API shutting down", extra={"event": "shutdown"})


_docs_enabled = settings.ENABLE_API_DOCS and not settings.is_production

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description=(
        "SmartStudy AI Production REST API — Authentication, Punjab BISE Academics, "
        "Educational CMS & Digital Library, Smart Study Planner, Multilingual Textbook RAG AI Tutor, "
        "Past Paper Intelligence, Quizzes & Mock Exams, Flashcards, Gamification, and Recommendations."
    ),
    docs_url="/docs" if _docs_enabled else None,
    redoc_url="/redoc" if _docs_enabled else None,
    openapi_url="/openapi.json" if _docs_enabled else None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Client-Type", "X-Request-ID"],
    expose_headers=["X-Request-ID"],
)

_STATE_CHANGING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


@app.middleware("http")
async def security_and_observability_middleware(request: Request, call_next):
    runtime_settings = get_settings()
    req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    token = request_id_ctx_var.set(req_id)
    start = time.perf_counter()

    try:
        # 1. Request payload size guard (protects against oversized JSON / upload DoS)
        content_length_raw = request.headers.get("content-length")
        if content_length_raw:
            try:
                content_length = int(content_length_raw)
            except ValueError:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": "Invalid Content-Length header.", "request_id": req_id},
                )
            content_type = (request.headers.get("content-type") or "").lower()
            max_allowed = (
                runtime_settings.max_upload_bytes + (2 * 1024 * 1024)
                if "multipart/form-data" in content_type
                else runtime_settings.MAX_JSON_BODY_BYTES
            )
            if content_length > max_allowed:
                return JSONResponse(
                    status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                    content={
                        "detail": "Request payload exceeds the allowed size limit.",
                        "request_id": req_id,
                    },
                )

        # 2. CSRF origin verification for cookie-authenticated state-changing browser requests
        if request.method in _STATE_CHANGING_METHODS:
            origin = request.headers.get("origin")
            has_bearer = (request.headers.get("authorization") or "").lower().startswith("bearer ")
            has_auth_cookie = (
                runtime_settings.ACCESS_COOKIE_NAME in request.cookies
                or runtime_settings.REFRESH_COOKIE_NAME in request.cookies
            )
            if origin and has_auth_cookie and not has_bearer:
                normalized_origin = origin.rstrip("/")
                allowed_origins = set(runtime_settings.cors_origins_list)
                req_proto = (request.headers.get("x-forwarded-proto") or request.url.scheme).split(",")[0].strip()
                req_host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(",")[0].strip()
                if req_host:
                    allowed_origins.add(f"{req_proto}://{req_host}")
                if normalized_origin not in allowed_origins:
                    logger.warning(
                        "Blocked cross-origin cookie request",
                        extra={
                            "event": "csrf_origin_blocked",
                            "method": request.method,
                            "path": request.url.path,
                        },
                    )
                    return JSONResponse(
                        status_code=status.HTTP_403_FORBIDDEN,
                        content={"detail": "Origin not permitted for cookie-authenticated request."},
                    )

        response = await call_next(request)
        duration_ms = round((time.perf_counter() - start) * 1000, 2)

        # 3. Hardened HTTP security headers + Request Correlation ID
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if runtime_settings.is_production:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        if request.url.path.startswith(f"{runtime_settings.API_V1_PREFIX}/auth"):
            response.headers["Cache-Control"] = "no-store"
            response.headers["Pragma"] = "no-cache"

        if response.status_code >= 500:
            logger.error(
                "API server error",
                extra={
                    "event": "http_error",
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
            )
        elif response.status_code == 401 and request.url.path.endswith("/auth/login"):
            logger.warning(
                "Authentication failure",
                extra={
                    "event": "auth_login_failed",
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
            )
        elif request.url.path != "/health":
            logger.info(
                "HTTP request completed",
                extra={
                    "event": "http_request",
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                },
            )
        return response
    except Exception:
        duration_ms = round((time.perf_counter() - start) * 1000, 2)
        logger.exception(
            "Unhandled API exception",
            extra={
                "event": "unhandled_exception",
                "method": request.method,
                "path": request.url.path,
                "status_code": 500,
                "duration_ms": duration_ms,
            },
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "An unexpected internal error occurred.",
                "request_id": req_id,
            },
            headers={"X-Request-ID": req_id},
        )
    finally:
        request_id_ctx_var.reset(token)


app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)


@app.get("/", tags=["System"])
def root_status() -> dict[str, str]:
    """Friendly root response confirming the SmartStudy AI backend API is live."""
    return {
        "status": "running",
        "service": "SmartStudy AI Backend API",
        "frontend_url": "http://localhost:3000",
        "health_check": "/health",
        "api_docs": "/docs",
    }


@app.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Reports service and dependency readiness without exposing secrets or internal hosts."""
    runtime_settings = get_settings()
    db_status = "connected"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"

    redis_info = check_redis_health()
    storage_status = (
        "configured" if runtime_settings.STORAGE_PROVIDER in {"local", "s3", "vercel_blob"} else "error"
    )
    overall = "ok" if db_status == "connected" else "degraded"
    return {
        "status": overall,
        "service": runtime_settings.APP_NAME,
        "version": "1.0.0",
        "database": db_status,
        "redis": redis_info["status"],
        "storage": storage_status,
    }
