from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Literal

from app.models.ai_tutor import AiTutorMode
from app.models.student import PreferredLanguage

EvalCategory = Literal[
    "direct_textbook",
    "conceptual",
    "numerical",
    "urdu",
    "roman_urdu",
    "missing_source",
]


@dataclass(frozen=True)
class EvaluationCase:
    case_id: str
    category: EvalCategory
    question: str
    class_grade: int
    board_code: str
    subject_name: str
    language: PreferredLanguage
    tutor_mode: AiTutorMode
    expected_chapter: str | None
    expected_source_title: str | None
    expected_page: int | None
    expected_answer_keywords: list[str]
    expect_grounded: bool = True


@dataclass
class EvaluationCaseResult:
    case_id: str
    category: EvalCategory
    retrieval_relevant: bool
    chapter_accurate: bool
    citation_accurate: bool
    answer_correct: bool
    grounded_accurate: bool
    language_appropriate: bool
    numerical_correct: bool | None
    grounding_status: str
    top_cited_page: int | None
    failure_reasons: list[str] = field(default_factory=list)


@dataclass
class EvaluationSummary:
    total_cases: int
    retrieval_relevance_pct: float
    chapter_accuracy_pct: float
    citation_accuracy_pct: float
    answer_correctness_pct: float
    groundedness_pct: float
    language_quality_pct: float
    numerical_correctness_pct: float
    passed_cases: int
    results: list[EvaluationCaseResult]


