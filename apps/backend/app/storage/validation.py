from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import re
import uuid

from fastapi import HTTPException, UploadFile, status
from pypdf import PdfReader

from app.core.config import get_settings

ALLOWED_PDF_MIME_TYPES = {"application/pdf", "application/x-pdf", "application/octet-stream"}
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
ALLOWED_IMAGE_MIME_TYPES = {"image/png", "image/jpeg", "image/webp"}
SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
EXECUTABLE_SIGNATURES = (b"MZ", b"\x7fELF", b"#!", b"<?php", b"<script")


@dataclass(frozen=True)
class ValidatedUpload:
    data: bytes
    storage_key: str
    safe_original_filename: str
    file_size: int
    mime_type: str
    total_pages: int | None = None


def sanitize_filename(raw_name: str | None, *, default_ext: str) -> str:
    """Strip paths, null bytes, and unsafe characters from user-supplied filenames."""
    base = Path(raw_name or f"document{default_ext}").name
    base = base.replace("\x00", "").strip()
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip("._")
    if not cleaned:
        cleaned = f"document{default_ext}"
    if not cleaned.lower().endswith(default_ext.lower()):
        cleaned = f"{Path(cleaned).stem}{default_ext}"
    return cleaned[:180]


def _check_not_executable(data: bytes) -> None:
    head = data[:64].lstrip()
    for sig in EXECUTABLE_SIGNATURES:
        if head.startswith(sig):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Executable or script files are strictly prohibited.",
            )


async def validate_pdf_upload(upload: UploadFile, *, folder: str) -> ValidatedUpload:
    settings = get_settings()
    raw_name = upload.filename or ""
    ext = Path(raw_name).suffix.lower()

    if ext != ".pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF (.pdf) documents are allowed.",
        )

    content_type = (upload.content_type or "application/pdf").lower().split(";")[0].strip()
    if content_type not in ALLOWED_PDF_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported MIME type '{content_type}'. Expected application/pdf.",
        )

    max_bytes = settings.max_upload_bytes
    chunks: list[bytes] = []
    total_size = 0
    while True:
        chunk = await upload.read(65536)
        if not chunk:
            break
        total_size += len(chunk)
        if total_size > max_bytes:
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail=f"File exceeds the maximum upload limit of {settings.MAX_UPLOAD_SIZE_MB} MB.",
            )
        chunks.append(chunk)

    data = b"".join(chunks)
    if total_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF file is empty.",
        )

    _check_not_executable(data)

    # Validate PDF file signature (%PDF-)
    if not data[:1024].lstrip().startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file signature. Please upload a valid PDF document.",
        )

    # Verify PDF can be parsed and read page count
    try:
        reader = PdfReader(BytesIO(data), strict=False)
        total_pages = len(reader.pages)
        if total_pages < 1:
            raise ValueError("PDF contains zero pages.")
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded PDF appears to be corrupted or unreadable.",
        ) from exc

    safe_name = sanitize_filename(raw_name, default_ext=".pdf")
    clean_folder = re.sub(r"[^a-z0-9_-]", "", folder.lower()) or "documents"
    storage_key = f"{clean_folder}/{uuid.uuid4().hex}.pdf"

    return ValidatedUpload(
        data=data,
        storage_key=storage_key,
        safe_original_filename=safe_name,
        file_size=total_size,
        mime_type="application/pdf",
        total_pages=total_pages,
    )


async def validate_cover_image_upload(upload: UploadFile) -> ValidatedUpload:
    settings = get_settings()
    raw_name = upload.filename or ""
    ext = Path(raw_name).suffix.lower()

    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cover image must be a PNG, JPG, JPEG, or WEBP file.",
        )

    content_type = (upload.content_type or "").lower().split(";")[0].strip()
    if content_type and content_type not in ALLOWED_IMAGE_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported cover image MIME type.",
        )

    max_bytes = settings.max_cover_image_bytes
    data = await upload.read(max_bytes + 1)
    if not data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded cover image is empty.",
        )
    if len(data) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Cover image exceeds the {settings.MAX_COVER_IMAGE_SIZE_MB} MB limit.",
        )

    _check_not_executable(data)

    # Verify magic bytes match image format
    is_png = data.startswith(b"\x89PNG\r\n\x1a\n")
    is_jpg = data.startswith(b"\xff\xd8\xff")
    is_webp = data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if not (is_png or is_jpg or is_webp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid image file signature. Upload a valid PNG, JPEG, or WEBP image.",
        )

    canonical_mime = "image/png" if is_png else "image/jpeg" if is_jpg else "image/webp"
    canonical_ext = ".png" if is_png else ".jpg" if is_jpg else ".webp"
    safe_name = sanitize_filename(raw_name, default_ext=canonical_ext)
    storage_key = f"covers/{uuid.uuid4().hex}{canonical_ext}"

    return ValidatedUpload(
        data=data,
        storage_key=storage_key,
        safe_original_filename=safe_name,
        file_size=len(data),
        mime_type=canonical_mime,
        total_pages=None,
    )
