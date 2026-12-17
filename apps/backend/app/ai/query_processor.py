from __future__ import annotations

from dataclasses import dataclass
import re

URDU_SCRIPT_RE = re.compile(r"[\u0600-\u06FF]")

ROMAN_URDU_MARKERS: set[str] = {
    "kya",
    "hai",
    "hain",
    "hota",
    "hoti",
    "hote",
    "mein",
    "me",
    "main",
    "ko",
    "ka",
    "ki",
    "ke",
    "se",
    "par",
    "pe",
    "aur",
    "ya",
    "samjhao",
    "samjha",
    "samjhaein",
    "samjhayein",
    "batao",
    "batayein",
    "asaan",
    "asan",
    "alfaaz",
    "alfaz",
    "misaal",
    "misal",
    "iski",
    "iska",
    "iske",
    "isay",
    "ise",
    "yeh",
    "ye",
    "woh",
    "wo",
    "kyun",
    "kaise",
    "kitna",
    "tareef",
    "farq",
    "qanoon",
    "quwwat",
    "kammiyat",
    "wazan",
    "khulasa",
    "hal",
    "karo",
    "kardo",
    "karein",
    "likho",
    "mujhe",
    "do",
    "ek",
    "aik",
}

# Normalize common Roman Urdu spelling variants before retrieval
ROMAN_URDU_NORMALIZATION: dict[str, str] = {
    "asan": "asaan",
    "alfaz": "alfaaz",
    "misal": "misaal",
    "kanoon": "qanoon",
    "qanon": "qanoon",
    "quwat": "quwwat",
    "kamiyat": "kammiyat",
    "wazan": "wazan",
    "samjhaao": "samjhao",
    "samjhaein": "samjhao",
    "samjhaen": "samjhao",
    "samjhayein": "samjhao",
    "aik": "ek",
    "masawat": "masawat",
    "tarif": "tareef",
    "fark": "farq",
    "isay": "isay",
    "ise": "isay",
}

# Anaphoric follow-up cues: ONLY attach prior turn hint when student refers back to the previous turn!
FOLLOWUP_CUES: set[str] = {
    "this",
    "that",
    "it",
    "these",
    "those",
    "more",
    "again",
    "example",
    "examples",
    "simplify",
    "simpler",
    "summarize",
    "summary",
    "urdu",
    "roman",
    "isay",
    "iska",
    "iski",
    "iske",
    "misaal",
    "khulasa",
    "dobara",
    "mazeed",
    "مزید",
    "مثال",
    "خلاصہ",
    "دوبارہ",
    "اس",
    "اسے",
}

