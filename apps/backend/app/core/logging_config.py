from __future__ import annotations

from contextvars import ContextVar
from datetime import datetime, timezone
import json
import logging
import re
from typing import Any

request_id_ctx_var: ContextVar[str] = ContextVar("request_id", default="-")

# Patterns that must NEVER appear in application logs
_SECRET_PATTERNS = (
    re.compile(r"(Bearer\s+)[A-Za-z0-9._\-]+", re.IGNORECASE),
    re.compile(r"(password[\"']?\s*[:=]\s*[\"']?)[^\"',\s}]+", re.IGNORECASE),
    re.compile(r"(secret[_-]?key[\"']?\s*[:=]\s*[\"']?)[^\"',\s}]+", re.IGNORECASE),
    re.compile(r"(api[_-]?key[\"']?\s*[:=]\s*[\"']?)[^\"',\s}]+", re.IGNORECASE),
    re.compile(r"\b(?:sk-[A-Za-z0-9]{16,}|AIza[0-9A-Za-z\-_]{20,})\b"),
)


def sanitize_log_text(message: str) -> str:
    cleaned = message
    for pattern in _SECRET_PATTERNS:
        if pattern.groups:
            cleaned = pattern.sub(r"\1[REDACTED]", cleaned)
        else:
            cleaned = pattern.sub("[REDACTED]", cleaned)
    return cleaned


class StructuredJsonFormatter(logging.Formatter):
    """Production-friendly JSON log formatter with request correlation ID and secret redaction."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": getattr(record, "request_id", None) or request_id_ctx_var.get(),
            "message": sanitize_log_text(record.getMessage()),
        }
        for extra_key in (
            "method",
            "path",
            "status_code",
            "duration_ms",
            "client_ip",
            "event",
        ):
            val = getattr(record, extra_key, None)
            if val is not None:
                payload[extra_key] = val

        if record.exc_info:
            payload["exception"] = sanitize_log_text(self.formatException(record.exc_info))
        return json.dumps(payload, default=str)


def configure_logging(*, app_env: str = "development", log_level: str = "INFO") -> None:
    level = getattr(logging, log_level.upper(), logging.INFO)
    root = logging.getLogger()
    root.setLevel(level)

    # Replace existing handlers only once to keep uvicorn / pytest clean
    for handler in list(root.handlers):
        root.removeHandler(handler)

    handler = logging.StreamHandler()
    if app_env.lower() == "production":
        handler.setFormatter(StructuredJsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s [%(name)s] %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
    root.addHandler(handler)

    # Avoid noisy third-party loggers leaking payloads or excessive chatter
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