# 32 representative Punjab Class 9 syllabus evaluation questions across Physics, Biology, Chemistry, Math
DEFAULT_EVALUATION_DATASET: list[EvaluationCase] = [
    # --- Direct Textbook Questions (6) ---
    EvaluationCase("Q01", "direct_textbook", "State Newton's Second Law of Motion.", 9, "BISE_LHR", "Physics", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, "Dynamics", "PCTB Physics Class 9", 1, ["force", "acceleration", "f = m"], True),
    EvaluationCase("Q02", "direct_textbook", "What is momentum and its SI unit?", 9, "BISE_LHR", "Physics", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, "Dynamics", "PCTB Physics Class 9", 2, ["momentum", "mass", "velocity"], True),
    EvaluationCase("Q03", "direct_textbook", "State Ohm's Law and its mathematical formula.", 9, "BISE_LHR", "Physics", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, "Current Electricity", "PCTB Physics Class 9", 3, ["current", "voltage", "v = i"], True),
    EvaluationCase("Q04", "direct_textbook", "What is photosynthesis?", 9, "BISE_LHR", "Biology", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, "Bioenergetics", "PCTB Biology Class 9", 1, ["photosynthesis", "chlorophyll", "sunlight", "glucose"], True),
    EvaluationCase("Q05", "direct_textbook", "Define mitosis in cell biology.", 9, "BISE_LHR", "Biology", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, "Cell Cycle", "PCTB Biology Class 9", 2, ["mitosis", "daughter", "chromosomes"], True),
    EvaluationCase("Q06", "direct_textbook", "What is a covalent bond?", 9, "BISE_LHR", "Chemistry", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, "Structure of Molecules", "PCTB Chemistry Class 9", 1, ["covalent", "sharing", "electrons"], True),
    # --- Conceptual Questions (6) ---
    EvaluationCase("Q07", "conceptual", "What is the difference between mass and weight?", 9, "BISE_LHR", "Physics", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, "Dynamics", "PCTB Physics Class 9", 1, ["mass", "weight", "gravity"], True),
    EvaluationCase("Q08", "conceptual", "How does kinetic energy depend on mass and velocity?", 9, "BISE_LHR", "Physics", PreferredLanguage.ENGLISH, AiTutorMode.BEGINNER, "Work and Energy", "PCTB Physics Class 9", 4, ["kinetic", "energy", "motion"], True),
    EvaluationCase("Q09", "conceptual", "Why is chlorophyll necessary for photosynthesis in plants?", 9, "BISE_LHR", "Biology", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, "Bioenergetics", "PCTB Biology Class 9", 1, ["chlorophyll", "light", "photosynthesis"], True),
    EvaluationCase("Q10", "conceptual", "How do ionic bonds differ from covalent bonds?", 9, "BISE_LHR", "Chemistry", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, "Structure of Molecules", "PCTB Chemistry Class 9", 1, ["ionic", "transfer", "electrons"], True),
    EvaluationCase("Q11", "conceptual", "Explain isotopes with the example of hydrogen or carbon.", 9, "BISE_LHR", "Chemistry", PreferredLanguage.ENGLISH, AiTutorMode.EXAMPLES, "Structure of Atoms", "PCTB Chemistry Class 9", 2, ["isotopes", "atomic number", "neutrons"], True),
    EvaluationCase("Q12", "conceptual", "What is a quadratic equation in standard form?", 9, "BISE_LHR", "Mathematics", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, "Quadratic Equations", "PCTB Mathematics Class 9", 1, ["quadratic", "ax", "b", "c"], True),
    # --- Numerical Questions (6) ---
    EvaluationCase("Q13", "numerical", "Calculate force when mass m = 5 kg and acceleration a = 2 m/s^2.", 9, "BISE_LHR", "Physics", PreferredLanguage.ENGLISH, AiTutorMode.NUMERICAL, "Dynamics", "PCTB Physics Class 9", 1, ["10 n", "f = m"], True),
    EvaluationCase("Q14", "numerical", "Find voltage using Ohm's Law when current I = 3 A and resistance R = 4 ohm.", 9, "BISE_LHR", "Physics", PreferredLanguage.ENGLISH, AiTutorMode.NUMERICAL, "Current Electricity", "PCTB Physics Class 9", 3, ["12 v", "v = i"], True),
    EvaluationCase("Q15", "numerical", "Find kinetic energy of a body of mass 2 kg moving with velocity 5 m/s.", 9, "BISE_LHR", "Physics", PreferredLanguage.ENGLISH, AiTutorMode.NUMERICAL, "Work and Energy", "PCTB Physics Class 9", 4, ["25 j"], True),
    EvaluationCase("Q16", "numerical", "Calculate momentum of a 4 kg object moving with velocity 5 m/s.", 9, "BISE_LHR", "Physics", PreferredLanguage.ENGLISH, AiTutorMode.NUMERICAL, "Dynamics", "PCTB Physics Class 9", 2, ["20 n"], True),
    EvaluationCase("Q17", "numerical", "Solve the quadratic equation x^2 - 5x + 6 = 0.", 9, "BISE_LHR", "Mathematics", PreferredLanguage.ENGLISH, AiTutorMode.NUMERICAL, "Quadratic Equations", "PCTB Mathematics Class 9", 1, ["x = 3", "x = 2"], True),
    EvaluationCase("Q18", "numerical", "Solve the linear equation 2x + 4 = 12.", 9, "BISE_LHR", "Mathematics", PreferredLanguage.ENGLISH, AiTutorMode.NUMERICAL, "Linear Equations", "PCTB Mathematics Class 9", 2, ["x = 4"], True),
    # --- Urdu Script Questions (5) ---
    EvaluationCase("Q19", "urdu", "ضیائی تالیف کیا ہے؟", 9, "BISE_LHR", "Biology", PreferredLanguage.URDU, AiTutorMode.EXPLAIN, "Bioenergetics", "PCTB Biology Class 9", 1, ["photosynthesis", "chlorophyll"], True),
    EvaluationCase("Q20", "urdu", "نیوٹن کا دوسرا قانون اور قوت کی وضاحت کریں۔", 9, "BISE_LHR", "Physics", PreferredLanguage.URDU, AiTutorMode.EXPLAIN, "Dynamics", "PCTB Physics Class 9", 1, ["force", "acceleration"], True),
    EvaluationCase("Q21", "urdu", "اوہم کا قانون اور برقی مزاحمت کیا ہے؟", 9, "BISE_LHR", "Physics", PreferredLanguage.URDU, AiTutorMode.EXPLAIN, "Current Electricity", "PCTB Physics Class 9", 3, ["ohm", "current", "resistance"], True),
    EvaluationCase("Q22", "urdu", "آئسوٹوپ کیا ہوتے ہیں؟", 9, "BISE_LHR", "Chemistry", PreferredLanguage.URDU, AiTutorMode.EXPLAIN, "Structure of Atoms", "PCTB Chemistry Class 9", 2, ["isotopes", "atomic"], True),
    EvaluationCase("Q23", "urdu", "دو درجی مساوات کیا ہوتی ہے؟", 9, "BISE_LHR", "Mathematics", PreferredLanguage.URDU, AiTutorMode.EXPLAIN, "Quadratic Equations", "PCTB Mathematics Class 9", 1, ["quadratic", "equation"], True),
    # --- Roman Urdu Questions (5) ---
    EvaluationCase("Q24", "roman_urdu", "Photosynthesis kya hoti hai asaan alfaaz mein samjhao?", 9, "BISE_LHR", "Biology", PreferredLanguage.ROMAN_URDU, AiTutorMode.BEGINNER, "Bioenergetics", "PCTB Biology Class 9", 1, ["photosynthesis", "glucose"], True),
    EvaluationCase("Q25", "roman_urdu", "Newton ka doosra qanoon aur quwwat ka formula batao.", 9, "BISE_LHR", "Physics", PreferredLanguage.ROMAN_URDU, AiTutorMode.EXPLAIN, "Dynamics", "PCTB Physics Class 9", 1, ["force", "acceleration"], True),
    EvaluationCase("Q26", "roman_urdu", "Kammiyat aur wazan mein kya farq hai?", 9, "BISE_LHR", "Physics", PreferredLanguage.ROMAN_URDU, AiTutorMode.EXPLAIN, "Dynamics", "PCTB Physics Class 9", 1, ["mass", "weight"], True),
    EvaluationCase("Q27", "roman_urdu", "Covalent bond aur ionic bond kaise bante hain?", 9, "BISE_LHR", "Chemistry", PreferredLanguage.ROMAN_URDU, AiTutorMode.EXPLAIN, "Structure of Molecules", "PCTB Chemistry Class 9", 1, ["covalent", "electrons"], True),
    EvaluationCase("Q28", "roman_urdu", "Agar mass 5 kg aur acceleration 3 m/s^2 ho to force kitni hogi?", 9, "BISE_LHR", "Physics", PreferredLanguage.ROMAN_URDU, AiTutorMode.NUMERICAL, "Dynamics", "PCTB Physics Class 9", 1, ["15 n"], True),
    # --- Missing-Source / Unanswerable Questions (4) ---
    EvaluationCase("Q29", "missing_source", "Explain dark matter halos and Hawking radiation in black holes.", 9, "BISE_LHR", "Physics", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, None, None, None, ["could not find enough relevant information"], False),
    EvaluationCase("Q30", "missing_source", "Explain CRISPR-Cas9 gene editing clinical trials.", 9, "BISE_LHR", "Biology", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, None, None, None, ["could not find enough relevant information"], False),
    EvaluationCase("Q31", "missing_source", "Explain organometallic Grubbs catalyst olefin metathesis.", 9, "BISE_LHR", "Chemistry", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, None, None, None, ["could not find enough relevant information"], False),
    EvaluationCase("Q32", "missing_source", "Explain Riemann zeta function analytic continuation.", 9, "BISE_LHR", "Mathematics", PreferredLanguage.ENGLISH, AiTutorMode.EXPLAIN, None, None, None, ["could not find enough relevant information"], False),
]