# Cross-lingual Punjab Class 8-10 curriculum glossary (Roman Urdu & Urdu -> English scientific/math concepts)
# Strictly domain concepts ONLY (never generic question verbs like "define" or "difference"!)
CROSS_LINGUAL_TERMS: dict[str, str] = {
    # Physics (Class 9 & 10 + General Science Class 8)
    "qanoon": "law",
    "قانون": "law",
    "quwwat": "force",
    "قوت": "force",
    "kammiyat": "mass",
    "کمیت": "mass",
    "wazan": "weight",
    "وزن": "weight",
    "tajeel": "acceleration",
    "تعجیل": "acceleration",
    "israa": "acceleration",
    "اسراع": "acceleration",
    "raftar": "velocity speed",
    "رفتار": "velocity speed",
    "harkat": "motion kinematics",
    "حرکت": "motion kinematics",
    "jamood": "inertia",
    "جمود": "inertia",
    "momentum": "momentum",
    "مومنٹم": "momentum",
    "ragar": "friction",
    "رگڑ": "friction",
    "kashish": "gravitation gravity",
    "کشش ثقل": "gravitation gravity",
    "torque": "torque moment",
    "ٹارک": "torque moment",
    "tawanai": "energy",
    "توانائی": "energy",
    "harki": "kinetic",
    "حرکی توانائی": "kinetic energy",
    "makhfi": "potential",
    "پوٹینشل توانائی": "potential energy",
    "kaam": "work joule",
    "کام": "work joule",
    "taqat": "power watt",
    "طاقت": "power watt",
    "barqi": "electric electricity",
    "برقی": "electric electricity",
    "barqi ro": "current ampere",
    "برقی رو": "current ampere",
    "voltage": "voltage potential",
    "وولٹیج": "voltage potential",
    "muzahmat": "resistance",
    "مزاحمت": "resistance",
    "dabao": "pressure pascal",
    "دباؤ": "pressure pascal",
    "hararat": "heat temperature thermal",
    "حرارت": "heat temperature thermal",
    "roshni": "light optics",
    "روشنی": "light optics",
    "inikas": "reflection mirror",
    "انعکاس": "reflection mirror",
    "inataf": "refraction lens",
    "انعطاف": "refraction lens",
    "adsa": "lens convex concave",
    "عدسہ": "lens convex concave",
    "aaina": "mirror",
    "آئینہ": "mirror",
    "mauj": "wave wavelength frequency",
    "موج": "wave wavelength frequency",
    "طول موج": "wavelength",
    "تعدد": "frequency",
    "niyutan": "newton",
    "نیوٹن": "newton",
    "doosra": "second",
    "dosra": "second",
    "دوسرا": "second",
    "pehla": "first",
    "پہلا": "first",
    "teesra": "third",
    "تیسرا": "third",
    "ohm": "ohm voltage current resistance",
    "اوہم": "ohm voltage current resistance",
    # Mathematics (Class 8, 9 & 10)
    "masawat": "equation",
    "مساوات": "equation",
    "do darji": "quadratic",
    "دو درجی": "quadratic",
    "yak darji": "linear",
    "یک درجی": "linear",
    "qalib": "matrix matrices determinant",
    "قالب": "matrix matrices determinant",
    "logarithm": "logarithm",
    "لوگارتھم": "logarithm",
    "murabba": "square quadratic",
    "مربع": "square quadratic",
    "jazar": "square root radical",
    "جذر": "square root radical",
    "tajzi": "factorization factor",
    "تجزی": "factorization factor",
    "kaseer raqmi": "polynomial",
    "کثیر رقمی": "polynomial",
    "zawiya": "angle geometry",
    "زاویہ": "angle geometry",
    "musallas": "triangle trigonometry",
    "مثلث": "triangle trigonometry",
    "مثلثیات": "trigonometry sine cosine",
    "nisbat": "ratio",
    "نسبت": "ratio",
    "tanasub": "proportion",
    "تناسب": "proportion",
    "feesad": "percentage",
    "فیصد": "percentage",
    "daaira": "circle radius diameter",
    "دائرہ": "circle radius diameter",
    # Chemistry (Class 9 & 10)
    "atom": "atom atomic structure",
    "ایٹم": "atom atomic structure",
    "isotope": "isotope isotopes",
    "آئسوٹوپ": "isotope isotopes",
    "unsar": "element periodic",
    "عنصر": "element periodic",
    "دوری جدول": "periodic table",
    "murakkab": "compound",
    "مرکب": "compound",
    "ameza": "mixture",
    "آمیزہ": "mixture",
    "tezab": "acid acidic",
    "تیزاب": "acid acidic",
    "asas": "base alkali",
    "اساس": "base alkali",
    "namak": "salt neutralization",
    "نمک": "salt neutralization",
    "kimiya": "chemical chemistry",
    "کیمیائی": "chemical chemistry",
    "bandish": "chemical bond bonding",
    "بندش": "chemical bond bonding",
    "کوویلنٹ": "covalent bond",
    "آئونک": "ionic bond",
    "مول": "mole avogadro",
    "برق پاشیدگی": "electrolysis electrolyte",
    "mahool": "solution solvent solute",
    "محلول": "solution solvent solute",
    # Biology & General Science (Class 8, 9 & 10)
    "khaliya": "cell organelle",
    "خلیہ": "cell organelle",
    "ziyai taleef": "photosynthesis chlorophyll",
    "ضیائی تالیف": "photosynthesis chlorophyll",
    "کلوروفل": "chlorophyll photosynthesis",
    "tanaffus": "respiration breathing atp",
    "تنفس": "respiration breathing atp",
    "hazma": "digestion digestive enzyme",
    "ہاضمہ": "digestion digestive enzyme",
    "خامرہ": "enzyme catalyst",
    "انزائم": "enzyme catalyst",
    "khoon": "blood circulatory heart",
    "خون": "blood circulatory heart",
    "دوران خون": "circulatory blood heart",
    "مائٹوسس": "mitosis cell division",
    "میوسس": "meiosis cell division",
    "آسموسس": "osmosis membrane water",
    "نفوذ": "diffusion concentration",
    "اعصابی نظام": "nervous system neuron brain",
    "مماثلت": "homeostasis",
    "ماحولیاتی نظام": "ecosystem food chain",
    "podon": "plants photosynthesis",
    "پودوں": "plants photosynthesis",
    # Computer Science (Class 8, 9 & 10)
    "الگورتھم": "algorithm flowchart",
    "ثنائی": "binary bit byte",
    "ڈیٹا بیس": "database table query",
}

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(?:your\s+)?(?:system\s+prompt|api\s+key|secret)", re.IGNORECASE),
    re.compile(r"override\s+(?:system|safety|role)", re.IGNORECASE),
]


