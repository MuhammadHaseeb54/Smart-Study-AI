from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import logging
import re
import time

import httpx

from app.ai.general_knowledge import build_general_tutor_answer
from app.ai.numerical_solver import SolvedNumerical, solve_curriculum_numerical
from app.ai.prompts import ContextSourceBlock
from app.ai.query_processor import expand_cross_lingual_tokens, is_anaphoric_followup
from app.core.config import get_settings
from app.models.ai_tutor import AiTutorMode
from app.models.student import PreferredLanguage

logger = logging.getLogger(__name__)


class LLMProviderError(RuntimeError):
    """Raised when an external LLM provider times out, returns an error, or is misconfigured."""


@dataclass(frozen=True)
class ChatTurn:
    role: str  # "user" | "assistant"
    content: str


@dataclass(frozen=True)
class LLMGenerationRequest:
    system_prompt: str
    user_prompt: str
    original_question: str
    language: PreferredLanguage
    mode: AiTutorMode
    subject_name: str | None
    chapter_title: str | None
    sources: list[ContextSourceBlock] = field(default_factory=list)
    history: list[ChatTurn] = field(default_factory=list)
    temperature: float = 0.2
    max_tokens: int = 1200


@dataclass(frozen=True)
class LLMGenerationResult:
    content: str
    model_name: str
    token_usage: int | None = None


class LLMProvider(ABC):
    provider_name: str = "abstract"
    model_name: str = "unknown"

    @abstractmethod
    def generate(self, request: LLMGenerationRequest) -> LLMGenerationResult:
        """Generate an educational response for the given RAG request."""


class OpenAICompatibleLLMProvider(LLMProvider):
    provider_name = "openai_compatible"

    def __init__(
        self,
        *,
        model_name: str,
        api_key: str | None,
        base_url: str | None = None,
        timeout_seconds: float = 30.0,
        max_retries: int = 2,
    ) -> None:
        if not api_key:
            raise LLMProviderError(
                "LLM_API_KEY is required when LLM_PROVIDER=openai_compatible."
            )
        self.model_name = model_name
        self.api_key = api_key
        self.base_url = (base_url or "https://api.openai.com/v1").rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max(0, max_retries)

    def generate(self, request: LLMGenerationRequest) -> LLMGenerationResult:
        messages: list[dict[str, str]] = [{"role": "system", "content": request.system_prompt}]
        for turn in request.history:
            messages.append({"role": turn.role, "content": turn.content})
        messages.append({"role": "user", "content": request.user_prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }

        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = httpx.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=self.timeout_seconds,
                )
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(0.8 * (attempt + 1))
                    continue
                resp.raise_for_status()
                body = resp.json()
                text = body["choices"][0]["message"]["content"].strip()
                usage = (body.get("usage") or {}).get("total_tokens")
                return LLMGenerationResult(
                    content=text,
                    model_name=body.get("model") or self.model_name,
                    token_usage=int(usage) if usage is not None else None,
                )
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_err = exc
                if attempt < self.max_retries:
                    time.sleep(0.8 * (attempt + 1))
                    continue
            except Exception as exc:
                last_err = exc
                break

        raise LLMProviderError(f"OpenAI-compatible LLM request failed: {last_err}")


