from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import re

from app.ai.cleaning import URDU_SCRIPT_PATTERN
from app.ai.extraction import DocumentExtractionResult, OcrBackend, PdfDocumentExtractor
from app.models.assessment import DifficultyLevel, QuestionLanguage, QuestionType

# Section heading detectors (English + Urdu BISE past paper layouts)
SECTION_PATTERNS: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(
            r"^(?:section\s*[-:]?\s*a|part\s*[-:]?\s*(?:i|1)|objective\s*(?:type|part)?|multiple\s+choice|mcqs?|حصہ\s*معروضی)\b",
            re.IGNORECASE,
        ),
        "Section A - Objective (MCQs)",
        "objective",
    ),
    (
        re.compile(
            r"^(?:section\s*[-:]?\s*b|part\s*[-:]?\s*(?:ii|2)|short\s+(?:questions?|answers?)|مختصر\s*سوالات)\b",
            re.IGNORECASE,
        ),
        "Section B - Short Questions",
        "short",
    ),
    (
        re.compile(
            r"^(?:section\s*[-:]?\s*c|part\s*[-:]?\s*(?:iii|3)|long\s+(?:questions?|answers?)|essay\s*type|detailed\s+questions?|تفصیلی\s*سوالات|حصہ\s*انشائیہ)\b",
            re.IGNORECASE,
        ),
        "Section C - Long Questions",
        "long",
    ),
]

# Boilerplate / header lines to ignore when not attached to a real question
BOILERPLATE_PATTERNS = [
    re.compile(r"^(?:board\s+of\s+intermediate|bise\b|punjab\s+board|annual\s+examination|supplementary\s+examination)", re.I),
    re.compile(r"^(?:time\s+allowed|total\s+marks|max\.?\s*marks|maximum\s+marks|roll\s*no\.?|paper\s*code|group\s*[-:]?\s*(?:i|ii|1|2)|subject\s*:|class\s*:)", re.I),
    re.compile(r"^(?:note\s*:|instructions?\s*:|attempt\s+any|write\s+short\s+answers|four\s+possible\s+answers|choose\s+the\s+correct)", re.I),
    re.compile(r"^(?:page\s+\d+\s+of\s+\d+|\d+\s*/\s*\d+|p\.?t\.?o\.?|end\s+of\s+paper)$", re.I),
]

# Question boundary patterns: Q.1, Q1., Question 2:, 1., 1), (i), (ii), (a), سوال نمبر 1
QUESTION_START_RE = re.compile(
    r"^(?:"
    r"(?:Q\.?\s*No\.?\s*|Question\s*|Q\.?\s*)(\d+[a-z]?)(?:\s*[\.\):\-])?"
    r"|(\d{1,3})\s*[\.\)]\s+"
    r"|\(([ivxlcdm]{1,5})\)\s+"
    r"|([ivxlcdm]{1,5})\.\s+"
    r"|(?:سوال\s*نمبر\s*)(\d+)(?:\s*[\.\):\-])?"
    r")\s*(.*)$",
    re.IGNORECASE,
)

# Standalone option line: (A) text, A. text, A) text, (a) text
OPTION_LINE_RE = re.compile(
    r"^(?:\(([A-Da-d])\)|([A-Da-d])[\.\)])\s+(.+)$"
)

# Inline multiple options on a single line: (A) foo (B) bar (C) baz (D) qux
INLINE_OPTIONS_RE = re.compile(
    r"(?:^|\s)(?:\(([A-Da-d])\)|([A-Da-d])[\.\)])\s+"
)

# Marks patterns: [2], (2 marks), (5 Marks), [4 Marks], (Marks: 5)
MARKS_PATTERNS = [
    re.compile(r"\[\s*(\d+(?:\.\d+)?)\s*(?:marks?)?\s*\]", re.IGNORECASE),
    re.compile(r"\(\s*(?:marks?\s*[:=]?\s*)?(\d+(?:\.\d+)?)\s*marks?\s*\)", re.IGNORECASE),
    re.compile(r"\bmarks?\s*[:=]\s*(\d+(?:\.\d+)?)\b", re.IGNORECASE),
]

DIAGRAM_CUE_RE = re.compile(
    r"\b(?:diagram|figure|fig\.?\s*\d*|graph\s+(?:shown|below|given)|circuit\s+(?:shown|below|diagram)|"
    r"given\s+below|shown\s+below|shown\s+in\s+the\s+figure|label\s+the\s+parts|neat\s+(?:and\s+labelled\s+)?diagram)\b|شکل",
    re.IGNORECASE,
)