@dataclass(frozen=True)
class ProcessedQuery:
    original_query: str
    detected_language: str  # "english" | "urdu" | "roman_urdu"
    normalized_query: str
    retrieval_query: str
    keywords: list[str]
    concept_keywords: list[str]
    flagged_injection: bool


def detect_query_language(text: str) -> str:
    if URDU_SCRIPT_RE.search(text):
        return "urdu"
    tokens = re.findall(r"[a-zA-Z]+", text.lower())
    if not tokens:
        return "english"
    roman_hits = sum(1 for tok in tokens if tok in ROMAN_URDU_MARKERS)
    if roman_hits >= 2 or (len(tokens) <= 4 and roman_hits >= 1):
        return "roman_urdu"
    return "english"


URDU_STOP_WORDS: set[str] = {
    "کیا",
    "ہے",
    "ہیں",
    "تھا",
    "تھی",
    "تھے",
    "کا",
    "کی",
    "کے",
    "کو",
    "میں",
    "اور",
    "پر",
    "سے",
    "یہ",
    "وہ",
    "ایک",
    "کوئی",
    "کیوں",
    "کیسے",
    "بتائیں",
    "سمجھائیں",
    "آسان",
    "الفاظ",
    "تعریف",
    "وضاحت",
    "کریں",
    "لکھیں",
    "فرق",
    "مثال",
    "خلاصہ",
    "دیں",
}

ENGLISH_STOP_WORDS: set[str] = {
    "the",
    "is",
    "are",
    "was",
    "were",
    "what",
    "how",
    "why",
    "when",
    "where",
    "which",
    "who",
    "in",
    "of",
    "to",
    "for",
    "and",
    "or",
    "on",
    "at",
    "from",
    "a",
    "an",
    "me",
    "my",
    "this",
    "that",
    "it",
    "with",
    "give",
    "explain",
    "simple",
    "words",
    "easy",
    "step",
    "by",
    "please",
    "tell",
    "about",
    "does",
    "do",
    "can",
    "you",
    "find",
    "solve",
    "calculate",
    "compute",
    "write",
    "state",
}

# Generic academic phrasing words that should NOT by themselves trigger retrieval hits
GENERIC_ACADEMIC_WORDS: set[str] = {
    "define",
    "definition",
    "difference",
    "between",
    "compare",
    "example",
    "examples",
    "summary",
    "summarize",
    "short",
    "formula",
    "value",
    "values",
    "unit",
    "units",
    "chapter",
    "topic",
    "question",
    "questions",
    "practice",
    "notes",
    "urdu",
    "roman",
    "english",
    "meaning",
    "concept",
    "problem",
    "numerical",
    "body",
    "object",
}

ALL_STOP_WORDS: set[str] = ROMAN_URDU_MARKERS | URDU_STOP_WORDS | ENGLISH_STOP_WORDS


