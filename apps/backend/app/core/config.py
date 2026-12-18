from functools import lru_cache
import os
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    APP_NAME: str = "SmartStudy AI API"
    APP_ENV: str = "development"
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = (
        "postgresql+psycopg://smartstudy:smartstudy_dev_password@localhost:5432/smartstudy_ai"
    )

    SECRET_KEY: str = Field(
        default="change-this-to-a-long-random-secret-key-at-least-32-chars",
        min_length=32,
    )
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30
    SESSION_REFRESH_TOKEN_EXPIRE_HOURS: int = 24

    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    ACCESS_COOKIE_NAME: str = "smartstudy_access_token"
    REFRESH_COOKIE_NAME: str = "smartstudy_refresh_token"

    REDIS_URL: str = "redis://localhost:6379/0"

    CORS_ORIGINS: str = (
        "http://localhost:3000,http://127.0.0.1:3000,"
        "http://localhost:8081,http://localhost:19006"
    )

    # Development-only seed admin credentials
    ADMIN_FULL_NAME: str = "SmartStudy Admin"
    ADMIN_EMAIL: str | None = None
    ADMIN_PASSWORD: str | None = None

    # Optional SMTP settings for password reset delivery
    SMTP_HOST: str | None = None
    SMTP_PORT: int = 587
    SMTP_USER: str | None = None
    SMTP_PASSWORD: str | None = None
    SMTP_FROM_EMAIL: str = "no-reply@smartstudy.pk"

    # Phase 2: S3-compatible / Vercel Blob / Local File Storage Configuration
    STORAGE_PROVIDER: Literal["local", "s3", "vercel_blob"] = "local"
    LOCAL_STORAGE_PATH: str = "./storage"
    MAX_UPLOAD_SIZE_MB: int = 50
    MAX_COVER_IMAGE_SIZE_MB: int = 5
    SIGNED_URL_EXPIRE_SECONDS: int = 300
    S3_BUCKET_NAME: str | None = None
    S3_REGION: str = "auto"
    S3_ENDPOINT_URL: str | None = None
    S3_ACCESS_KEY_ID: str | None = None
    S3_SECRET_ACCESS_KEY: str | None = None
    BLOB_READ_WRITE_TOKEN: str | None = None
    BLOB_PUBLIC_BASE_URL: str | None = None

    # Phase 4: AI Tutor, RAG, Embeddings, LLM Provider & OCR Configuration
    LLM_PROVIDER: Literal[
        "grounded_local", "gemini", "openai_compatible", "anthropic", "ollama"
    ] = "grounded_local"
    LLM_MODEL: str = "grounded-rag-local-v1"
    LLM_API_KEY: str | None = None
    LLM_BASE_URL: str | None = None
    LLM_TIMEOUT_SECONDS: float = 30.0
    LLM_MAX_RETRIES: int = 2
    LLM_TEMPERATURE: float = 0.2
    LLM_MAX_TOKENS: int = 1200

    EMBEDDING_PROVIDER: Literal[
        "fastembed", "sentence_transformers", "openai_compatible", "local_lexical"
    ] = "fastembed"
    EMBEDDING_MODEL: str = "intfloat/multilingual-e5-small"
    EMBEDDING_DIMENSIONS: int = 384
    EMBEDDING_API_KEY: str | None = None
    EMBEDDING_BASE_URL: str | None = None

    RAG_CHUNK_SIZE_TOKENS: int = 600
    RAG_CHUNK_OVERLAP_TOKENS: int = 100
    RAG_TOP_K: int = 6
    RAG_SIMILARITY_THRESHOLD: float = 0.22
    RAG_HYBRID_SEARCH_ENABLED: bool = True
    RAG_HISTORY_WINDOW_MESSAGES: int = 6
    RAG_MAX_QUERY_CHARS: int = 2000

    OCR_ENABLED: bool = False
    OCR_PROVIDER: Literal["tesseract", "none"] = "tesseract"
    OCR_LANGUAGES: str = "eng+urd"
    OCR_MIN_CHARS_PER_PAGE: int = 40

    # Phase 5: Past Paper Intelligence, Quizzes, Mock Exams & Weak Topic Thresholds
    ASSESSMENT_MIN_WEAK_TOPIC_ATTEMPTS: int = 3
    ASSESSMENT_WEAK_TOPIC_ACCURACY_THRESHOLD: float = 60.0
    ASSESSMENT_TIMER_GRACE_SECONDS: int = 10

    # Phase 6: Fun Learning, Flashcards Spaced Repetition & Gamification
    FLASHCARD_INTERVAL_AGAIN_MINUTES: int = 10
    FLASHCARD_INTERVAL_DIFFICULT_DAYS: int = 1
    FLASHCARD_INTERVAL_GOOD_DAYS: int = 3
    FLASHCARD_INTERVAL_EASY_DAYS: int = 7
    GAMIFICATION_DEFAULT_TIMEZONE: str = "Asia/Karachi"

    # Phase 7: Production Observability, Security & Caching
    LOG_LEVEL: str = "INFO"
    ENABLE_API_DOCS: bool = True
    SENTRY_DSN: str | None = None
    MAX_JSON_BODY_BYTES: int = 2 * 1024 * 1024  # 2 MB for non-upload API requests
    AUTH_RATE_LIMIT_PER_MINUTE: int = 30
    AUTH_LOGIN_RATE_LIMIT_PER_MINUTE: int = 20
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_RECYCLE_SECONDS: int = 1800
    RAG_CACHE_TTL_SECONDS: int = 120

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def max_cover_image_bytes(self) -> int:
        return self.MAX_COVER_IMAGE_SIZE_MB * 1024 * 1024

    @model_validator(mode="after")
    def _apply_serverless_defaults(self) -> "Settings":
        # Vercel Functions have a read-only deployment directory; use /tmp for local fallback storage.
        if os.getenv("VERCEL") and self.STORAGE_PROVIDER == "local" and self.LOCAL_STORAGE_PATH == "./storage":
            self.LOCAL_STORAGE_PATH = "/tmp/smartstudy_storage"
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [origin.strip().rstrip("/") for origin in self.CORS_ORIGINS.split(",") if origin.strip()]
        for env_key in ("VERCEL_URL", "VERCEL_BRANCH_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
            host = (os.getenv(env_key) or "").strip()
            if host:
                origin = host if host.startswith(("http://", "https://")) else f"https://{host}"
                origin = origin.rstrip("/")
                if origin not in origins:
                    origins.append(origin)
        return origins

    @property
    def is_development(self) -> bool:
        return self.APP_ENV.lower() in {"development", "dev", "local", "test"}

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() in {"production", "prod"}

    @property
    def is_smtp_configured(self) -> bool:
        return bool(self.SMTP_HOST and self.SMTP_FROM_EMAIL)

    def validate_for_runtime(self) -> list[str]:
        """Validate critical security and operational settings for production deployments."""
        errors: list[str] = []
        if not self.is_production:
            return errors

        if (
            not self.SECRET_KEY
            or len(self.SECRET_KEY) < 32
            or "change-this" in self.SECRET_KEY.lower()
            or "secret" == self.SECRET_KEY.lower()
        ):
            errors.append(
                "SECRET_KEY must be replaced with a cryptographically strong value (>=32 chars) in production."
            )
        if not self.COOKIE_SECURE:
            errors.append("COOKIE_SECURE must be true in production (HTTPS required).")
        if "*" in self.cors_origins_list or not self.cors_origins_list:
            errors.append("CORS_ORIGINS must specify explicit allowed origins (no wildcard '*') in production.")
        if self.DATABASE_URL.startswith("sqlite"):
            errors.append("SQLite DATABASE_URL is not supported in production; configure PostgreSQL.")
        if self.STORAGE_PROVIDER == "s3" and not (
            self.S3_BUCKET_NAME and self.S3_ACCESS_KEY_ID and self.S3_SECRET_ACCESS_KEY
        ):
            errors.append("S3_BUCKET_NAME, S3_ACCESS_KEY_ID, and S3_SECRET_ACCESS_KEY are required when STORAGE_PROVIDER=s3.")
        if self.STORAGE_PROVIDER == "vercel_blob" and not self.BLOB_READ_WRITE_TOKEN:
            errors.append("BLOB_READ_WRITE_TOKEN is required when STORAGE_PROVIDER=vercel_blob.")
        if self.LLM_PROVIDER in {"gemini", "openai_compatible", "anthropic"} and not self.LLM_API_KEY:
            errors.append(f"LLM_API_KEY is required when LLM_PROVIDER={self.LLM_PROVIDER}.")
        return errors


@lru_cache
def get_settings() -> Settings:
    return Settings()
