from __future__ import annotations

from dataclasses import dataclass
import logging
import re
import uuid

from sqlalchemy.orm import Session

from app.ai.embeddings import (
    EmbeddingProvider,
    cosine_similarity,
    get_cached_query_embedding,
    get_embedding_provider,
)
from app.ai.query_processor import ProcessedQuery, process_student_query
from app.core.config import get_settings
from app.models.ai_tutor import DocumentChunk
from app.models.student import StudentProfile
from app.repositories.ai_repository import AiRepository

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RetrievedChunkHit:
    chunk: DocumentChunk
    resource_title: str
    chapter_title: str | None
    semantic_score: float
    lexical_score: float
    combined_score: float
    open_url: str | None


@dataclass(frozen=True)
class RetrievalResult:
    processed_query: ProcessedQuery
    hits: list[RetrievedChunkHit]
    used_subject_fallback: bool
    chapter_has_indexed_content: bool


def _lexical_overlap_score(chunk_text: str, keywords: list[str]) -> float:
    if not keywords or not chunk_text:
        return 0.0
    lowered = chunk_text.lower()
    # Focus denominator on tokens matching the passage's script so Urdu+English cross-lingual queries aren't penalized
    chunk_is_mostly_ascii = sum(1 for c in lowered[:300] if ord(c) < 128) >= len(lowered[:300]) * 0.7
    eval_kws = (
        [kw for kw in keywords if kw.isascii()]
        if chunk_is_mostly_ascii and any(kw.isascii() for kw in keywords)
        else keywords
    )
    hits = 0.0
    for kw in eval_kws:
        if kw in lowered:
            if re.search(rf"\b{re.escape(kw)}\b", lowered):
                hits += 1.0
            else:
                hits += 0.7
    return min(1.0, hits / max(1.0, min(len(eval_kws), 4.0)))


