from __future__ import annotations

import json
import logging
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.embeddings import EmbeddingProvider
from app.ai.llm import (
    ChatTurn,
    LLMGenerationRequest,
    LLMProvider,
    LLMProviderError,
    get_llm_provider,
)
from app.ai.prompts import (
    ContextSourceBlock,
    build_follow_up_suggestions,
    build_system_prompt,
    build_user_rag_prompt,
)
from app.core.config import get_settings
from app.core.logging_config import sanitize_log_text
from app.core.security import utc_now
from app.models.ai_tutor import (
    AiConversation,
    AiGroundingStatus,
    AiMessage,
    AiMessageFeedback,
    AiMessageRole,
    AiMessageSource,
    AiResponseStatus,
    AiTutorMode,
)
from app.models.content import ContentStatus
from app.models.student import PreferredLanguage, StudentProfile
from app.models.user import User
from app.repositories.ai_repository import AiRepository
from app.schemas.academic import AcademicClassResponse, EducationBoardResponse, SubjectResponse
from app.schemas.ai_tutor import (
    AiActionRequest,
    AiConversationCreateRequest,
    AiConversationDetailResponse,
    AiConversationSummaryResponse,
    AiConversationUpdateRequest,
    AiFollowUpRequest,
    AiMessageFeedbackRequest,
    AiMessageFeedbackResponse,
    AiMessageResponse,
    AiMessageSourceResponse,
    AiSendMessageRequest,
    AiSendMessageResponse,
    AiTutorContextResponse,
)
from app.services.retrieval_service import RetrievalService

logger = logging.getLogger(__name__)