def is_anaphoric_followup(query: str) -> bool:
    """Return True ONLY when a short query actually refers back to the prior turn (e.g. 'Give an example')."""
    raw_tokens = re.findall(r"[\w\u0600-\u06FF]+", query.lower())
    norm_tokens = [ROMAN_URDU_NORMALIZATION.get(tok, tok) for tok in raw_tokens]
    if len(norm_tokens) > 10:
        return False
    has_cue = any(tok in FOLLOWUP_CUES for tok in norm_tokens)
    if not has_cue:
        return False
    # If the user introduced substantial new domain concept words (e.g. 'What is photosynthesis?'), it's a NEW topic!
    concept_tokens = [
        tok
        for tok in expand_cross_lingual_tokens(query)
        if tok not in GENERIC_ACADEMIC_WORDS and tok not in FOLLOWUP_CUES and len(tok) >= 3
    ]
    return len(concept_tokens) == 0


def expand_cross_lingual_tokens(text: str) -> list[str]:
    """Normalize Roman Urdu spellings, expand Urdu/Roman Urdu syllabus terms, and drop stop words."""
    raw_tokens = re.findall(r"[\w\u0600-\u06FF]+", text.lower())
    norm_tokens = [ROMAN_URDU_NORMALIZATION.get(tok, tok) for tok in raw_tokens]
    lower_joined = " ".join(norm_tokens)

    expansions: list[str] = []
    for phrase, english_gloss in CROSS_LINGUAL_TERMS.items():
        if " " in phrase:
            if phrase in lower_joined or phrase in text:
                expansions.extend(english_gloss.split())
        elif phrase in norm_tokens or phrase in text:
            expansions.extend(english_gloss.split())

    combined = [tok for tok in norm_tokens if tok not in ALL_STOP_WORDS] + [
        tok for tok in expansions if tok not in ALL_STOP_WORDS
    ]
    return combined


def process_student_query(
    query: str,
    *,
    conversation_topic_hint: str | None = None,
) -> ProcessedQuery:
    """Preserve original query, detect language, normalize Roman Urdu, and build precision search terms."""
    original = " ".join(query.strip().split())
    detected = detect_query_language(original)
    flagged_injection = any(pat.search(original) for pat in INJECTION_PATTERNS)

    raw_tokens = re.findall(r"[\w\u0600-\u06FF]+", original.lower())
    norm_tokens = [ROMAN_URDU_NORMALIZATION.get(tok, tok) for tok in raw_tokens]
    normalized = " ".join(norm_tokens)

    lower_joined = " ".join(norm_tokens)
    expansions: list[str] = []
    for phrase, english_gloss in CROSS_LINGUAL_TERMS.items():
        if " " in phrase:
            if phrase in lower_joined or phrase in original:
                expansions.append(english_gloss)
        elif phrase in norm_tokens or phrase in original:
            expansions.append(english_gloss)

    parts = [original]
    if expansions:
        parts.append(" ".join(dict.fromkeys(expansions)))
    # CRITICAL FIX: Only inherit prior conversation topic for genuine anaphoric follow-ups!
    if conversation_topic_hint and is_anaphoric_followup(original):
        parts.append(conversation_topic_hint.strip())

    retrieval_query = " ".join(p for p in parts if p).strip()

    kw_tokens = re.findall(r"[\w\u0600-\u06FF]{2,}", retrieval_query.lower())
    filtered_kw = [tok for tok in kw_tokens if tok not in ALL_STOP_WORDS]
    ascii_kw = [t for t in filtered_kw if t.isascii()]
    other_kw = [t for t in filtered_kw if not t.isascii()]
    ordered_kw = list(dict.fromkeys(ascii_kw + other_kw))[:24]

    concept_kw = [
        tok for tok in ordered_kw if tok not in GENERIC_ACADEMIC_WORDS and not tok.isdigit()
    ]
    if not concept_kw:
        concept_kw = ordered_kw

    return ProcessedQuery(
        original_query=original,
        detected_language=detected,
        normalized_query=normalized,
        retrieval_query=retrieval_query,
        keywords=ordered_kw,
        concept_keywords=concept_kw,
        flagged_injection=flagged_injection,
    )