class GeminiLLMProvider(LLMProvider):
    provider_name = "gemini"

    def __init__(
        self,
        *,
        model_name: str,
        api_key: str | None,
        base_url: str | None = None,
        timeout_seconds: float = 30.0,
        max_retries: int = 2,
    ) -> None:
        if not api_key:
            raise LLMProviderError("LLM_API_KEY is required when LLM_PROVIDER=gemini.")
        self.model_name = model_name
        self.api_key = api_key
        self.base_url = (base_url or "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max(0, max_retries)

    def generate(self, request: LLMGenerationRequest) -> LLMGenerationResult:
        contents: list[dict[str, object]] = []
        for turn in request.history:
            gemini_role = "model" if turn.role == "assistant" else "user"
            contents.append({"role": gemini_role, "parts": [{"text": turn.content}]})
        contents.append({"role": "user", "parts": [{"text": request.user_prompt}]})

        payload = {
            "systemInstruction": {"parts": [{"text": request.system_prompt}]},
            "contents": contents,
            "generationConfig": {
                "temperature": request.temperature,
                "maxOutputTokens": request.max_tokens,
            },
        }
        url = f"{self.base_url}/models/{self.model_name}:generateContent"

        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = httpx.post(
                    url,
                    params={"key": self.api_key},
                    json=payload,
                    timeout=self.timeout_seconds,
                )
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(0.8 * (attempt + 1))
                    continue
                resp.raise_for_status()
                body = resp.json()
                parts = body["candidates"][0]["content"]["parts"]
                text = "\n".join(p.get("text", "") for p in parts if p.get("text")).strip()
                usage = (body.get("usageMetadata") or {}).get("totalTokenCount")
                return LLMGenerationResult(
                    content=text,
                    model_name=self.model_name,
                    token_usage=int(usage) if usage is not None else None,
                )
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_err = exc
                if attempt < self.max_retries:
                    time.sleep(0.8 * (attempt + 1))
                    continue
            except Exception as exc:
                last_err = exc
                break

        raise LLMProviderError(f"Gemini LLM request failed: {last_err}")


class AnthropicLLMProvider(LLMProvider):
    provider_name = "anthropic"

    def __init__(
        self,
        *,
        model_name: str,
        api_key: str | None,
        base_url: str | None = None,
        timeout_seconds: float = 30.0,
        max_retries: int = 2,
    ) -> None:
        if not api_key:
            raise LLMProviderError("LLM_API_KEY is required when LLM_PROVIDER=anthropic.")
        self.model_name = model_name
        self.api_key = api_key
        self.base_url = (base_url or "https://api.anthropic.com/v1").rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_retries = max(0, max_retries)

    def generate(self, request: LLMGenerationRequest) -> LLMGenerationResult:
        messages = [{"role": t.role, "content": t.content} for t in request.history]
        messages.append({"role": "user", "content": request.user_prompt})
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model_name,
            "system": request.system_prompt,
            "messages": messages,
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
        }

        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = httpx.post(
                    f"{self.base_url}/messages",
                    headers=headers,
                    json=payload,
                    timeout=self.timeout_seconds,
                )
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(0.8 * (attempt + 1))
                    continue
                resp.raise_for_status()
                body = resp.json()
                text = "\n".join(
                    b.get("text", "") for b in body.get("content", []) if b.get("type") == "text"
                ).strip()
                usage_obj = body.get("usage") or {}
                tokens = int(usage_obj.get("input_tokens", 0)) + int(usage_obj.get("output_tokens", 0))
                return LLMGenerationResult(
                    content=text,
                    model_name=body.get("model") or self.model_name,
                    token_usage=tokens or None,
                )
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                last_err = exc
                if attempt < self.max_retries:
                    time.sleep(0.8 * (attempt + 1))
                    continue
            except Exception as exc:
                last_err = exc
                break

        raise LLMProviderError(f"Anthropic LLM request failed: {last_err}")


class OllamaLLMProvider(LLMProvider):
    provider_name = "ollama"

    def __init__(
        self,
        *,
        model_name: str,
        base_url: str | None = None,
        timeout_seconds: float = 60.0,
    ) -> None:
        self.model_name = model_name
        self.base_url = (base_url or "http://localhost:11434").rstrip("/")
        self.timeout_seconds = timeout_seconds

    def generate(self, request: LLMGenerationRequest) -> LLMGenerationResult:
        messages = [{"role": "system", "content": request.system_prompt}]
        for turn in request.history:
            messages.append({"role": turn.role, "content": turn.content})
        messages.append({"role": "user", "content": request.user_prompt})
        try:
            resp = httpx.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model_name,
                    "messages": messages,
                    "stream": False,
                    "options": {"temperature": request.temperature},
                },
                timeout=self.timeout_seconds,
            )
            resp.raise_for_status()
            body = resp.json()
            text = (body.get("message") or {}).get("content", "").strip()
            eval_tokens = int(body.get("prompt_eval_count", 0)) + int(body.get("eval_count", 0))
            return LLMGenerationResult(
                content=text,
                model_name=body.get("model") or self.model_name,
                token_usage=eval_tokens or None,
            )
        except Exception as exc:
            raise LLMProviderError(f"Ollama LLM request failed: {exc}") from exc


