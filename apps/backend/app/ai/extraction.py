from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import io
import logging

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.ai.cleaning import clean_page_text

logger = logging.getLogger(__name__)


class PdfExtractionError(RuntimeError):
    """Raised when a PDF is corrupted, unreadable, or yields zero extractable content."""


class OcrBackendError(RuntimeError):
    """Raised when OCR is invoked on a scanned page but fails or is unavailable."""


class OcrBackend(ABC):
    @abstractmethod
    def extract_text_from_image(self, image_bytes: bytes, *, languages: str = "eng+urd") -> str:
        """Run OCR on raw image bytes and return extracted Unicode text."""


class TesseractOcrBackend(OcrBackend):
    """Configurable Tesseract OCR backend supporting English and Urdu language packs."""

    def extract_text_from_image(self, image_bytes: bytes, *, languages: str = "eng+urd") -> str:
        try:
            from PIL import Image
            import pytesseract
        except ImportError as exc:
            raise OcrBackendError(
                "OCR dependencies (pillow / pytesseract) are not installed in the backend environment."
            ) from exc

        try:
            with Image.open(io.BytesIO(image_bytes)) as img:
                text = pytesseract.image_to_string(img, lang=languages)
                return text or ""
        except Exception as exc:
            raise OcrBackendError(
                f"Tesseract OCR failed for languages '{languages}': {type(exc).__name__}: {exc}"
            ) from exc


@dataclass(frozen=True)
class PageExtractionResult:
    page_number: int
    cleaned_text: str
    char_count: int
    used_ocr: bool
    ocr_failed: bool
    has_urdu_script: bool
    has_math_notation: bool
    has_degraded_math_glyphs: bool
    detected_headings: list[str] = field(default_factory=list)
    issue_note: str | None = None


@dataclass(frozen=True)
class DocumentExtractionResult:
    pages: list[PageExtractionResult]
    total_pages: int
    extracted_pages: int
    ocr_pages: int
    scanned_pages_detected: int
    ocr_failed_pages: int
    needs_review: bool
    quality_notes: list[str]
    preview_text: str