NUMERICAL_CUE_RE = re.compile(
    r"\b(?:calculate|compute|find\s+the\s+(?:value|magnitude|acceleration|force|velocity|current|voltage|mass|roots?|area|volume|sum|product)|"
    r"evaluate|determine\s+the\s+(?:value|magnitude|force|resistance)|solve\s+(?:the\s+equation|for\s+x))\b",
    re.IGNORECASE,
)

LONG_CUE_RE = re.compile(
    r"\b(?:derive|prove\s+that|state\s+and\s+explain|explain\s+in\s+detail|describe\s+in\s+detail|"
    r"discuss\s+in\s+detail|construct\s+and\s+explain|write\s+a\s+detailed\s+note|elaborate)\b",
    re.IGNORECASE,
)

TRUE_FALSE_CUE_RE = re.compile(r"\b(?:true\s+or\s+false|state\s+whether\s+true\s+or\s+false)\b", re.IGNORECASE)
FILL_BLANK_CUE_RE = re.compile(r"_{3,}|\bfill\s+in\s+the\s+blanks?\b", re.IGNORECASE)


@dataclass(frozen=True)
class ExtractedOption:
    label: str
    text: str
    display_order: int


@dataclass
class ExtractedQuestionCandidate:
    question_text: str
    question_type: QuestionType
    difficulty_level: DifficultyLevel
    language: QuestionLanguage
    marks: float | None
    source_page: int
    source_section: str | None
    source_question_number: str | None
    options: list[ExtractedOption] = field(default_factory=list)
    has_diagram: bool = False
    diagram_note: str | None = None
    content_hash: str = ""
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class PastPaperExtractionResult:
    pdf_result: DocumentExtractionResult
    candidates: list[ExtractedQuestionCandidate]
    quality_notes: list[str]


def compute_question_content_hash(
    question_text: str,
    options: list[str] | None = None,
) -> str:
    """Compute stable SHA-256 hash over normalized question stem (+ normalized option texts)."""
    norm_stem = re.sub(r"[^\w\u0600-\u06FF]+", " ", question_text.lower()).strip()
    norm_stem = re.sub(r"\s+", " ", norm_stem)
    parts = [norm_stem]
    if options:
        norm_opts = sorted(
            re.sub(r"\s+", " ", re.sub(r"[^\w\u0600-\u06FF]+", " ", opt.lower())).strip()
            for opt in options
            if opt and opt.strip()
        )
        parts.extend(norm_opts)
    payload = "|".join(parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def detect_question_language(text: str) -> QuestionLanguage:
    urdu_chars = len(URDU_SCRIPT_PATTERN.findall(text))
    latin_chars = len(re.findall(r"[A-Za-z]", text))
    if urdu_chars >= 6 and latin_chars >= 12:
        return QuestionLanguage.MIXED
    if urdu_chars >= 6:
        return QuestionLanguage.URDU
    return QuestionLanguage.ENGLISH


def _is_boilerplate_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) <= 2:
        return True
    for pat in BOILERPLATE_PATTERNS:
        if pat.match(stripped):
            return True
    return False


def _detect_section(line: str) -> tuple[str, str] | None:
    stripped = line.strip()
    if len(stripped) > 100:
        return None
    for pat, label, kind in SECTION_PATTERNS:
        if pat.match(stripped):
            return label, kind
    return None


def _extract_inline_options(text: str) -> tuple[str, list[tuple[str, str]]]:
    """Split inline '(A) opt1 (B) opt2 (C) opt3 (D) opt4' from a single line."""
    matches = list(INLINE_OPTIONS_RE.finditer(text))
    if len(matches) < 2:
        return text, []

    labels_seen = [(m.group(1) or m.group(2) or "").upper() for m in matches]
    # Must start with A and contain at least A and B in sequence to avoid false positives like "(a) part"
    if labels_seen[0] != "A" or "B" not in labels_seen:
        return text, []

    stem = text[: matches[0].start()].strip()
    opts: list[tuple[str, str]] = []
    for idx, m in enumerate(matches):
        label = (m.group(1) or m.group(2) or "").upper()
        start = m.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(text)
        opt_text = text[start:end].strip(" ;,.")
        if opt_text:
            opts.append((label, opt_text))
    return stem, opts


def _extract_marks(text: str) -> tuple[str, float | None]:
    cleaned = text
    found_marks: float | None = None
    for pat in MARKS_PATTERNS:
        m = pat.search(cleaned)
        if m:
            try:
                val = float(m.group(1))
                if 0 < val <= 100:
                    found_marks = val
                    cleaned = (cleaned[: m.start()] + " " + cleaned[m.end() :]).strip()
                    break
            except ValueError:
                continue
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned, found_marks