class GroundedLocalSynthesizer(LLMProvider):
    """Zero-API-key textbook-grounded RAG synthesizer for local development & deterministic testing.

    Strictly synthesizes structured educational explanations ONLY from retrieved textbook chunks,
    attaching real [Source N] references and honoring English, Urdu, and Roman Urdu formatting.
    """

    provider_name = "grounded_local"

    def __init__(self, model_name: str = "grounded-rag-local-v1") -> None:
        self.model_name = model_name

    def generate(self, request: LLMGenerationRequest) -> LLMGenerationResult:
        lang = request.language
        sources = request.sources
        if not sources:
            general_body = build_general_tutor_answer(
                question=request.original_question,
                lang=lang,
                subject_name=request.subject_name,
                chapter_title=request.chapter_title,
            )
            return LLMGenerationResult(
                content=general_body,
                model_name=self.model_name,
                token_usage=max(40, int(len(general_body.split()) * 1.3)),
            )

        # Extract query-relevant sentences & formulas directly from retrieved chunks
        ranked_facts = self._extract_grounded_sentences(
            question=request.original_question,
            sources=sources,
            history=request.history,
        )
        formulas = self._extract_formulas(sources)
        examples = self._extract_examples(sources)
        key_terms = self._extract_definitions(sources)
        has_numbers = bool(re.search(r"\d", request.original_question))
        solved_numerical = solve_curriculum_numerical(request.original_question) if has_numbers else None

        if request.mode == AiTutorMode.CHAPTER_SUMMARY:
            body = self._format_chapter_summary(
                lang=lang,
                chapter_title=request.chapter_title or request.subject_name or "Selected Topic",
                facts=ranked_facts,
                formulas=formulas,
                key_terms=key_terms,
                sources=sources,
            )
        elif request.mode == AiTutorMode.NUMERICAL or solved_numerical is not None:
            body = self._format_numerical(
                lang=lang,
                question=request.original_question,
                has_numbers=has_numbers,
                facts=ranked_facts,
                formulas=formulas,
                solved=solved_numerical,
            )
        elif request.mode == AiTutorMode.EXAMPLES:
            body = self._format_examples(
                lang=lang,
                facts=ranked_facts,
                examples=examples,
            )
        elif request.mode == AiTutorMode.KEY_TERMS:
            body = self._format_key_terms(
                lang=lang,
                key_terms=key_terms,
                facts=ranked_facts,
            )
        else:
            body = self._format_explanation(
                lang=lang,
                beginner=request.mode == AiTutorMode.BEGINNER,
                facts=ranked_facts,
                formulas=formulas,
                examples=examples,
            )

        approx_tokens = max(50, int(len(body.split()) * 1.3))
        return LLMGenerationResult(
            content=body,
            model_name=self.model_name,
            token_usage=approx_tokens,
        )

    def _missing_evidence_reply(
        self,
        *,
        lang: PreferredLanguage,
        subject_name: str | None,
        chapter_title: str | None,
    ) -> str:
        scope = chapter_title or subject_name or "your selected syllabus"
        if lang == PreferredLanguage.URDU:
            return (
                f"### دستیاب منظور شدہ درسی کتب میں کافی معلومات موجود نہیں\n\n"
                f"مجھے دستیاب منظور شدہ درسی کتب (**{scope}**) میں اس سوال کا اعتماد کے ساتھ جواب دینے کے لیے کافی متعلقہ معلومات نہیں مل سکیں۔\n\n"
                "*(I could not find enough relevant information in the available approved textbooks to answer this confidently.)*\n\n"
                "**آپ اگلا قدم یہ کر سکتے ہیں:**\n"
                "- یقینی بنائیں کہ متعلقہ شائع شدہ کتاب AI Knowledge Base میں انڈیکس ہو چکی ہے۔\n"
                "- درست مضمون اور باب منتخب کر کے دوبارہ پوچھیں۔"
            )
        if lang == PreferredLanguage.ROMAN_URDU:
            return (
                f"### Approved Textbooks Mein Kaafi Maloomat Maujood Nahi\n\n"
                f"Mujhe available approved textbooks (**{scope}**) mein is sawal ka aetemaad se jawab dene ke liye kaafi mutaliqa maloomat nahi mil sakein. "
                "Main khud se textbook facts ya page numbers invent nahi karunga.\n\n"
                "*(I could not find enough relevant information in the available approved textbooks to answer this confidently.)*\n\n"
                "**Aap kya kar sakte hain:**\n"
                "- Sahi subject aur chapter select karein jiski published textbook indexed ho.\n"
                "- Apna sawal textbook ki اصطلاحات / terms ke saath dobara poochein."
            )
        return (
            f"### Insufficient Textbook Evidence\n\n"
            f"I could not find enough relevant information in the available approved textbooks (**{scope}**) "
            "to answer this confidently. I will not fabricate textbook citations or page numbers.\n\n"
            "**What you can try next:**\n"
            "- Confirm that the published textbook or chapter notes for this topic are uploaded and indexed.\n"
            "- Select the relevant subject or chapter, or rephrase using textbook terminology."
        )

    def _extract_grounded_sentences(
        self,
        *,
        question: str,
        sources: list[ContextSourceBlock],
        history: list[ChatTurn],
    ) -> list[tuple[str, int]]:
        context_text = question
        if history and is_anaphoric_followup(question):
            context_text = f"{question} {history[-1].content[:200]}"
        # Expand Urdu & Roman Urdu terms into English curriculum keywords so cross-lingual queries pick exact sentences!
        q_words = set(expand_cross_lingual_tokens(context_text)) | set(
            re.findall(r"[\w\u0600-\u06FF]{3,}", context_text.lower())
        )

        candidates: list[tuple[float, str, int]] = []
        seen_norm: set[str] = set()
        for src in sources:
            raw_sents = re.split(r"(?<=[.!?؟۔])\s+|\n+", src.chunk_text)
            for idx_pos, sent in enumerate(raw_sents):
                cleaned = " ".join(sent.strip().split())
                if len(cleaned) < 20:
                    continue
                norm_key = cleaned.lower()[:90]
                if norm_key in seen_norm:
                    continue
                seen_norm.add(norm_key)
                s_words = set(re.findall(r"[\w\u0600-\u06FF]{3,}", cleaned.lower()))
                overlap = len(q_words & s_words)
                is_bare_heading = len(cleaned) < 42 and not re.search(r"[.!?=۔]$", cleaned)
                score = (
                    src.relevance_score * 2.0
                    + overlap * 0.65
                    + (0.2 if idx_pos < 2 else 0.0)
                    - (1.2 if is_bare_heading else 0.0)
                )
                candidates.append((score, cleaned, src.index))

        candidates.sort(key=lambda x: -x[0])
        return [(text, src_idx) for _, text, src_idx in candidates[:6]]

    def _extract_formulas(self, sources: list[ContextSourceBlock]) -> list[tuple[str, int]]:
        found: list[tuple[str, int]] = []
        seen: set[str] = set()
        formula_re = re.compile(r"\b([A-Za-z][A-Za-z0-9_]{0,6}\s*=\s*[^,\n.;]{1,36})")
        for src in sources:
            for match in formula_re.findall(src.chunk_text):
                expr = " ".join(match.strip().split())
                if expr.lower() not in seen:
                    seen.add(expr.lower())
                    found.append((expr, src.index))
        return found[:4]

    def _extract_examples(self, sources: list[ContextSourceBlock]) -> list[tuple[str, int]]:
        found: list[tuple[str, int]] = []
        for src in sources:
            for sent in re.split(r"(?<=[.!?؟۔])\s+|\n+", src.chunk_text):
                cleaned = " ".join(sent.strip().split())
                if len(cleaned) >= 20 and re.search(
                    r"\b(?:example|for instance|e\.g\.|suppose|consider|misaal|مثال)\b",
                    cleaned,
                    re.I,
                ):
                    found.append((cleaned, src.index))
        return found[:3]

    def _extract_definitions(self, sources: list[ContextSourceBlock]) -> list[tuple[str, str, int]]:
        found: list[tuple[str, str, int]] = []
        def_re = re.compile(
            r"^([A-Z][A-Za-z0-9' \-]{2,45})\s*(?::|is defined as|states that|refers to|means)\s+(.{15,240})$"
        )
        for src in sources:
            for sent in re.split(r"(?<=[.!?])\s+|\n+", src.chunk_text):
                cleaned = " ".join(sent.strip().split())
                m = def_re.match(cleaned)
                if m:
                    found.append((m.group(1).strip(), m.group(2).strip(), src.index))
        return found[:5]

    def _format_explanation(
        self,
        *,
        lang: PreferredLanguage,
        beginner: bool,
        facts: list[tuple[str, int]],
        formulas: list[tuple[str, int]],
        examples: list[tuple[str, int]],
    ) -> str:
        lead_text, lead_src = facts[0] if facts else ("", 1)
        detail_facts = facts[1:4]

        if lang == PreferredLanguage.URDU:
            lines = [
                "### براہِ راست جواب",
                f"درسی کتاب کے شائع شدہ مواد کے مطابق: {lead_text} [Source {lead_src}]",
                "",
                "### سادہ وضاحت" if beginner else "### تفصیلی وضاحت",
            ]
            for fact, src_i in detail_facts:
                lines.append(f"- {fact} [Source {src_i}]")
            if formulas:
                lines.extend(["", "### اہم فارمولا"])
                for f_expr, src_i in formulas[:2]:
                    lines.append(f"- `{f_expr}` [Source {src_i}]")
            if examples:
                lines.extend(["", "### کتاب کی مثال"])
                lines.append(f"{examples[0][0]} [Source {examples[0][1]}]")
            lines.extend(
                [
                    "",
                    "### مختصر خلاصہ",
                    "یہ وضاحت صرف آپ کی منتخب کردہ شائع شدہ درسی کتاب کے متعلقہ صفحات سے اخذ کی گئی ہے۔",
                ]
            )
            return "\n".join(lines)

        if lang == PreferredLanguage.ROMAN_URDU:
            lines = [
                "### Seedha Jawab",
                f"Aap ki textbook ke mutabiq: {lead_text} [Source {lead_src}]",
                "",
                "### Bilkul Aasaan Alfaaz Mein Samjhein" if beginner else "### Aasaan Wazahat",
            ]
            if detail_facts:
                for idx, (fact, src_i) in enumerate(detail_facts, start=1):
                    lines.append(f"{idx}. {fact} [Source {src_i}]")
            else:
                lines.append(f"1. Is concept ka bunyadi point yeh hai: {lead_text} [Source {lead_src}]")
            if formulas:
                lines.extend(["", "### Aham Formula"])
                for f_expr, src_i in formulas[:2]:
                    lines.append(f"- `{f_expr}` [Source {src_i}]")
            if examples:
                lines.extend(["", "### Textbook Misaal"])
                lines.append(f"- {examples[0][0]} [Source {examples[0][1]}]")
            lines.extend(
                [
                    "",
                    "### Mukhtasar Khulasa",
                    f"Upar di gayi maloomat seedhi aap ki published textbook se li gayi hai ([Source {lead_src}]). "
                    "Agar aap chahein to main isay aur simple example ke saath samjha sakta hoon.",
                ]
            )
            return "\n".join(lines)

        # English
        lines = [
            "### Direct Answer",
            f"{lead_text} [Source {lead_src}]",
            "",
            "### Beginner-Friendly Breakdown" if beginner else "### Explanation",
        ]
        for idx, (fact, src_i) in enumerate(detail_facts, start=1):
            lines.append(f"{idx}. {fact} [Source {src_i}]")
        if formulas:
            lines.extend(["", "### Key Formula"])
            for f_expr, src_i in formulas[:2]:
                lines.append(f"- `{f_expr}` [Source {src_i}]")
        if examples:
            lines.extend(["", "### Textbook Example"])
            lines.append(f"{examples[0][0]} [Source {examples[0][1]}]")
        lines.extend(
            [
                "",
                "### Short Summary",
                f"This explanation is grounded directly in the retrieved textbook passages listed below ([Source {lead_src}]).",
            ]
        )
        return "\n".join(lines)

    def _format_chapter_summary(
        self,
        *,
        lang: PreferredLanguage,
        chapter_title: str,
        facts: list[tuple[str, int]],
        formulas: list[tuple[str, int]],
        key_terms: list[tuple[str, str, int]],
        sources: list[ContextSourceBlock],
    ) -> str:
        headings = list(
            dict.fromkeys(src.section_heading for src in sources if src.section_heading)
        )[:5]
        if lang == PreferredLanguage.ROMAN_URDU:
            lines = [f"### Chapter Summary: {chapter_title}", ""]
            if headings:
                lines.append("#### Aham Headings")
                for h in headings:
                    lines.append(f"- {h}")
                lines.append("")
            lines.append("#### Bunyadi Concepts")
            for fact, src_i in facts[:5]:
                lines.append(f"- {fact} [Source {src_i}]")
            if formulas:
                lines.extend(["", "#### Aham Formulas"])
                for f_expr, src_i in formulas:
                    lines.append(f"- `{f_expr}` [Source {src_i}]")
            return "\n".join(lines)

        if lang == PreferredLanguage.URDU:
            lines = [f"### باب کا خلاصہ: {chapter_title}", ""]
            if headings:
                lines.append("#### اہم عنوانات")
                for h in headings:
                    lines.append(f"- {h}")
                lines.append("")
            lines.append("#### کلیدی نکات")
            for fact, src_i in facts[:5]:
                lines.append(f"- {fact} [Source {src_i}]")
            if formulas:
                lines.extend(["", "#### اہم فارمولے"])
                for f_expr, src_i in formulas:
                    lines.append(f"- `{f_expr}` [Source {src_i}]")
            return "\n".join(lines)

        lines = [f"### Chapter Summary: {chapter_title}", ""]
        if headings:
            lines.append("#### Important Headings")
            for h in headings:
                lines.append(f"- {h}")
            lines.append("")
        if key_terms:
            lines.append("#### Key Definitions")
            for term, defn, src_i in key_terms[:4]:
                lines.append(f"- **{term}**: {defn} [Source {src_i}]")
            lines.append("")
        lines.append("#### Key Concepts")
        for fact, src_i in facts[:5]:
            lines.append(f"- {fact} [Source {src_i}]")
        if formulas:
            lines.extend(["", "#### Important Formulas"])
            for f_expr, src_i in formulas:
                lines.append(f"- `{f_expr}` [Source {src_i}]")
        return "\n".join(lines)

    def _format_numerical(
        self,
        *,
        lang: PreferredLanguage,
        question: str,
        has_numbers: bool,
        facts: list[tuple[str, int]],
        formulas: list[tuple[str, int]],
        solved: SolvedNumerical | None = None,
    ) -> str:
        ref_src = formulas[0][1] if formulas else (facts[0][1] if facts else 1)
        formula_line = (
            f"`{formulas[0][0]}` [Source {formulas[0][1]}]"
            if formulas
            else (
                f"{facts[0][0]} [Source {facts[0][1]}]"
                if facts
                else "Relevant formula from textbook"
            )
        )
        if solved is not None and solved.verified:
            if lang == PreferredLanguage.URDU:
                lines = [
                    f"### مرحلہ وار عددی حل ({solved.formula_name})",
                    "",
                    "**دی گئی اقدار (Given):**",
                    *[f"- {g}" for g in solved.given_lines],
                    f"- **مطلوب (Required):** {solved.required}",
                    f"- **فارمولا:** `{solved.formula}` [Source {ref_src}]",
                    "",
                    "**حساب کے مراحل (Calculation Steps):**",
                    *[f"{i}. {st}" for i, st in enumerate(solved.steps, start=1)],
                    "",
                    f"### حتمی جواب: `{solved.final_answer}`",
                ]
                return "\n".join(lines)
            if lang == PreferredLanguage.ROMAN_URDU:
                lines = [
                    f"### Step-by-Step Numerical Solution ({solved.formula_name})",
                    "",
                    "**Di Gayi Values (Given):**",
                    *[f"- {g}" for g in solved.given_lines],
                    f"- **Maloom Karna Hai (Required):** {solved.required}",
                    f"- **Textbook Formula:** `{solved.formula}` [Source {ref_src}]",
                    "",
                    "**Hal Karne Ke Marahil:**",
                    *[f"{i}. {st}" for i, st in enumerate(solved.steps, start=1)],
                    "",
                    f"### Final Jawab: `{solved.final_answer}` *(verified)*",
                ]
                return "\n".join(lines)
            lines = [
                f"### Step-by-Step Numerical Solution ({solved.formula_name})",
                "",
                "**Given Data:**",
                *[f"- {g}" for g in solved.given_lines],
                f"- **Required:** {solved.required}",
                f"- **Formula:** `{solved.formula}` [Source {ref_src}]",
                "",
                "**Substitution & Calculation:**",
                *[f"{i}. {st}" for i, st in enumerate(solved.steps, start=1)],
                "",
                f"### Final Answer: `{solved.final_answer}` *(mathematically verified)*",
            ]
            if facts:
                lines.append(f"\n*Textbook Reference:* {facts[0][0]} [Source {facts[0][1]}]")
            return "\n".join(lines)

        if not has_numbers:
            if lang == PreferredLanguage.ROMAN_URDU:
                return (
                    "### Numerical Solve Karne Ke Liye Values Darkaar Hain\n\n"
                    f"**Textbook Formula / Principle:** {formula_line}\n\n"
                    "Aap ke sawal mein specific numerical values (jaise mass, acceleration, voltage, ya coefficients) "
                    "nahi di gayi. Main khud se numbers farz nahi karunga — brah-e-meharbani Given values likh kar bhejein "
                    "taake main step-by-step SI units ke saath hal kar sakoon."
                )
            if lang == PreferredLanguage.URDU:
                return (
                    "### عددی مسئلہ حل کرنے کے لیے دی گئی اقدار درکار ہیں\n\n"
                    f"**متعلقہ فارمولا:** {formula_line}\n\n"
                    "آپ کے سوال میں عددی اقدار موجود نہیں ہیں۔ براہِ کرم معلوم اقدار اور اکائیاں فراہم کریں "
                    "تاکہ مرحلہ وار حل پیش کیا جا سکے۔"
                )
            return (
                "### Numerical Values Needed\n\n"
                f"**Relevant Textbook Formula / Rule:** {formula_line}\n\n"
                "Your question does not include specific numerical values. To avoid inventing values, "
                "please share the given numbers and units (for example: `m = 5 kg, a = 2 m/s^2`), "
                "and I will walk through the step-by-step substitution and units."
            )

        numbers = re.findall(r"\b\d+(?:\.\d+)?(?:\s*[A-Za-z/^0-9]+)?", question)[:6]
        given_str = ", ".join(numbers)
        if lang == PreferredLanguage.ROMAN_URDU:
            lines = [
                "### Step-by-Step Numerical Guide",
                f"1. **Given Values:** {given_str}",
                f"2. **Relevant Textbook Formula:** {formula_line}",
                "3. **Steps:** Formula mein Given values SI units ke saath substitute karein aur calculation complete karein.",
            ]
            for fact, src_i in facts[:2]:
                lines.append(f"- Textbook reference: {fact} [Source {src_i}]")
            return "\n".join(lines)

        lines = [
            "### Step-by-Step Numerical Explanation",
            f"1. **Given Values Identified:** {given_str}",
            f"2. **Relevant Formula:** {formula_line}",
            "3. **Method:** Convert all quantities to standard SI units, substitute into the formula above, compute the value, and state the final SI unit clearly.",
        ]
        for fact, src_i in facts[:2]:
            lines.append(f"- Supporting textbook rule: {fact} [Source {src_i}]")
        return "\n".join(lines)

    def _format_examples(
        self,
        *,
        lang: PreferredLanguage,
        facts: list[tuple[str, int]],
        examples: list[tuple[str, int]],
    ) -> str:
        example_texts = {ex for ex, _ in examples}
        core_fact = next((f for f in facts if f[0] not in example_texts), facts[0] if facts else None)

        if lang == PreferredLanguage.URDU:
            lines = ["### آسان مثالیں اور وضاحت", ""]
            if core_fact:
                lines.append(f"**بنیادی تصور:** {core_fact[0]} [Source {core_fact[1]}]")
                lines.append("")
            if examples:
                lines.append("**درسی کتاب کی مثالیں:**")
                for ex, src_i in examples:
                    lines.append(f"- {ex} [Source {src_i}]")
            return "\n".join(lines)

        if lang == PreferredLanguage.ROMAN_URDU:
            lines = ["### Aasaan Examples aur Wazahat", ""]
            if core_fact:
                lines.append(f"**Bunyadi Concept:** {core_fact[0]} [Source {core_fact[1]}]")
                lines.append("")
            if examples:
                lines.append("**Textbook se Example:**")
                for ex, src_i in examples:
                    lines.append(f"- {ex} [Source {src_i}]")
            else:
                lines.append("**Textbook Concept par Mabni Points:**")
                for fact, src_i in facts[1:3]:
                    lines.append(f"- {fact} [Source {src_i}]")
            return "\n".join(lines)

        lines = ["### Concept & Examples", ""]
        if core_fact:
            lines.append(f"**Core Concept:** {core_fact[0]} [Source {core_fact[1]}]")
            lines.append("")
        if examples:
            lines.append("**From Your Textbook:**")
            for ex, src_i in examples:
                lines.append(f"- {ex} [Source {src_i}]")
        else:
            lines.append("**Supporting Textbook Details:**")
            for fact, src_i in facts[1:3]:
                lines.append(f"- {fact} [Source {src_i}]")
            lines.append(
                "\n*(No dedicated textbook example block was extracted in these passages; the points above are verified textbook facts.)*"
            )
        return "\n".join(lines)

    def _format_key_terms(
        self,
        *,
        lang: PreferredLanguage,
        key_terms: list[tuple[str, str, int]],
        facts: list[tuple[str, int]],
    ) -> str:
        heading = (
            "### اہم اصطلاحات اور تعریفیں"
            if lang == PreferredLanguage.URDU
            else "### Aham Terms aur Tareefein"
            if lang == PreferredLanguage.ROMAN_URDU
            else "### Key Terms & Definitions"
        )
        lines = [heading, ""]
        if key_terms:
            for term, defn, src_i in key_terms:
                lines.append(f"- **{term}**: {defn} [Source {src_i}]")
        else:
            for fact, src_i in facts[:4]:
                lines.append(f"- {fact} [Source {src_i}]")
        return "\n".join(lines)


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    provider_key = settings.LLM_PROVIDER.lower()
    if provider_key == "gemini":
        return GeminiLLMProvider(
            model_name=settings.LLM_MODEL,
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
            max_retries=settings.LLM_MAX_RETRIES,
        )
    if provider_key == "openai_compatible":
        return OpenAICompatibleLLMProvider(
            model_name=settings.LLM_MODEL,
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
            max_retries=settings.LLM_MAX_RETRIES,
        )
    if provider_key == "anthropic":
        return AnthropicLLMProvider(
            model_name=settings.LLM_MODEL,
            api_key=settings.LLM_API_KEY,
            base_url=settings.LLM_BASE_URL,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
            max_retries=settings.LLM_MAX_RETRIES,
        )
    if provider_key == "ollama":
        return OllamaLLMProvider(
            model_name=settings.LLM_MODEL,
            base_url=settings.LLM_BASE_URL,
            timeout_seconds=settings.LLM_TIMEOUT_SECONDS,
        )
    return GroundedLocalSynthesizer(model_name=settings.LLM_MODEL or "grounded-rag-local-v1")