class PdfDocumentExtractor:
    """Extracts page-level Unicode text from PDFs with configurable scanned-page OCR."""

    def __init__(
        self,
        *,
        ocr_enabled: bool = False,
        ocr_languages: str = "eng+urd",
        ocr_min_chars_per_page: int = 40,
        ocr_backend: OcrBackend | None = None,
    ) -> None:
        self.ocr_enabled = ocr_enabled
        self.ocr_languages = ocr_languages
        self.ocr_min_chars_per_page = max(10, ocr_min_chars_per_page)
        self.ocr_backend = ocr_backend or TesseractOcrBackend()

    def extract(self, pdf_bytes: bytes) -> DocumentExtractionResult:
        if not pdf_bytes or not pdf_bytes.lstrip().startswith(b"%PDF"):
            raise PdfExtractionError("Uploaded file is not a valid PDF document.")

        reader: PdfReader | None = None
        pdfium_doc = None
        use_pdfium_only = False

        try:
            reader = PdfReader(io.BytesIO(pdf_bytes))
            if reader.is_encrypted:
                try:
                    reader.decrypt("")
                except Exception as exc:
                    # AES-encrypted Punjab textbooks with empty user password require
                    # cryptography for pypdf; fall back to pypdfium2 (PDFium) seamlessly.
                    pdfium_doc = self._open_pdfium(pdf_bytes)
                    if pdfium_doc is not None:
                        use_pdfium_only = True
                        logger.info(
                            "pypdf could not decrypt PDF (%s); falling back to pypdfium2.",
                            type(exc).__name__,
                        )
                    else:
                        raise PdfExtractionError(
                            "PDF document is password-protected and cannot be indexed."
                        ) from exc
            total_pages = len(pdfium_doc) if use_pdfium_only and pdfium_doc is not None else len(reader.pages)
        except PdfExtractionError:
            raise
        except (PdfReadError, Exception) as exc:
            pdfium_doc = self._open_pdfium(pdf_bytes)
            if pdfium_doc is not None:
                use_pdfium_only = True
                total_pages = len(pdfium_doc)
                logger.info(
                    "pypdf failed to read PDF (%s); falling back to pypdfium2.",
                    type(exc).__name__,
                )
            else:
                raise PdfExtractionError(
                    f"Unable to read PDF structure (file may be corrupted): {type(exc).__name__}"
                ) from exc

        if total_pages == 0:
            raise PdfExtractionError("PDF contains zero pages.")

        extracted_pages: list[PageExtractionResult] = []
        quality_notes: list[str] = []
        ocr_pages_count = 0
        scanned_pages_count = 0
        ocr_failed_count = 0
        degraded_math_pages = 0
        high_garbage_pages = 0

        for idx in range(1, total_pages + 1):
            page = None if use_pdfium_only or reader is None else reader.pages[idx - 1]
            if use_pdfium_only and pdfium_doc is not None:
                raw_text = self._extract_pdfium_page_text(pdfium_doc, idx - 1)
            else:
                try:
                    raw_text = page.extract_text() or "" if page is not None else ""
                except Exception as exc:
                    logger.warning("Page %s text extraction failed: %s", idx, exc)
                    raw_text = ""

            metrics = clean_page_text(raw_text)
            used_ocr = False
            ocr_failed = False
            issue_note: str | None = None

            # If pypdf returned sparse text, try PDFium text layer before falling back to OCR
            if not use_pdfium_only and metrics.char_count < self.ocr_min_chars_per_page:
                if pdfium_doc is None:
                    pdfium_doc = self._open_pdfium(pdf_bytes)
                if pdfium_doc is not None:
                    alt_text = self._extract_pdfium_page_text(pdfium_doc, idx - 1)
                    if alt_text:
                        alt_metrics = clean_page_text(alt_text)
                        if alt_metrics.char_count > metrics.char_count:
                            metrics = alt_metrics

            # Detect empty or scanned page
            if metrics.char_count < self.ocr_min_chars_per_page:
                scanned_pages_count += 1
                if self.ocr_enabled and page is not None:
                    ocr_text, ocr_err = self._try_page_ocr(page, page_number=idx)
                    if ocr_err:
                        ocr_failed = True
                        ocr_failed_count += 1
                        issue_note = ocr_err
                    elif ocr_text:
                        ocr_metrics = clean_page_text(ocr_text)
                        if ocr_metrics.char_count > metrics.char_count:
                            metrics = ocr_metrics
                            used_ocr = True
                            ocr_pages_count += 1
                        else:
                            ocr_failed = True
                            ocr_failed_count += 1
                            issue_note = f"Page {idx}: OCR yielded insufficient readable text."
                    else:
                        ocr_failed = True
                        ocr_failed_count += 1
                        issue_note = (
                            f"Page {idx}: Scanned/empty page has no embedded raster images for OCR."
                        )
                else:
                    issue_note = (
                        f"Page {idx}: Low text density ({metrics.char_count} chars); "
                        "may be scanned and OCR is currently disabled."
                    )

            if metrics.has_degraded_math_glyphs:
                degraded_math_pages += 1
            if metrics.replacement_ratio > 0.05:
                high_garbage_pages += 1

            extracted_pages.append(
                PageExtractionResult(
                    page_number=idx,
                    cleaned_text=metrics.cleaned_text,
                    char_count=metrics.char_count,
                    used_ocr=used_ocr,
                    ocr_failed=ocr_failed,
                    has_urdu_script=metrics.has_urdu_script,
                    has_math_notation=metrics.has_math_notation,
                    has_degraded_math_glyphs=metrics.has_degraded_math_glyphs,
                    detected_headings=metrics.detected_headings,
                    issue_note=issue_note,
                )
            )

        usable_pages = [p for p in extracted_pages if p.char_count >= 15]
        if len(usable_pages) == 0:
            if ocr_failed_count > 0:
                raise PdfExtractionError(
                    "Scanned PDF could not be extracted via OCR. Check Tesseract installation "
                    f"and language packs ({self.ocr_languages}), then retry."
                )
            raise PdfExtractionError(
                "No readable text was extracted from this PDF. If this is a scanned textbook, "
                "enable OCR_ENABLED=true with eng+urd language packs or upload a text-selectable PDF."
            )

        needs_review = False
        if ocr_failed_count > 0:
            needs_review = True
            quality_notes.append(
                f"OCR failed or returned low text on {ocr_failed_count}/{total_pages} page(s)."
            )
        if not self.ocr_enabled and scanned_pages_count > 0:
            unextracted_ratio = scanned_pages_count / total_pages
            if unextracted_ratio >= 0.3:
                needs_review = True
            quality_notes.append(
                f"{scanned_pages_count}/{total_pages} page(s) appeared scanned/sparse while OCR is disabled."
            )
        if degraded_math_pages > 0:
            needs_review = True
            quality_notes.append(
                f"Potential mathematical symbol extraction degradation detected on {degraded_math_pages} page(s)."
            )
        if high_garbage_pages > 0:
            needs_review = True
            quality_notes.append(
                f"Garbled Unicode replacement characters detected on {high_garbage_pages} page(s)."
            )

        preview_parts = [
            f"[Page {p.page_number}]\n{p.cleaned_text[:600]}"
            for p in usable_pages[:3]
        ]
        preview_text = "\n\n".join(preview_parts)[:2500]

        if pdfium_doc is not None:
            try:
                pdfium_doc.close()
            except Exception:
                pass

        return DocumentExtractionResult(
            pages=extracted_pages,
            total_pages=total_pages,
            extracted_pages=len(usable_pages),
            ocr_pages=ocr_pages_count,
            scanned_pages_detected=scanned_pages_count,
            ocr_failed_pages=ocr_failed_count,
            needs_review=needs_review,
            quality_notes=quality_notes,
            preview_text=preview_text,
        )

    @staticmethod
    def _open_pdfium(pdf_bytes: bytes):
        try:
            import pypdfium2 as pdfium  # type: ignore

            return pdfium.PdfDocument(pdf_bytes)
        except Exception:
            return None

    @staticmethod
    def _extract_pdfium_page_text(pdfium_doc: object, page_index: int) -> str:
        try:
            page = pdfium_doc[page_index]  # type: ignore[index]
            textpage = page.get_textpage()
            try:
                return textpage.get_text_range() or ""
            finally:
                textpage.close()
                page.close()
        except Exception:
            return ""

    def _try_page_ocr(self, page: object, *, page_number: int) -> tuple[str, str | None]:
        images = getattr(page, "images", None) or []
        if not images:
            return "", f"Page {page_number}: No embedded images available for OCR extraction."

        pieces: list[str] = []
        for img_obj in images:
            raw_bytes = getattr(img_obj, "data", None)
            if not raw_bytes:
                continue
            try:
                text = self.ocr_backend.extract_text_from_image(
                    raw_bytes, languages=self.ocr_languages
                )
                if text and text.strip():
                    pieces.append(text.strip())
            except OcrBackendError as exc:
                return "", f"Page {page_number}: {exc}"

        return "\n".join(pieces).strip(), None