def _classify_question(
    *,
    stem: str,
    options: list[ExtractedOption],
    section_kind: str | None,
    marks: float | None,
) -> tuple[QuestionType, DifficultyLevel]:
    if len(options) >= 2:
        q_type = QuestionType.MCQ
    elif TRUE_FALSE_CUE_RE.search(stem):
        q_type = QuestionType.TRUE_FALSE
    elif FILL_BLANK_CUE_RE.search(stem):
        q_type = QuestionType.FILL_IN_BLANK
    elif NUMERICAL_CUE_RE.search(stem) and bool(re.search(r"\d", stem)):
        q_type = QuestionType.NUMERICAL
    elif section_kind == "long" or (marks is not None and marks >= 4.0) or LONG_CUE_RE.search(stem):
        q_type = QuestionType.LONG_ANSWER
    elif section_kind == "objective":
        q_type = QuestionType.MCQ if len(options) >= 2 else QuestionType.SHORT_ANSWER
    else:
        q_type = QuestionType.SHORT_ANSWER

    # Heuristic initial difficulty for admin review
    word_count = len(stem.split())
    if q_type == QuestionType.LONG_ANSWER or (marks is not None and marks >= 5):
        difficulty = DifficultyLevel.HARD
    elif q_type == QuestionType.NUMERICAL or word_count >= 24 or LONG_CUE_RE.search(stem):
        difficulty = DifficultyLevel.MEDIUM
    elif q_type == QuestionType.MCQ and word_count <= 14:
        difficulty = DifficultyLevel.EASY
    else:
        difficulty = DifficultyLevel.MEDIUM

    return q_type, difficulty