class RetrievalService:
    """Metadata-enforced hybrid semantic + lexical retrieval with Reciprocal Rank Fusion (RRF)."""

    def __init__(
        self,
        db: Session,
        *,
        embedding_provider: EmbeddingProvider | None = None,
    ) -> None:
        self.db = db
        self.repo = AiRepository(db)
        self.embedding_provider = embedding_provider

    def retrieve(
        self,
        *,
        profile: StudentProfile,
        query: str,
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        conversation_topic_hint: str | None = None,
        top_k: int | None = None,
        similarity_threshold: float | None = None,
        force_chapter_only: bool = False,
    ) -> RetrievalResult:
        settings = get_settings()
        k = top_k or settings.RAG_TOP_K
        threshold = (
            similarity_threshold
            if similarity_threshold is not None
            else settings.RAG_SIMILARITY_THRESHOLD
        )
        selected_subject_ids = [
            link.subject_id for link in profile.student_subjects if link.subject is not None
        ]

        processed = process_student_query(
            query, conversation_topic_hint=conversation_topic_hint
        )

        # 1. Fetch live-published, AI-enabled chunks strictly scoped to student's board/class/subjects
        chapter_candidates: list[DocumentChunk] = []
        if chapter_id is not None:
            chapter_candidates = self.repo.query_candidate_chunks(
                board_id=profile.board_id,
                class_id=profile.class_id,
                subject_ids=selected_subject_ids,
                academic_session_id=profile.academic_session_id,
                subject_id=subject_id,
                chapter_id=chapter_id,
            )

        chapter_has_indexed_content = len(chapter_candidates) > 0
        used_subject_fallback = False

        if force_chapter_only and chapter_id is not None:
            candidates = chapter_candidates
        elif chapter_id is not None:
            # Include broader subject-level chunks as secondary pool so related concepts aren't dropped
            subject_candidates = self.repo.query_candidate_chunks(
                board_id=profile.board_id,
                class_id=profile.class_id,
                subject_ids=selected_subject_ids,
                academic_session_id=profile.academic_session_id,
                subject_id=subject_id,
                chapter_id=None,
            )
            seen_ids = {c.id for c in chapter_candidates}
            extra = [c for c in subject_candidates if c.id not in seen_ids]
            candidates = chapter_candidates + extra
            if not chapter_candidates and extra:
                used_subject_fallback = True
        else:
            candidates = self.repo.query_candidate_chunks(
                board_id=profile.board_id,
                class_id=profile.class_id,
                subject_ids=selected_subject_ids,
                academic_session_id=profile.academic_session_id,
                subject_id=subject_id,
                chapter_id=None,
            )

        if not candidates:
            return RetrievalResult(
                processed_query=processed,
                hits=[],
                used_subject_fallback=used_subject_fallback,
                chapter_has_indexed_content=chapter_has_indexed_content,
            )

        # 2. Compute query embedding (cached LRU)
        embedder = self.embedding_provider or get_embedding_provider()
        query_vec = get_cached_query_embedding(embedder, processed.retrieval_query)

        # 3. Score every verified candidate chunk (semantic + domain-concept lexical + chapter boost)
        scored_rows: list[tuple[DocumentChunk, float, float]] = []
        lexical_terms = processed.concept_keywords or processed.keywords
        for chunk in candidates:
            sem = max(0.0, cosine_similarity(query_vec, chunk.embedding))
            lex = (
                _lexical_overlap_score(chunk.chunk_text, lexical_terms)
                if settings.RAG_HYBRID_SEARCH_ENABLED
                else 0.0
            )
            scored_rows.append((chunk, sem, lex))

        # Reciprocal Rank Fusion (RRF) combining semantic rank + lexical rank
        sem_ranked = sorted(scored_rows, key=lambda x: -x[1])
        lex_ranked = sorted(scored_rows, key=lambda x: -x[2])

        sem_rank_pos = {row[0].id: idx + 1 for idx, row in enumerate(sem_ranked)}
        lex_rank_pos = {row[0].id: idx + 1 for idx, row in enumerate(lex_ranked)}

        rrf_k = 40.0
        fused: list[tuple[DocumentChunk, float, float, float]] = []
        for chunk, sem, lex in scored_rows:
            if settings.RAG_HYBRID_SEARCH_ENABLED:
                rrf_score = (1.0 / (rrf_k + sem_rank_pos[chunk.id])) + (
                    0.85 / (rrf_k + lex_rank_pos[chunk.id])
                )
                # Blend normalized cosine/lexical strength with RRF rank stability
                raw_signal = 0.62 * sem + 0.38 * lex
                combined = 0.72 * raw_signal + 0.28 * min(1.0, rrf_score * 25.0)
            else:
                raw_signal = sem
                combined = sem

            # Prioritize student's selected chapter when scores are competitive
            if chapter_id is not None and chunk.chapter_id == chapter_id:
                combined = min(1.0, combined + 0.10)

            # High-precision relevance gate: never return unrelated chunks just to fill top-k!
            # When using lexical/hash embeddings with explicit domain concepts, require genuine lexical
            # evidence or strong semantic alignment so out-of-syllabus questions honestly trigger refusal.
            if force_chapter_only and chapter_id is not None:
                fused.append((chunk, sem, lex, combined))
            else:
                has_strong_semantic = sem >= max(threshold, 0.36)
                has_hybrid_match = (raw_signal >= threshold and lex > 0.0) or (
                    lex >= 0.32 and sem >= 0.10
                )
                if has_strong_semantic or has_hybrid_match:
                    fused.append((chunk, sem, lex, combined))

        if force_chapter_only and chapter_id is not None:
            fused.sort(key=lambda x: (x[0].page_start or 0, x[0].chunk_index))
        else:
            fused.sort(key=lambda x: -x[3])

        # Resolve human-readable resource titles for citations
        mat_ids = [
            c.document_id for c, _, _, _ in fused[: k * 2] if c.resource_type == "learning_material"
        ]
        mat_titles = self.repo.get_material_titles_map(mat_ids)

        # Deduplicate near-identical chunk hashes while taking top-k
        hits: list[RetrievedChunkHit] = []
        seen_hashes: set[str] = set()
        for chunk, sem, lex, combined in fused:
            if chunk.content_hash in seen_hashes:
                continue
            seen_hashes.add(chunk.content_hash)

            if chunk.resource_type == "book" and chunk.book:
                res_title = chunk.book.title
                page_q = f"?page={chunk.page_start}" if chunk.page_start else ""
                open_url = f"/dashboard/library/books/{chunk.book.id}{page_q}"
            else:
                res_title = mat_titles.get(chunk.document_id, "Published Learning Material")
                open_url = (
                    f"/dashboard/library/books/{chunk.book_id}"
                    if chunk.book_id
                    else f"/dashboard/library?subject_id={chunk.subject_id}"
                )

            ch_title = (
                f"Chapter {chunk.chapter.chapter_number}: {chunk.chapter.title}"
                if chunk.chapter
                else None
            )
            hits.append(
                RetrievedChunkHit(
                    chunk=chunk,
                    resource_title=res_title,
                    chapter_title=ch_title,
                    semantic_score=round(sem, 4),
                    lexical_score=round(lex, 4),
                    combined_score=round(combined, 4),
                    open_url=open_url,
                )
            )
            if len(hits) >= k:
                break

        logger.info(
            "Retrieval [%s] hits=%s top_score=%s fallback=%s",
            processed.detected_language,
            len(hits),
            hits[0].combined_score if hits else 0.0,
            used_subject_fallback,
        )
        return RetrievalResult(
            processed_query=processed,
            hits=hits,
            used_subject_fallback=used_subject_fallback,
            chapter_has_indexed_content=chapter_has_indexed_content,
        )
