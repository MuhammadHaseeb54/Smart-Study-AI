from __future__ import annotations

from dataclasses import dataclass
import re
import unicodedata

# Preserve standard mathematical symbols, Greek letters, superscripts, Urdu/Arabic script
MATH_SYMBOL_PATTERN = re.compile(r"[=+\-*/^±×÷≈≠≤≥√∑∫πΔθ°²³⁻¹→⇒∞∝]")
URDU_SCRIPT_PATTERN = re.compile(r"[\u0600-\u06FF]")
LONE_PAGE_NUM_PATTERN = re.compile(r"^(?:page\s*)?\d{1,4}$", re.IGNORECASE)
NUMBERED_HEADING_PATTERN = re.compile(
    r"^(?:(?:chapter|unit|lesson|topic|section)\s+\d+[\w.\-: ]*|\d+(?:\.\d+){0,2}\s+[A-Z\u0600-\u06FF].{2,90})$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class TextCleaningMetrics:
    cleaned_text: str
    char_count: int
    replacement_char_count: int
    replacement_ratio: float
    has_urdu_script: bool
    has_math_notation: bool
    has_degraded_math_glyphs: bool
    detected_headings: list[str]


def clean_page_text(raw_text: str) -> TextCleaningMetrics:
    """Clean PDF-extracted page text while preserving headings, paragraphs, Urdu, and math symbols."""
    if not raw_text:
        return TextCleaningMetrics(
            cleaned_text="",
            char_count=0,
            replacement_char_count=0,
            replacement_ratio=0.0,
            has_urdu_script=False,
            has_math_notation=False,
            has_degraded_math_glyphs=False,
            detected_headings=[],
        )

    # Normalize Unicode safely (NFC keeps Urdu ligatures & math characters intact)
    normalized = unicodedata.normalize("NFC", raw_text)
    normalized = (
        normalized.replace("\u2019", "'")
        .replace("\u2018", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    # Remove null bytes and non-printable control characters except newline and tab
    normalized = "".join(
        ch for ch in normalized if ch in ("\n", "\t") or (ord(ch) >= 32 and ord(ch) != 127)
    )
    # Fix soft-hyphen line breaks inside English words (e.g. "accele-\nration" -> "acceleration")
    normalized = re.sub(r"([A-Za-z])-\n([a-z])", r"\1\2", normalized)

    raw_lines = [re.sub(r"[ \t]+", " ", line).strip() for line in normalized.split("\n")]

    # Strip lone page-number header/footer lines at top/bottom
    while raw_lines and (not raw_lines[0] or LONE_PAGE_NUM_PATTERN.match(raw_lines[0])):
        raw_lines.pop(0)
    while raw_lines and (not raw_lines[-1] or LONE_PAGE_NUM_PATTERN.match(raw_lines[-1])):
        raw_lines.pop()

    # Collapse more than 2 consecutive blank lines while keeping paragraph boundaries
    cleaned_lines: list[str] = []
    blank_streak = 0
    detected_headings: list[str] = []

    for line in raw_lines:
        if not line:
            blank_streak += 1
            if blank_streak <= 1:
                cleaned_lines.append("")
            continue
        blank_streak = 0
        cleaned_lines.append(line)
        if is_likely_heading(line) and len(detected_headings) < 12:
            detected_headings.append(line[:200])

    cleaned_text = "\n".join(cleaned_lines).strip()
    char_count = len(cleaned_text)
    replacement_count = cleaned_text.count("\ufffd")
    replacement_ratio = (replacement_count / char_count) if char_count > 0 else 0.0
    has_urdu = bool(URDU_SCRIPT_PATTERN.search(cleaned_text))
    has_math = bool(MATH_SYMBOL_PATTERN.search(cleaned_text))

    # Flag degraded math extraction when replacement glyphs appear near equations/formulas
    has_degraded_math = replacement_count >= 3 and (
        has_math or bool(re.search(r"\b(?:equation|formula|calculate|law|sin|cos|log)\b", cleaned_text, re.I))
    )

    return TextCleaningMetrics(
        cleaned_text=cleaned_text,
        char_count=char_count,
        replacement_char_count=replacement_count,
        replacement_ratio=replacement_ratio,
        has_urdu_script=has_urdu,
        has_math_notation=has_math,
        has_degraded_math_glyphs=has_degraded_math,
        detected_headings=detected_headings,
    )


def is_likely_heading(line: str) -> bool:
    stripped = line.strip()
    if len(stripped) < 3 or len(stripped) > 120:
        return False
    if stripped.startswith("#"):
        return True
    if NUMBERED_HEADING_PATTERN.match(stripped):
        return True
    # Short all-caps heading (e.g. "NEWTON'S SECOND LAW OF MOTION")
    letters = [c for c in stripped if c.isalpha()]
    if len(letters) >= 4 and all(c.isupper() for c in letters) and not stripped.endswith("."):
        return True
    return False
