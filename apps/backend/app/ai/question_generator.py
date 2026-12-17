from __future__ import annotations

from dataclasses import dataclass, field
import json
import logging
import re
import uuid

from app.ai.llm import (
    GroundedLocalSynthesizer,
    LLMGenerationRequest,
    LLMProvider,
    LLMProviderError,
    get_llm_provider,
)
from app.ai.paper_extractor import compute_question_content_hash
from app.ai.prompts import ContextSourceBlock
from app.models.ai_tutor import AiTutorMode
from app.models.assessment import DifficultyLevel, QuestionLanguage, QuestionType
from app.models.student import PreferredLanguage
from app.services.retrieval_service import RetrievedChunkHit

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class GeneratedOptionDraft:
    label: str
    text: str
    is_correct: bool


@dataclass(frozen=True)
class GeneratedQuestionDraft:
    question_text: str
    question_type: QuestionType
    difficulty_level: DifficultyLevel
    language: QuestionLanguage
    marks: float
    explanation: str
    correct_answer: str
    options: list[GeneratedOptionDraft] = field(default_factory=list)
    source_book_id: uuid.UUID | None = None
    source_page: int | None = None
    content_hash: str = ""


class RagQuestionGenerator:
    """Generates textbook-grounded practice questions strictly from Phase 4 retrieved chunks.

    All generated questions are strictly labeled as `ai_generated` with `verification_status='pending'`
    so they never enter the shared verified Question Bank without explicit Admin verification.
    """

    def __init__(self, *, llm_provider: LLMProvider | None = None) -> None:
        self.llm_provider = llm_provider

    def generate(
        self,
        *,
        hits: list[RetrievedChunkHit],
        subject_name: str,
        chapter_title: str | None,
        topic_name: str | None,
        question_type: QuestionType = QuestionType.MCQ,
        difficulty: DifficultyLevel = DifficultyLevel.MEDIUM,
        language: PreferredLanguage = PreferredLanguage.ENGLISH,
        count: int = 5,
        existing_hashes: set[str] | None = None,
    ) -> list[GeneratedQuestionDraft]:
        target_count = max(1, min(10, count))
        seen_hashes = set(existing_hashes or set())
        provider = self.llm_provider or get_llm_provider()

        if not hits:
            return []

        drafts: list[GeneratedQuestionDraft] = []
        if not isinstance(provider, GroundedLocalSynthesizer):
            try:
                drafts = self._generate_via_llm(
                    provider=provider,
                    hits=hits,
                    subject_name=subject_name,
                    chapter_title=chapter_title,
                    topic_name=topic_name,
                    question_type=question_type,
                    difficulty=difficulty,
                    language=language,
                    count=target_count,
                )
            except (LLMProviderError, Exception) as exc:
                logger.warning("External LLM question generation failed; using grounded local textbook synthesizer: %s", exc)
                drafts = []

        # Strictly generate from retrieved approved textbook hits (English, Urdu, and Roman Urdu)
        if len(drafts) < target_count:
            local_drafts = self._generate_grounded_local(
                hits=hits,
                subject_name=subject_name,
                chapter_title=chapter_title,
                topic_name=topic_name,
                question_type=question_type,
                difficulty=difficulty,
                language=language,
                count=target_count,
            )
            drafts.extend(local_drafts)

        validated: list[GeneratedQuestionDraft] = []
        for draft in drafts:
            if not self._validate_draft(draft):
                continue
            if draft.content_hash in seen_hashes:
                continue
            seen_hashes.add(draft.content_hash)
            validated.append(draft)
            if len(validated) >= target_count:
                break

        return validated

    def _validate_draft(self, draft: GeneratedQuestionDraft) -> bool:
        if draft.source_book_id is None:
            return False
        if not draft.question_text or len(draft.question_text.strip()) < 12:
            return False
        if not draft.explanation or len(draft.explanation.strip()) < 10:
            return False
        if draft.question_type == QuestionType.MCQ:
            if len(draft.options) < 4:
                return False
            correct_opts = [o for o in draft.options if o.is_correct]
            if len(correct_opts) != 1:
                return False
            unique_texts = {o.text.strip().lower() for o in draft.options if o.text.strip()}
            if len(unique_texts) < 4:
                return False
        return True

    def _generate_via_llm(
        self,
        *,
        provider: LLMProvider,
        hits: list[RetrievedChunkHit],
        subject_name: str,
        chapter_title: str | None,
        topic_name: str | None,
        question_type: QuestionType,
        difficulty: DifficultyLevel,
        language: PreferredLanguage,
        count: int,
    ) -> list[GeneratedQuestionDraft]:
        source_blocks = [
            ContextSourceBlock(
                index=idx,
                resource_title=hit.resource_title,
                chapter_title=hit.chapter_title,
                page_start=hit.chunk.page_start,
                page_end=hit.chunk.page_end,
                section_heading=hit.chunk.section_heading,
                chunk_text=hit.chunk.chunk_text[:1100],
                relevance_score=hit.combined_score,
            )
            for idx, hit in enumerate(hits[:5], start=1)
        ]
        context_text = "\n\n".join(
            f"[Source {sb.index}: {sb.resource_title}, Page {sb.page_start or '?'}]\n{sb.chunk_text}"
            for sb in source_blocks
        )
        system_prompt = (
            "You are an exam question author for Punjab Board (Pakistan) Class 8-10 students. "
            "Generate strictly textbook-grounded practice questions using ONLY the provided sources. "
            "Return ONLY valid JSON: an array of objects with keys: "
            "question_text, explanation, correct_answer, source_index, options (array of {label, text, is_correct} with 4 items for MCQ, or empty array for short_answer/numerical)."
        )
        user_prompt = (
            f"Subject: {subject_name}\n"
            f"Chapter: {chapter_title or 'Selected syllabus'}\n"
            f"Topic: {topic_name or 'General'}\n"
            f"Question Type: {question_type.value}\n"
            f"Difficulty: {difficulty.value}\n"
            f"Language: {language.value}\n"
            f"Count: {count}\n\n"
            f"TEXTBOOK SOURCES:\n{context_text}"
        )
        result = provider.generate(
            LLMGenerationRequest(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                original_question=f"Generate {count} {question_type.value} questions for {topic_name or chapter_title or subject_name}",
                language=language,
                mode=AiTutorMode.EXPLAIN,
                subject_name=subject_name,
                chapter_title=chapter_title,
                sources=source_blocks,
                temperature=0.2,
                max_tokens=1600,
            )
        )
        raw = result.content.strip()
        json_match = re.search(r"\[.*\]", raw, re.DOTALL)
        if not json_match:
            return []
        items = json.loads(json_match.group(0))
        if not isinstance(items, list):
            return []

        q_lang = self._map_language(language)
        drafts: list[GeneratedQuestionDraft] = []
        for item in items:
            if not isinstance(item, dict):
                continue
            q_text = str(item.get("question_text") or "").strip()
            explanation = str(item.get("explanation") or "").strip()
            correct_answer = str(item.get("correct_answer") or "").strip()
            src_idx = int(item.get("source_index") or 1)
            hit = hits[min(max(src_idx - 1, 0), len(hits) - 1)]

            opts: list[GeneratedOptionDraft] = []
            for idx_o, opt in enumerate(item.get("options") or []):
                if not isinstance(opt, dict):
                    continue
                lbl = str(opt.get("label") or chr(65 + idx_o)).strip().upper()[:4]
                txt = str(opt.get("text") or "").strip()
                is_c = bool(opt.get("is_correct"))
                if txt:
                    opts.append(GeneratedOptionDraft(label=lbl, text=txt, is_correct=is_c))
                    if is_c and not correct_answer:
                        correct_answer = txt

            ref_suffix = (
                f" (Textbook reference: {hit.resource_title}, Page {hit.chunk.page_start})"
                if hit.chunk.page_start
                else f" (Textbook reference: {hit.resource_title})"
            )
            if hit.resource_title not in explanation:
                explanation = f"{explanation}{ref_suffix}"

            c_hash = compute_question_content_hash(q_text, [o.text for o in opts] if opts else None)
            drafts.append(
                GeneratedQuestionDraft(
                    question_text=q_text,
                    question_type=question_type,
                    difficulty_level=difficulty,
                    language=q_lang,
                    marks=1.0 if question_type == QuestionType.MCQ else 2.0,
                    explanation=explanation,
                    correct_answer=correct_answer,
                    options=opts,
                    source_book_id=hit.chunk.book_id,
                    source_page=hit.chunk.page_start,
                    content_hash=c_hash,
                )
            )
        return drafts

    def _generate_grounded_local(
        self,
        *,
        hits: list[RetrievedChunkHit],
        subject_name: str,
        chapter_title: str | None,
        topic_name: str | None,
        question_type: QuestionType,
        difficulty: DifficultyLevel,
        language: PreferredLanguage,
        count: int,
    ) -> list[GeneratedQuestionDraft]:
        """Deterministic textbook-grounded question synthesizer using definitions, formulas, and key sentences."""
        q_lang = self._map_language(language)
        drafts: list[GeneratedQuestionDraft] = []

        # Collect factual definitions, formulas, and statements strictly from retrieved textbook chunks
        fact_records: list[tuple[str, str, str, RetrievedChunkHit]] = []
        # Each record: (term_or_concept, answer_text, full_sentence, hit)
        def_re = re.compile(
            r"^([A-Z][A-Za-z0-9' \-]{2,48}?)\s+(?:is defined as|is called|refers to|means|states that|is the)\s+(.{15,220})$"
        )
        formula_re = re.compile(r"\b([A-Za-z][A-Za-z0-9_]{0,8}\s*=\s*[^,\n.;]{1,36})")

        all_key_terms: list[str] = []
        all_formulas: list[str] = []

        for hit in hits:
            sentences = re.split(r"(?<=[.!?])\s+|\n+", hit.chunk.chunk_text)
            for raw_sent in sentences:
                sent = " ".join(raw_sent.strip().split())
                if len(sent) < 22:
                    continue
                m_def = def_re.match(sent)
                if m_def:
                    term = m_def.group(1).strip(" :-")
                    body = m_def.group(2).strip().rstrip(".")
                    if len(term) >= 3 and len(body) >= 12:
                        all_key_terms.append(term)
                        fact_records.append((term, body, sent, hit))
                for m_form in formula_re.findall(sent):
                    expr = " ".join(m_form.strip().split())
                    if len(expr) >= 4 and expr not in all_formulas:
                        all_formulas.append(expr)
                        fact_records.append((f"formula ({expr})", expr, sent, hit))

            # Also keep rich factual sentences as fallback statements
            for raw_sent in sentences:
                sent = " ".join(raw_sent.strip().split())
                if 35 <= len(sent) <= 220 and not sent.endswith("?"):
                    fact_records.append(("", sent.rstrip("."), sent, hit))

        # Build language-aware distractor pool from other statements in the same subject/chapter
        if language == PreferredLanguage.URDU:
            subject_distractors = [
                "ایک ایسی مقدار جو ہر حالت میں مستقل رہتی ہے",
                "موجودہ باب کے اصول سے غیر متعلق خصوصیت",
                "وہ قیمت جو معیاری نصابی مسائل میں ہمیشہ صفر ہوتی ہے",
                "یہ شرط صرف تب لاگو ہوتی ہے جب کوئی تعلق موجود نہ ہو",
                "اس باب کی درسی کتاب میں بیان کردہ شرائط میں سے کوئی نہیں",
            ]
        elif language == PreferredLanguage.ROMAN_URDU:
            subject_distractors = [
                "Aisi miqdar jo har haalat mein mustaqil rehti hai",
                "Is chapter ke usool se ghair mutaliqa khasoosiyat",
                "Woh qeemat jo standard board sawalaat mein hamesha zero hoti hai",
                "Yeh shart sirf tab laagu hoti hai jab koi taaluq na ho",
                "Is chapter ki textbook mein di gayi sharton mein se koi nahi",
            ]
        else:
            subject_distractors = [
                "A quantity that remains constant regardless of physical conditions",
                "An unrelated property outside the defined chapter principle",
                "A value that is always zero in standard board syllabus problems",
                "A condition that only applies when no mathematical relationship exists",
                "None of the textbook conditions described in this chapter",
            ]
        formula_distractors = [
            "y = x + 0",
            "F = m / a",
            "V = I / R",
            "x = b / (2a)",
            "a = F * m",
        ]

        scope_label = topic_name or chapter_title or subject_name

        for idx, (term, answer_body, sentence, hit) in enumerate(fact_records):
            if len(drafts) >= count:
                break

            page_ref = (
                f"{hit.resource_title}, Page {hit.chunk.page_start}"
                if hit.chunk.page_start
                else hit.resource_title
            )
            if language == PreferredLanguage.URDU:
                explanation = f"درسی کتاب کا حوالہ ({page_ref}): \"{sentence}\""
            elif language == PreferredLanguage.ROMAN_URDU:
                explanation = f"Textbook hawala ({page_ref}): \"{sentence}\""
            else:
                explanation = f"Grounded in {page_ref}: \"{sentence}\""

            if question_type == QuestionType.MCQ:
                if term.startswith("formula ("):
                    masked = re.sub(re.escape(answer_body), "______", sentence)
                    if language == PreferredLanguage.URDU:
                        q_text = f"{scope_label} کی درسی کتاب کے مطابق درج ذیل کلیہ مکمل کریں: \"{masked}\"؟"
                    elif language == PreferredLanguage.ROMAN_URDU:
                        q_text = f"{scope_label} ki textbook ke mutabiq konsa formula durust hai: \"{masked}\"?"
                    else:
                        q_text = (
                            f"According to {scope_label}, which mathematical relation matches the textbook rule: "
                            f"\"{masked}\"?"
                        )
                    correct_opt = answer_body
                    distractors = [f for f in all_formulas if f != correct_opt] + [
                        d for d in formula_distractors if d != correct_opt
                    ]
                elif term:
                    if language == PreferredLanguage.URDU:
                        q_text = f"{scope_label} کے مطابق \"{term}\" کی درست وضاحت کون سی ہے؟"
                    elif language == PreferredLanguage.ROMAN_URDU:
                        q_text = f"{scope_label} ke mutabiq \"{term}\" ki sahi wazahat konsi hai?"
                    else:
                        q_text = f"In {scope_label}, which statement accurately describes {term}?"
                    correct_opt = answer_body[:160]
                    other_bodies = [
                        rec[1][:160]
                        for rec in fact_records
                        if rec[1] != answer_body and len(rec[1]) >= 16 and rec[0] != term
                    ]
                    distractors = other_bodies + subject_distractors
                else:
                    if language == PreferredLanguage.URDU:
                        q_text = f"آپ کی {scope_label} کی درسی کتاب کے مطابق درج ذیل میں سے کون سا بیان درست ہے؟"
                    elif language == PreferredLanguage.ROMAN_URDU:
                        q_text = f"Aap ki {scope_label} ki textbook ke mutabiq in mein se konsa bayan durust hai?"
                    else:
                        q_text = f"Based on your {scope_label} textbook, which of the following statements is accurate?"
                    correct_opt = answer_body[:160]
                    other_bodies = [
                        rec[1][:160]
                        for rec in fact_records
                        if rec[1] != answer_body and len(rec[1]) >= 20
                    ]
                    distractors = other_bodies + subject_distractors

                unique_distractors: list[str] = []
                seen_opt_lower = {correct_opt.lower()}
                for d in distractors:
                    d_clean = d.strip()
                    if d_clean and d_clean.lower() not in seen_opt_lower:
                        seen_opt_lower.add(d_clean.lower())
                        unique_distractors.append(d_clean)
                    if len(unique_distractors) == 3:
                        break

                if len(unique_distractors) < 3:
                    continue

                # Rotate correct option position deterministically (A, B, C, D)
                correct_pos = idx % 4
                ordered_texts = list(unique_distractors)
                ordered_texts.insert(correct_pos, correct_opt)
                labels = ["A", "B", "C", "D"]
                options = [
                    GeneratedOptionDraft(
                        label=labels[i],
                        text=ordered_texts[i],
                        is_correct=(i == correct_pos),
                    )
                    for i in range(4)
                ]
                c_hash = compute_question_content_hash(q_text, ordered_texts)
                drafts.append(
                    GeneratedQuestionDraft(
                        question_text=q_text,
                        question_type=QuestionType.MCQ,
                        difficulty_level=difficulty,
                        language=q_lang,
                        marks=1.0,
                        explanation=explanation,
                        correct_answer=correct_opt,
                        options=options,
                        source_book_id=hit.chunk.book_id,
                        source_page=hit.chunk.page_start,
                        content_hash=c_hash,
                    )
                )
            else:
                if term and not term.startswith("formula ("):
                    q_text = f"Define {term} with reference to {scope_label}."
                elif term.startswith("formula ("):
                    q_text = f"State and briefly explain the formula used in {scope_label}: {answer_body}."
                else:
                    q_text = f"Briefly explain the following textbook concept from {scope_label}: \"{sentence[:90]}...\"?"
                c_hash = compute_question_content_hash(q_text)
                drafts.append(
                    GeneratedQuestionDraft(
                        question_text=q_text,
                        question_type=question_type,
                        difficulty_level=difficulty,
                        language=q_lang,
                        marks=2.0 if question_type == QuestionType.SHORT_ANSWER else 4.0,
                        explanation=explanation,
                        correct_answer=sentence,
                        options=[],
                        source_book_id=hit.chunk.book_id,
                        source_page=hit.chunk.page_start,
                        content_hash=c_hash,
                    )
                )

        return drafts

    @staticmethod
    def _map_language(lang: PreferredLanguage) -> QuestionLanguage:
        if lang == PreferredLanguage.URDU:
            return QuestionLanguage.URDU
        if lang == PreferredLanguage.ROMAN_URDU:
            return QuestionLanguage.ROMAN_URDU
        return QuestionLanguage.ENGLISH