def check_language_quality(answer: str, language: PreferredLanguage) -> bool:
    if language == PreferredLanguage.URDU:
        return bool(re.search(r"[\u0600-\u06FF]{4,}", answer))
    if language == PreferredLanguage.ROMAN_URDU:
        lower = answer.lower()
        return any(w in lower for w in ("aap", "mutabiq", "jawab", "di gayi", "maloom", "textbook", "hal"))
    return len(answer.strip()) >= 30


def evaluate_response(
    case: EvaluationCase,
    *,
    answer_text: str,
    grounding_status: str,
    sources: list[dict],
) -> EvaluationCaseResult:
    reasons: list[str] = []
    lower_ans = answer_text.lower()
    top_page = sources[0].get("page_start") if sources else None

    if not case.expect_grounded:
        grounded_ok = grounding_status == "insufficient_evidence"
        retrieval_ok = len(sources) == 0
        chapter_ok = len(sources) == 0
        citation_ok = len(sources) == 0 and "[source" not in lower_ans
        ans_ok = all(kw.lower() in lower_ans for kw in case.expected_answer_keywords)
        lang_ok = check_language_quality(answer_text, case.language)
        if not grounded_ok:
            reasons.append(f"Expected insufficient_evidence, got {grounding_status}")
        if not citation_ok:
            reasons.append("Fabricated citation on missing-source question")
        if not ans_ok:
            reasons.append("Missing required transparent insufficient-evidence disclaimer")
        return EvaluationCaseResult(
            case_id=case.case_id,
            category=case.category,
            retrieval_relevant=retrieval_ok,
            chapter_accurate=chapter_ok,
            citation_accurate=citation_ok,
            answer_correct=ans_ok,
            grounded_accurate=grounded_ok,
            language_appropriate=lang_ok,
            numerical_correct=None,
            grounding_status=grounding_status,
            top_cited_page=top_page,
            failure_reasons=reasons,
        )

    grounded_ok = grounding_status == "textbook_grounded"
    retrieval_ok = bool(
        sources
        and case.expected_source_title
        and any(case.expected_source_title.lower() in (s.get("resource_title") or "").lower() for s in sources)
    )
    chapter_ok = bool(
        sources
        and case.expected_chapter
        and case.expected_chapter.lower() in (sources[0].get("chapter_title") or "").lower()
    )
    citation_ok = bool(
        sources
        and "[source" in lower_ans
        and (
            case.expected_page is None
            or any(
                (s.get("page_start") or 0) <= case.expected_page <= (s.get("page_end") or s.get("page_start") or 0)
                for s in sources
            )
        )
    )
    ans_ok = all(kw.lower() in lower_ans for kw in case.expected_answer_keywords)
    lang_ok = check_language_quality(answer_text, case.language)
    num_ok: bool | None = ans_ok if case.category == "numerical" else None

    if not grounded_ok:
        reasons.append(f"Expected textbook_grounded, got {grounding_status}")
    if not retrieval_ok:
        reasons.append(f"Expected source '{case.expected_source_title}' not retrieved")
    if not chapter_ok:
        reasons.append(f"Expected chapter '{case.expected_chapter}', got '{sources[0].get('chapter_title') if sources else None}'")
    if not citation_ok:
        reasons.append(f"Expected page {case.expected_page} citation missing")
    if not ans_ok:
        missing = [kw for kw in case.expected_answer_keywords if kw.lower() not in lower_ans]
        reasons.append(f"Missing answer keywords: {missing}")
    if not lang_ok:
        reasons.append(f"Language quality check failed for {case.language.value}")

    return EvaluationCaseResult(
        case_id=case.case_id,
        category=case.category,
        retrieval_relevant=retrieval_ok,
        chapter_accurate=chapter_ok,
        citation_accurate=citation_ok,
        answer_correct=ans_ok,
        grounded_accurate=grounded_ok,
        language_appropriate=lang_ok,
        numerical_correct=num_ok,
        grounding_status=grounding_status,
        top_cited_page=top_page,
        failure_reasons=reasons,
    )


