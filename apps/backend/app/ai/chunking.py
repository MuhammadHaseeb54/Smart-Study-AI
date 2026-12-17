from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
import uuid

from app.ai.cleaning import is_likely_heading
from app.ai.extraction import PageExtractionResult

# Split on English and Urdu sentence endings without breaking decimals (e.g. 9.8 m/s^2)
SENTENCE_SPLIT_PATTERN = re.compile(r"(?<=[.!?؟۔])\s+(?=[A-Z0-9\u0600-\u06FF\"'(])")


@dataclass(frozen=True)
class ChapterSpan:
    chapter_id: uuid.UUID
    chapter_number: str
    title: str
    start_page: int | None
    end_page: int | None


@dataclass(frozen=True)
class ChunkDraft:
    chunk_index: int
    chapter_id: uuid.UUID | None
    chapter_title: str | None
    page_start: int | None
    page_end: int | None
    section_heading: str | None
    chunk_text: str
    token_count: int
    content_hash: str


def estimate_token_count(text: str) -> int:
    """Fast multilingual token estimator (handles both English words and Urdu script)."""
    if not text:
        return 0
    words = text.split()
    # BPE / SentencePiece typically produces ~1.3 tokens per English/Urdu whitespace word
    return max(1, int(round(len(words) * 1.3)))


def _split_into_segments(text: str, max_segment_tokens: int) -> list[str]:
    """Split text along paragraph and sentence boundaries so important sentences are never cut."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    segments: list[str] = []
    for para in paragraphs:
        if estimate_token_count(para) <= max_segment_tokens:
            segments.append(para)
            continue
        # Paragraph is long -> split cleanly on sentence boundaries
        sentences = [s.strip() for s in SENTENCE_SPLIT_PATTERN.split(para) if s.strip()]
        if len(sentences) <= 1:
            # Fallback to line splits, then hard word window only if a single line is massive
            lines = [ln.strip() for ln in para.split("\n") if ln.strip()]
            for ln in lines:
                if estimate_token_count(ln) <= max_segment_tokens:
                    segments.append(ln)
                else:
                    words = ln.split()
                    step = max(40, int(max_segment_tokens / 1.3))
                    for i in range(0, len(words), step):
                        segments.append(" ".join(words[i : i + step]))
        else:
            for sent in sentences:
                segments.append(sent)
    return segments


def _resolve_chapter_for_page(
    page_number: int,
    chapters: list[ChapterSpan],
    default_chapter: ChapterSpan | None,
) -> ChapterSpan | None:
    for ch in chapters:
        if ch.start_page is not None and ch.end_page is not None:
            if ch.start_page <= page_number <= ch.end_page:
                return ch
        elif ch.start_page is not None and ch.end_page is None:
            if page_number >= ch.start_page:
                return ch
    return default_chapter


def chunk_extracted_pages(
    pages: list[PageExtractionResult],
    *,
    chapters: list[ChapterSpan] | None = None,
    default_chapter: ChapterSpan | None = None,
    chunk_size_tokens: int = 600,
    chunk_overlap_tokens: int = 100,
    document_id: uuid.UUID,
) -> list[ChunkDraft]:
    """Build chapter-aware, heading-preserving, overlapping educational text chunks."""
    ordered_chapters = sorted(
        chapters or [],
        key=lambda c: (c.start_page if c.start_page is not None else 10**9, c.chapter_number),
    )
    chunk_size_tokens = max(120, chunk_size_tokens)
    chunk_overlap_tokens = max(0, min(chunk_overlap_tokens, chunk_size_tokens // 2))

    # Group consecutive pages that belong to the same chapter so chunks never mix chapters
    chapter_groups: list[tuple[ChapterSpan | None, list[PageExtractionResult]]] = []
    for page in pages:
        if not page.cleaned_text or page.char_count < 15:
            continue
        matched_ch = _resolve_chapter_for_page(page.page_number, ordered_chapters, default_chapter)
        if (
            chapter_groups
            and (chapter_groups[-1][0].chapter_id if chapter_groups[-1][0] else None)
            == (matched_ch.chapter_id if matched_ch else None)
        ):
            chapter_groups[-1][1].append(page)
        else:
            chapter_groups.append((matched_ch, [page]))

    chunks: list[ChunkDraft] = []
    chunk_idx = 0

    for chapter_span, group_pages in chapter_groups:
        # Build flat list of (page_number, segment_text, heading)
        units: list[tuple[int, str, str | None]] = []
        active_heading: str | None = (
            f"Chapter {chapter_span.chapter_number}: {chapter_span.title}"
            if chapter_span
            else None
        )
        for page in group_pages:
            segments = _split_into_segments(page.cleaned_text, max_segment_tokens=chunk_size_tokens // 2)
            for seg in segments:
                first_line = seg.split("\n", 1)[0].strip()
                if is_likely_heading(first_line):
                    active_heading = first_line[:240]
                units.append((page.page_number, seg, active_heading))

        if not units:
            continue

        buf: list[tuple[int, str, str | None]] = []
        buf_tokens = 0

        def flush_buffer() -> None:
            nonlocal chunk_idx
            if not buf:
                return
            combined_text = "\n\n".join(item[1] for item in buf).strip()
            if not combined_text:
                return
            p_start = min(item[0] for item in buf)
            p_end = max(item[0] for item in buf)
            heading = next((item[2] for item in reversed(buf) if item[2]), None)
            tok_count = estimate_token_count(combined_text)
            ch_id = chapter_span.chapter_id if chapter_span else None
            hash_input = f"{document_id}|{ch_id}|{p_start}|{p_end}|{combined_text}"
            content_hash = hashlib.sha256(hash_input.encode("utf-8")).hexdigest()
            chunks.append(
                ChunkDraft(
                    chunk_index=chunk_idx,
                    chapter_id=ch_id,
                    chapter_title=chapter_span.title if chapter_span else None,
                    page_start=p_start,
                    page_end=p_end,
                    section_heading=heading,
                    chunk_text=combined_text,
                    token_count=tok_count,
                    content_hash=content_hash,
                )
            )
            chunk_idx += 1

        for unit in units:
            seg_tokens = estimate_token_count(unit[1])
            if buf and (buf_tokens + seg_tokens) > chunk_size_tokens:
                flush_buffer()
                # Carry over trailing segments up to chunk_overlap_tokens
                overlap_buf: list[tuple[int, str, str | None]] = []
                overlap_tokens = 0
                for prev in reversed(buf):
                    pt = estimate_token_count(prev[1])
                    if overlap_tokens + pt > chunk_overlap_tokens and overlap_buf:
                        break
                    overlap_buf.insert(0, prev)
                    overlap_tokens += pt
                buf = overlap_buf
                buf_tokens = overlap_tokens

            buf.append(unit)
            buf_tokens += seg_tokens

        flush_buffer()

    return chunks