class TutorService:
    """Orchestrates student conversations, context-aware RAG Q&A, special modes, citations & feedback."""

    def __init__(
        self,
        db: Session,
        *,
        llm_provider: LLMProvider | None = None,
        embedding_provider: EmbeddingProvider | None = None,
    ) -> None:
        self.db = db
        self.repo = AiRepository(db)
        self.retrieval = RetrievalService(db, embedding_provider=embedding_provider)
        self.llm_provider = llm_provider

    # -------------------------------------------------------------------------
    # Profile & Authorization Helpers
    # -------------------------------------------------------------------------
    def _require_student_profile(self, user: User) -> StudentProfile:
        profile = self.repo.get_student_profile_by_user_id(user.id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please complete academic onboarding before using the AI Tutor.",
            )
        return profile

    def _validate_subject_and_chapter(
        self,
        profile: StudentProfile,
        subject_id: uuid.UUID | None,
        chapter_id: uuid.UUID | None,
    ) -> tuple[uuid.UUID | None, uuid.UUID | None]:
        selected_ids = {link.subject_id for link in profile.student_subjects if link.subject}
        resolved_subject_id = subject_id
        if resolved_subject_id is not None and resolved_subject_id not in selected_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected subject is not part of your enrolled academic subjects.",
            )

        if chapter_id is not None:
            chapter = self.repo.get_chapter_with_book(chapter_id)
            if (
                not chapter
                or not chapter.is_active
                or chapter.book.status != ContentStatus.PUBLISHED
                or chapter.book.board_id != profile.board_id
                or chapter.book.class_id != profile.class_id
                or chapter.book.subject_id not in selected_ids
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected chapter is not part of your published class & board syllabus.",
                )
            if resolved_subject_id is not None and chapter.book.subject_id != resolved_subject_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected chapter does not belong to the chosen subject.",
                )
            resolved_subject_id = chapter.book.subject_id

        return resolved_subject_id, chapter_id

    # -------------------------------------------------------------------------
    # Serialization Helpers
    # -------------------------------------------------------------------------
    def _serialize_source(self, src: AiMessageSource) -> AiMessageSourceResponse:
        open_url: str | None = None
        if src.book_id:
            page_q = f"?page={src.page_start}" if src.page_start else ""
            open_url = f"/dashboard/library/books/{src.book_id}{page_q}"
        else:
            open_url = "/dashboard/library"
        return AiMessageSourceResponse(
            id=src.id,
            resource_type=src.resource_type,
            resource_id=src.resource_id,
            resource_title=src.resource_title,
            book_id=src.book_id,
            chapter_id=src.chapter_id,
            chapter_title=src.chapter_title,
            page_start=src.page_start,
            page_end=src.page_end,
            relevance_score=round(src.relevance_score, 4),
            snippet=src.snippet,
            open_url=open_url,
        )

    def _serialize_message(
        self, msg: AiMessage, *, student_id: uuid.UUID
    ) -> AiMessageResponse:
        suggestions: list[str] = []
        if msg.follow_up_suggestions_json:
            try:
                parsed = json.loads(msg.follow_up_suggestions_json)
                if isinstance(parsed, list):
                    suggestions = [str(x) for x in parsed]
            except Exception:
                suggestions = []

        own_fb = next(
            (fb for fb in msg.feedback_entries if fb.student_id == student_id),
            None,
        )
        fb_resp = (
            AiMessageFeedbackResponse(
                id=own_fb.id,
                message_id=own_fb.message_id,
                feedback_type=own_fb.feedback_type,
                optional_comment=own_fb.optional_comment,
                created_at=own_fb.created_at,
                updated_at=own_fb.updated_at,
            )
            if own_fb
            else None
        )

        return AiMessageResponse(
            id=msg.id,
            conversation_id=msg.conversation_id,
            role=msg.role,
            content=msg.content,
            tutor_mode=msg.tutor_mode,
            response_language=msg.response_language,
            grounding_status=msg.grounding_status,
            response_status=msg.response_status,
            follow_up_suggestions=suggestions,
            token_usage=msg.token_usage,
            model_name=msg.model_name,
            sources=[self._serialize_source(s) for s in msg.sources],
            student_feedback=fb_resp,
            created_at=msg.created_at,
        )

    def _serialize_conversation_summary(
        self, conv: AiConversation
    ) -> AiConversationSummaryResponse:
        visible_msgs = [m for m in conv.messages if m.role != AiMessageRole.SYSTEM]
        last_preview = visible_msgs[-1].content[:120] if visible_msgs else None
        return AiConversationSummaryResponse(
            id=conv.id,
            title=conv.title,
            subject_id=conv.subject_id,
            subject_name=conv.subject.name if conv.subject else None,
            chapter_id=conv.chapter_id,
            chapter_title=(
                f"Chapter {conv.chapter.chapter_number}: {conv.chapter.title}"
                if conv.chapter
                else None
            ),
            preferred_language=conv.preferred_language,
            message_count=len(visible_msgs),
            last_message_preview=last_preview,
            last_message_at=conv.last_message_at,
            created_at=conv.created_at,
        )

    def _serialize_conversation_detail(
        self, conv: AiConversation, *, student_id: uuid.UUID
    ) -> AiConversationDetailResponse:
        visible_msgs = [m for m in conv.messages if m.role != AiMessageRole.SYSTEM]
        return AiConversationDetailResponse(
            id=conv.id,
            title=conv.title,
            board_id=conv.board_id,
            class_id=conv.class_id,
            subject_id=conv.subject_id,
            subject_name=conv.subject.name if conv.subject else None,
            chapter_id=conv.chapter_id,
            chapter_title=(
                f"Chapter {conv.chapter.chapter_number}: {conv.chapter.title}"
                if conv.chapter
                else None
            ),
            preferred_language=conv.preferred_language,
            messages=[self._serialize_message(m, student_id=student_id) for m in visible_msgs],
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            last_message_at=conv.last_message_at,
        )

    # -------------------------------------------------------------------------
    # Tutor Landing Context
    # -------------------------------------------------------------------------
    def get_tutor_context(self, user: User) -> AiTutorContextResponse:
        profile = self._require_student_profile(user)
        subjects = [
            SubjectResponse.model_validate(link.subject)
            for link in profile.student_subjects
            if link.subject is not None
        ]
        subject_ids = [s.id for s in subjects]
        indexed_docs, indexed_chunks = self.repo.count_active_chunks_for_student(
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_ids=subject_ids,
            academic_session_id=profile.academic_session_id,
        )
        first_name = (profile.user.full_name.strip().split() or ["Student"])[0]

        if profile.preferred_language == PreferredLanguage.URDU:
            suggestions = [
                "نیوٹن کا دوسرا قانون آسان الفاظ میں سمجھائیں۔",
                "کمیت اور وزن میں کیا فرق ہے؟",
                "اس باب کا مختصر خلاصہ بیان کریں۔",
                "دو درجی مساوات کی تعریف اور مثال دیں۔",
            ]
        elif profile.preferred_language == PreferredLanguage.ROMAN_URDU:
            suggestions = [
                "Newton ka second law asaan alfaaz mein samjhao.",
                "Mass aur weight mein kya farq hai?",
                "Is chapter ka mukhtasar summary bana do.",
                "Ohm's Law ki ek aasaan example do.",
            ]
        else:
            suggestions = [
                "Explain Newton's Second Law in simple words.",
                "What is the difference between mass and weight?",
                "Summarize the key concepts of this chapter.",
                "Give me an easy example of Ohm's Law.",
            ]

        return AiTutorContextResponse(
            student_name=profile.user.full_name,
            first_name=first_name,
            board=EducationBoardResponse.model_validate(profile.board),
            academic_class=AcademicClassResponse.model_validate(profile.academic_class),
            preferred_language=profile.preferred_language,
            subjects=subjects,
            indexed_books_count=indexed_docs,
            indexed_chunks_count=indexed_chunks,
            suggested_questions=suggestions,
        )

    # -------------------------------------------------------------------------
    # Conversation CRUD
    # -------------------------------------------------------------------------
    def create_conversation(
        self, user: User, payload: AiConversationCreateRequest
    ) -> AiConversationDetailResponse:
        profile = self._require_student_profile(user)
        subj_id, chap_id = self._validate_subject_and_chapter(
            profile, payload.subject_id, payload.chapter_id
        )
        now = utc_now()
        conv = AiConversation(
            student_id=profile.id,
            title=(payload.title.strip() if payload.title else "New AI Tutor Chat"),
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_id=subj_id,
            chapter_id=chap_id,
            preferred_language=payload.preferred_language or profile.preferred_language,
            last_message_at=now,
        )
        self.db.add(conv)
        self.db.commit()
        saved = self.repo.get_conversation_by_id(profile.id, conv.id)
        assert saved is not None
        return self._serialize_conversation_detail(saved, student_id=profile.id)

    def list_conversations(self, user: User) -> list[AiConversationSummaryResponse]:
        profile = self._require_student_profile(user)
        convs = self.repo.list_conversations(profile.id)
        return [self._serialize_conversation_summary(c) for c in convs]

    def get_conversation(
        self, user: User, conversation_id: uuid.UUID
    ) -> AiConversationDetailResponse:
        profile = self._require_student_profile(user)
        conv = self.repo.get_conversation_by_id(profile.id, conversation_id)
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found."
            )
        return self._serialize_conversation_detail(conv, student_id=profile.id)

    def update_conversation(
        self,
        user: User,
        conversation_id: uuid.UUID,
        payload: AiConversationUpdateRequest,
    ) -> AiConversationDetailResponse:
        profile = self._require_student_profile(user)
        conv = self.repo.get_conversation_by_id(profile.id, conversation_id)
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found."
            )

        next_subject = payload.subject_id if payload.subject_id is not None else conv.subject_id
        next_chapter = (
            None
            if payload.clear_chapter
            else payload.chapter_id
            if payload.chapter_id is not None
            else conv.chapter_id
        )
        if payload.subject_id is not None and payload.subject_id != conv.subject_id and payload.chapter_id is None:
            next_chapter = None

        subj_id, chap_id = self._validate_subject_and_chapter(profile, next_subject, next_chapter)

        if payload.title is not None:
            conv.title = payload.title.strip()
        conv.subject_id = subj_id
        conv.chapter_id = chap_id
        if payload.preferred_language is not None:
            conv.preferred_language = payload.preferred_language

        self.db.commit()
        refreshed = self.repo.get_conversation_by_id(profile.id, conv.id)
        assert refreshed is not None
        return self._serialize_conversation_detail(refreshed, student_id=profile.id)

    def delete_conversation(self, user: User, conversation_id: uuid.UUID) -> None:
        profile = self._require_student_profile(user)
        conv = self.repo.get_conversation_by_id(profile.id, conversation_id)
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found."
            )
        self.db.delete(conv)
        self.db.commit()

    def list_messages(
        self, user: User, conversation_id: uuid.UUID
    ) -> list[AiMessageResponse]:
        detail = self.get_conversation(user, conversation_id)
        return detail.messages

    # -------------------------------------------------------------------------
    # Core RAG Send Message & Special Educational Modes
    # -------------------------------------------------------------------------
    def send_message(
        self,
        user: User,
        conversation_id: uuid.UUID,
        payload: AiSendMessageRequest,
    ) -> AiSendMessageResponse:
        profile = self._require_student_profile(user)
        settings = get_settings()
        if len(payload.content) > settings.RAG_MAX_QUERY_CHARS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Question is too long (maximum {settings.RAG_MAX_QUERY_CHARS} characters).",
            )

        conv = self.repo.get_conversation_by_id(profile.id, conversation_id)
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found."
            )

        # Allow per-message subject/chapter/language updates validated strictly against student profile
        target_subject = payload.subject_id if payload.subject_id is not None else conv.subject_id
        target_chapter = payload.chapter_id if payload.chapter_id is not None else conv.chapter_id
        if payload.subject_id is not None and payload.subject_id != conv.subject_id and payload.chapter_id is None:
            target_chapter = None
        subj_id, chap_id = self._validate_subject_and_chapter(profile, target_subject, target_chapter)

        conv.subject_id = subj_id
        conv.chapter_id = chap_id
        response_lang = payload.language or conv.preferred_language
        conv.preferred_language = response_lang

        # Extract bounded recent conversation history for follow-up context
        prior_visible = [m for m in conv.messages if m.role != AiMessageRole.SYSTEM]
        window = max(2, settings.RAG_HISTORY_WINDOW_MESSAGES)
        history_turns = [
            ChatTurn(role=m.role.value, content=m.content[:800])
            for m in prior_visible[-window:]
        ]
        # Topic hint from most recent prior user question (helps short follow-ups like "Give me an example")
        last_user_turn = next(
            (m.content for m in reversed(prior_visible) if m.role == AiMessageRole.USER),
            None,
        )

        # Resolve display names for prompt construction
        subject_name: str | None = None
        if subj_id:
            match_link = next(
                (lk for lk in profile.student_subjects if lk.subject_id == subj_id and lk.subject),
                None,
            )
            subject_name = match_link.subject.name if match_link and match_link.subject else None

        chapter_title: str | None = None
        if chap_id:
            ch_obj = self.repo.get_chapter_with_book(chap_id)
            if ch_obj:
                chapter_title = f"Chapter {ch_obj.chapter_number}: {ch_obj.title}"

        # Special rule: Do not summarize an entire chapter if it has not been properly indexed!
        force_chapter_only = payload.tutor_mode == AiTutorMode.CHAPTER_SUMMARY and chap_id is not None
        retrieval_res = self.retrieval.retrieve(
            profile=profile,
            query=payload.content,
            subject_id=subj_id,
            chapter_id=chap_id,
            conversation_topic_hint=last_user_turn,
            force_chapter_only=force_chapter_only,
        )

        if force_chapter_only and not retrieval_res.chapter_has_indexed_content:
            # Refusal without calling external LLM to fabricate a chapter summary
            hits = []
        else:
            hits = retrieval_res.hits

        context_blocks = [
            ContextSourceBlock(
                index=idx,
                resource_title=hit.resource_title,
                resource_type=hit.chunk.resource_type,
                chapter_title=hit.chapter_title,
                page_start=hit.chunk.page_start,
                page_end=hit.chunk.page_end,
                section_heading=hit.chunk.section_heading,
                chunk_text=hit.chunk.chunk_text,
                relevance_score=hit.combined_score,
            )
            for idx, hit in enumerate(hits, start=1)
        ]

        has_grounding = len(context_blocks) > 0
        system_prompt = build_system_prompt(
            class_name=profile.academic_class.name,
            board_name=profile.board.name,
            language=response_lang,
            mode=payload.tutor_mode,
        )
        user_prompt = build_user_rag_prompt(
            question=payload.content,
            subject_name=subject_name,
            chapter_title=chapter_title,
            sources=context_blocks,
            mode=payload.tutor_mode,
            language=response_lang,
        )

        # Call configured LLM provider — NEVER silently swallow external provider errors!
        provider = self.llm_provider or get_llm_provider()
        try:
            gen_result = provider.generate(
                LLMGenerationRequest(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    original_question=payload.content,
                    language=response_lang,
                    mode=payload.tutor_mode,
                    subject_name=subject_name,
                    chapter_title=chapter_title,
                    sources=context_blocks,
                    history=history_turns,
                    temperature=settings.LLM_TEMPERATURE,
                    max_tokens=settings.LLM_MAX_TOKENS,
                )
            )
        except LLMProviderError as exc:
            logger.error("AI Tutor LLM provider failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=(
                    "The AI Tutor language model is temporarily unavailable. "
                    "Your question has been preserved — please retry in a moment."
                ),
            ) from exc

        follow_ups = build_follow_up_suggestions(
            question=payload.content,
            subject_name=subject_name,
            chapter_title=chapter_title,
            language=response_lang,
            mode=payload.tutor_mode,
            has_grounding=has_grounding,
        )

        grounding_status = (
            AiGroundingStatus.TEXTBOOK_GROUNDED
            if has_grounding
            else AiGroundingStatus.INSUFFICIENT_EVIDENCE
        )
        response_status = (
            AiResponseStatus.COMPLETED if has_grounding else AiResponseStatus.INSUFFICIENT_EVIDENCE
        )

        now = utc_now()
        user_msg = AiMessage(
            conversation_id=conv.id,
            role=AiMessageRole.USER,
            content=payload.content,
            tutor_mode=payload.tutor_mode,
            response_language=response_lang,
            grounding_status=AiGroundingStatus.NOT_APPLICABLE,
            response_status=AiResponseStatus.COMPLETED,
            created_at=now,
        )
        self.db.add(user_msg)
        self.db.flush()

        safe_assistant_content = sanitize_log_text(gen_result.content)
        if settings.LLM_API_KEY and settings.LLM_API_KEY in safe_assistant_content:
            safe_assistant_content = safe_assistant_content.replace(
                settings.LLM_API_KEY, "[REDACTED]"
            )

        assistant_msg = AiMessage(
            conversation_id=conv.id,
            role=AiMessageRole.ASSISTANT,
            content=safe_assistant_content,
            tutor_mode=payload.tutor_mode,
            response_language=response_lang,
            grounding_status=grounding_status,
            response_status=response_status,
            follow_up_suggestions_json=json.dumps(follow_ups, ensure_ascii=False),
            token_usage=gen_result.token_usage,
            model_name=gen_result.model_name,
            created_at=utc_now(),
        )
        self.db.add(assistant_msg)
        self.db.flush()

        # Persist verifiable structured citations strictly from retrieved chunks
        for hit in hits:
            self.db.add(
                AiMessageSource(
                    message_id=assistant_msg.id,
                    document_chunk_id=hit.chunk.id,
                    resource_type=hit.chunk.resource_type,
                    resource_id=hit.chunk.document_id,
                    resource_title=hit.resource_title,
                    book_id=hit.chunk.book_id,
                    chapter_id=hit.chunk.chapter_id,
                    chapter_title=hit.chapter_title,
                    page_start=hit.chunk.page_start,
                    page_end=hit.chunk.page_end,
                    relevance_score=hit.combined_score,
                    snippet=hit.chunk.chunk_text[:280],
                )
            )

        # Auto-title new conversations from the student's first question
        if len(prior_visible) == 0 and conv.title in ("New AI Tutor Chat", ""):
            conv.title = payload.content[:72] + ("..." if len(payload.content) > 72 else "")
        conv.last_message_at = assistant_msg.created_at
        self.db.commit()

        refreshed = self.repo.get_conversation_by_id(profile.id, conv.id)
        assert refreshed is not None
        saved_user = next(m for m in refreshed.messages if m.id == user_msg.id)
        saved_asst = next(m for m in refreshed.messages if m.id == assistant_msg.id)
        return AiSendMessageResponse(
            conversation_id=conv.id,
            user_message=self._serialize_message(saved_user, student_id=profile.id),
            assistant_message=self._serialize_message(saved_asst, student_id=profile.id),
        )

    # -------------------------------------------------------------------------
    # Shortcut Action Endpoints (/explain, /summarize, /numerical-explanation, /follow-up)
    # -------------------------------------------------------------------------
    def _ensure_conversation_for_action(
        self,
        user: User,
        *,
        conversation_id: uuid.UUID | None,
        subject_id: uuid.UUID | None,
        chapter_id: uuid.UUID | None,
        language: PreferredLanguage | None,
        fallback_title: str,
    ) -> uuid.UUID:
        if conversation_id is not None:
            return conversation_id
        created = self.create_conversation(
            user,
            AiConversationCreateRequest(
                title=fallback_title[:180],
                subject_id=subject_id,
                chapter_id=chapter_id,
                preferred_language=language,
            ),
        )
        return created.id

    def run_explain_action(self, user: User, payload: AiActionRequest) -> AiSendMessageResponse:
        question = (payload.question or "").strip()
        if len(question) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please provide a topic or question to explain.",
            )
        conv_id = self._ensure_conversation_for_action(
            user,
            conversation_id=payload.conversation_id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            language=payload.language,
            fallback_title=question,
        )
        return self.send_message(
            user,
            conv_id,
            AiSendMessageRequest(
                content=question,
                tutor_mode=AiTutorMode.BEGINNER if payload.beginner else AiTutorMode.EXPLAIN,
                language=payload.language,
                subject_id=payload.subject_id,
                chapter_id=payload.chapter_id,
            ),
        )

    def run_summarize_action(self, user: User, payload: AiActionRequest) -> AiSendMessageResponse:
        if payload.chapter_id is None and not (payload.question and payload.question.strip()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Select a chapter or provide a topic to summarize.",
            )
        prompt_text = (
            payload.question.strip()
            if payload.question and payload.question.strip()
            else "Summarize the key concepts, definitions, and formulas of this chapter."
        )
        conv_id = self._ensure_conversation_for_action(
            user,
            conversation_id=payload.conversation_id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            language=payload.language,
            fallback_title="Chapter Summary",
        )
        return self.send_message(
            user,
            conv_id,
            AiSendMessageRequest(
                content=prompt_text,
                tutor_mode=AiTutorMode.CHAPTER_SUMMARY,
                language=payload.language,
                subject_id=payload.subject_id,
                chapter_id=payload.chapter_id,
            ),
        )

    def run_numerical_action(self, user: User, payload: AiActionRequest) -> AiSendMessageResponse:
        question = (payload.question or "").strip()
        if len(question) < 2:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please provide a numerical question to solve or explain.",
            )
        conv_id = self._ensure_conversation_for_action(
            user,
            conversation_id=payload.conversation_id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            language=payload.language,
            fallback_title=f"Numerical: {question[:60]}",
        )
        return self.send_message(
            user,
            conv_id,
            AiSendMessageRequest(
                content=question,
                tutor_mode=AiTutorMode.NUMERICAL,
                language=payload.language,
                subject_id=payload.subject_id,
                chapter_id=payload.chapter_id,
            ),
        )

    def run_follow_up_action(
        self, user: User, payload: AiFollowUpRequest
    ) -> AiSendMessageResponse:
        return self.send_message(
            user,
            payload.conversation_id,
            AiSendMessageRequest(
                content=payload.question,
                tutor_mode=payload.tutor_mode,
                language=payload.language,
            ),
        )

    # -------------------------------------------------------------------------
    # Student Feedback (Upsert — Prevents Duplicates)
    # -------------------------------------------------------------------------
    def submit_feedback(
        self,
        user: User,
        message_id: uuid.UUID,
        payload: AiMessageFeedbackRequest,
    ) -> AiMessageFeedbackResponse:
        profile = self._require_student_profile(user)
        msg = self.repo.get_message_for_student(profile.id, message_id)
        if not msg:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="AI message not found."
            )
        if msg.role != AiMessageRole.ASSISTANT:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Feedback can only be submitted on AI Tutor responses.",
            )

        existing = self.repo.get_feedback_for_message(profile.id, message_id)
        if existing is not None:
            existing.feedback_type = payload.feedback_type
            existing.optional_comment = payload.optional_comment
            existing.updated_at = utc_now()
            fb = existing
        else:
            fb = AiMessageFeedback(
                student_id=profile.id,
                message_id=message_id,
                feedback_type=payload.feedback_type,
                optional_comment=payload.optional_comment,
            )
            self.db.add(fb)
        self.db.commit()
        self.db.refresh(fb)
        return AiMessageFeedbackResponse(
            id=fb.id,
            message_id=fb.message_id,
            feedback_type=fb.feedback_type,
            optional_comment=fb.optional_comment,
            created_at=fb.created_at,
            updated_at=fb.updated_at,
        )