class PastPaperQuestionExtractor:
    """Extracts structured question candidates from uploaded Past Paper PDFs using Phase 4 PDF/OCR stack."""

    def __init__(
        self,
        *,
        ocr_enabled: bool = False,
        ocr_languages: str = "eng+urd",
        ocr_min_chars_per_page: int = 40,
        ocr_backend: OcrBackend | None = None,
    ) -> None:
        self.pdf_extractor = PdfDocumentExtractor(
            ocr_enabled=ocr_enabled,
            ocr_languages=ocr_languages,
            ocr_min_chars_per_page=ocr_min_chars_per_page,
            ocr_backend=ocr_backend,
        )

    def extract_questions(self, pdf_bytes: bytes) -> PastPaperExtractionResult:
        pdf_result = self.pdf_extractor.extract(pdf_bytes)
        quality_notes = list(pdf_result.quality_notes)

        raw_blocks: list[dict[str, object]] = []
        current_section_label: str | None = None
        current_section_kind: str | None = None
        active_block: dict[str, object] | None = None

        def flush_block() -> None:
            nonlocal active_block
            if active_block is not None:
                raw_blocks.append(active_block)
                active_block = None

        for page in pdf_result.pages:
            if not page.cleaned_text:
                continue
            lines = [ln.strip() for ln in page.cleaned_text.split("\n") if ln.strip()]
            for line in lines:
                section_hit = _detect_section(line)
                if section_hit is not None:
                    flush_block()
                    current_section_label, current_section_kind = section_hit
                    continue

                if _is_boilerplate_line(line):
                    continue

                # Check if standalone MCQ option line belongs to active question
                opt_match = OPTION_LINE_RE.match(line)
                if opt_match and active_block is not None:
                    # Check if line actually contains multiple inline options like "(A) 1 (B) 2 (C) 3 (D) 4"
                    _, inline_opts = _extract_inline_options(line)
                    if len(inline_opts) >= 2:
                        opts_list = active_block["options"]
                        assert isinstance(opts_list, list)
                        opts_list.extend(inline_opts)
                    else:
                        label = (opt_match.group(1) or opt_match.group(2) or "").upper()
                        opt_text = opt_match.group(3).strip()
                        opts_list = active_block["options"]
                        assert isinstance(opts_list, list)
                        opts_list.append((label, opt_text))
                    continue

                # Check if line has inline options without leading question number (e.g. second line of an MCQ)
                if active_block is not None:
                    before_opts, inline_opts = _extract_inline_options(line)
                    if len(inline_opts) >= 2 and not before_opts:
                        opts_list = active_block["options"]
                        assert isinstance(opts_list, list)
                        opts_list.extend(inline_opts)
                        continue

                # Check if new question starts on this line
                q_match = QUESTION_START_RE.match(line)
                if q_match:
                    q_num = (
                        q_match.group(1)
                        or q_match.group(2)
                        or q_match.group(3)
                        or q_match.group(4)
                        or q_match.group(5)
                    )
                    remainder = (q_match.group(6) or "").strip()

                    # Guard against standalone question group headers like "Q.2 Write short answers to any five (5)"
                    if remainder and _is_boilerplate_line(remainder):
                        flush_block()
                        continue

                    flush_block()
                    stem_part, inline_opts = _extract_inline_options(remainder)
                    active_block = {
                        "number": q_num,
                        "page": page.page_number,
                        "section_label": current_section_label,
                        "section_kind": current_section_kind,
                        "lines": [stem_part] if stem_part else [],
                        "options": list(inline_opts),
                    }
                    continue

                # Continuation line of active question
                if active_block is not None:
                    stem_part, inline_opts = _extract_inline_options(line)
                    if stem_part:
                        lines_list = active_block["lines"]
                        assert isinstance(lines_list, list)
                        lines_list.append(stem_part)
                    if inline_opts:
                        opts_list = active_block["options"]
                        assert isinstance(opts_list, list)
                        opts_list.extend(inline_opts)

        flush_block()

        candidates: list[ExtractedQuestionCandidate] = []
        seen_hashes_in_paper: set[str] = set()
        skipped_fragments = 0

        for block in raw_blocks:
            stem_lines = [str(ln).strip() for ln in block["lines"] if str(ln).strip()]  # type: ignore[union-attr]
            raw_stem = " ".join(stem_lines).strip()
            cleaned_stem, marks = _extract_marks(raw_stem)

            # Reject tiny malformed header fragments (< 10 chars and no options)
            raw_opts: list[tuple[str, str]] = list(block["options"])  # type: ignore[arg-type]
            if len(cleaned_stem) < 10:
                skipped_fragments += 1
                continue

            # Deduplicate option labels preserving order (A, B, C, D)
            deduped_opts: list[ExtractedOption] = []
            seen_labels: set[str] = set()
            for idx, (lbl, txt) in enumerate(raw_opts):
                clean_lbl = lbl.upper()[:4]
                clean_txt = re.sub(r"\s+", " ", txt).strip()
                if not clean_txt or clean_lbl in seen_labels:
                    continue
                seen_labels.add(clean_lbl)
                deduped_opts.append(
                    ExtractedOption(label=clean_lbl, text=clean_txt, display_order=len(deduped_opts))
                )

            section_kind = block["section_kind"] if isinstance(block["section_kind"], str) else None
            section_label = block["section_label"] if isinstance(block["section_label"], str) else None
            page_num = int(block["page"])  # type: ignore[arg-type]
            q_num_str = str(block["number"]) if block["number"] else None

            q_type, difficulty = _classify_question(
                stem=cleaned_stem,
                options=deduped_opts,
                section_kind=section_kind,
                marks=marks,
            )

            # Default MCQ marks to 1 ONLY if explicitly inside objective section and not marked?
            # No — keep marks=None if not stated in PDF so historical marks averages stay completely honest!
            has_diagram = bool(DIAGRAM_CUE_RE.search(cleaned_stem))
            diagram_note = (
                f"Question references a diagram, figure, or graph on page {page_num}. "
                "Verify visually against the source past paper PDF before publishing."
                if has_diagram
                else None
            )

            warnings: list[str] = []
            if q_type == QuestionType.MCQ and len(deduped_opts) < 4:
                warnings.append(
                    f"Only {len(deduped_opts)} MCQ options extracted; verify all options before approval."
                )

            c_hash = compute_question_content_hash(
                cleaned_stem,
                [opt.text for opt in deduped_opts] if deduped_opts else None,
            )
            if c_hash in seen_hashes_in_paper:
                continue
            seen_hashes_in_paper.add(c_hash)

            candidates.append(
                ExtractedQuestionCandidate(
                    question_text=cleaned_stem,
                    question_type=q_type,
                    difficulty_level=difficulty,
                    language=detect_question_language(
                        cleaned_stem + " " + " ".join(o.text for o in deduped_opts)
                    ),
                    marks=marks,
                    source_page=page_num,
                    source_section=section_label,
                    source_question_number=q_num_str,
                    options=deduped_opts,
                    has_diagram=has_diagram,
                    diagram_note=diagram_note,
                    content_hash=c_hash,
                    warnings=warnings,
                )
            )

        if skipped_fragments > 0:
            quality_notes.append(
                f"Skipped {skipped_fragments} short header/noise fragment(s) during question segmentation."
            )
        if not candidates:
            quality_notes.append(
                "No clearly numbered questions were segmented automatically. Admin can review the PDF and add questions manually."
            )

        return PastPaperExtractionResult(
            pdf_result=pdf_result,
            candidates=candidates,
            quality_notes=quality_notes,
        )