def summarize_evaluation(results: list[EvaluationCaseResult]) -> EvaluationSummary:
    total = len(results) or 1
    num_results = [r for r in results if r.numerical_correct is not None]
    num_total = len(num_results) or 1
    passed = sum(
        1
        for r in results
        if r.retrieval_relevant
        and r.chapter_accurate
        and r.citation_accurate
        and r.answer_correct
        and r.grounded_accurate
        and r.language_appropriate
    )
    return EvaluationSummary(
        total_cases=len(results),
        retrieval_relevance_pct=round(sum(1 for r in results if r.retrieval_relevant) / total * 100, 1),
        chapter_accuracy_pct=round(sum(1 for r in results if r.chapter_accurate) / total * 100, 1),
        citation_accuracy_pct=round(sum(1 for r in results if r.citation_accurate) / total * 100, 1),
        answer_correctness_pct=round(sum(1 for r in results if r.answer_correct) / total * 100, 1),
        groundedness_pct=round(sum(1 for r in results if r.grounded_accurate) / total * 100, 1),
        language_quality_pct=round(sum(1 for r in results if r.language_appropriate) / total * 100, 1),
        numerical_correctness_pct=round(sum(1 for r in num_results if r.numerical_correct) / num_total * 100, 1),
        passed_cases=passed,
        results=results,
    )
