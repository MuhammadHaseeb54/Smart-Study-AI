from __future__ import annotations

from dataclasses import dataclass
import re
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai.embeddings import EmbeddingProvider, cosine_similarity, get_embedding_provider
from app.models.ai_tutor import DocumentChunk
from app.models.assessment import Topic
from app.models.content import Book, Chapter, ContentStatus

STOPWORDS = {
    "the",
    "and",
    "for",
    "that",
    "with",
    "from",
    "this",
    "what",
    "which",
    "when",
    "where",
    "define",
    "write",
    "state",
    "explain",
    "describe",
    "find",
    "calculate",
    "solve",
    "following",
    "between",
    "called",
    "known",
    "into",
    "have",
    "been",
    "short",
    "note",
    "value",
    "question",
    "answer",
    "given",
}

MIN_MAPPING_CONFIDENCE = 0.16


@dataclass(frozen=True)
class TopicMappingSuggestion:
    suggested_chapter_id: uuid.UUID | None
    suggested_topic_id: uuid.UUID | None
    confidence: float | None
    method: str


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[A-Za-z\u0600-\u06FF]{3,}", text.lower())
    return {t for t in tokens if t not in STOPWORDS}


def _keyword_score(q_tokens: set[str], target_text: str) -> float:
    if not q_tokens or not target_text:
        return 0.0
    t_tokens = _tokenize(target_text)
    if not t_tokens:
        return 0.0
    overlap = q_tokens & t_tokens
    if not overlap:
        # Check prefix stem overlap (e.g. quadratic/quadratics, factorize/factorization)
        stem_hits = sum(
            1
            for qt in q_tokens
            if len(qt) >= 5 and any(tt.startswith(qt[:5]) or qt.startswith(tt[:5]) for tt in t_tokens if len(tt) >= 5)
        )
        if stem_hits == 0:
            return 0.0
        return min(0.75, stem_hits / max(1.0, min(len(t_tokens), 4.0)))
    return min(1.0, len(overlap) / max(1.0, min(len(t_tokens), 4.0)))


class QuestionTopicMapper:
    """Suggests syllabus Chapter and Topic mappings using textbook chapters, topics, and RAG chunks.

    Suggestions are advisory only — Admin verification is always required to confirm final mapping.
    """

    def __init__(
        self,
        db: Session,
        *,
        embedding_provider: EmbeddingProvider | None = None,
    ) -> None:
        self.db = db
        self.embedding_provider = embedding_provider

    def load_syllabus_context(
        self,
        *,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
    ) -> tuple[list[Chapter], list[Topic], list[DocumentChunk]]:
        chapters = list(
            self.db.scalars(
                select(Chapter)
                .join(Book, Chapter.book_id == Book.id)
                .where(
                    Book.board_id == board_id,
                    Book.class_id == class_id,
                    Book.subject_id == subject_id,
                    Book.status == ContentStatus.PUBLISHED,
                    Chapter.is_active.is_(True),
                )
                .order_by(Chapter.display_order.asc())
            ).all()
        )
        chapter_ids = [ch.id for ch in chapters]

        topics: list[Topic] = []
        if chapter_ids:
            topics = list(
                self.db.scalars(
                    select(Topic)
                    .options(selectinload(Topic.chapter))
                    .where(
                        Topic.subject_id == subject_id,
                        Topic.chapter_id.in_(chapter_ids),
                        Topic.is_active.is_(True),
                    )
                    .order_by(Topic.display_order.asc())
                ).all()
            )
        else:
            topics = list(
                self.db.scalars(
                    select(Topic)
                    .options(selectinload(Topic.chapter))
                    .where(Topic.subject_id == subject_id, Topic.is_active.is_(True))
                    .order_by(Topic.display_order.asc())
                ).all()
            )

        chunks = list(
            self.db.scalars(
                select(DocumentChunk)
                .where(
                    DocumentChunk.board_id == board_id,
                    DocumentChunk.class_id == class_id,
                    DocumentChunk.subject_id == subject_id,
                    DocumentChunk.is_active.is_(True),
                    DocumentChunk.chapter_id.is_not(None),
                )
                .limit(250)
            ).all()
        )
        return chapters, topics, chunks

    def suggest_for_batch(
        self,
        *,
        question_texts: list[str],
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID,
    ) -> list[TopicMappingSuggestion]:
        if not question_texts:
            return []

        chapters, topics, chunks = self.load_syllabus_context(
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
        )
        if not chapters and not topics and not chunks:
            return [
                TopicMappingSuggestion(
                    suggested_chapter_id=None,
                    suggested_topic_id=None,
                    confidence=None,
                    method="no_syllabus_metadata",
                )
                for _ in question_texts
            ]

        embedder = self.embedding_provider or get_embedding_provider()

        # Precompute target embeddings once per batch
        topic_texts = [f"{t.topic_name}. {t.description or ''}".strip() for t in topics]
        chapter_texts = [f"Chapter {ch.chapter_number}: {ch.title}. {ch.description or ''}".strip() for ch in chapters]

        try:
            topic_vecs = embedder.embed_passages(topic_texts) if topic_texts else []
            chapter_vecs = embedder.embed_passages(chapter_texts) if chapter_texts else []
            question_vecs = [embedder.embed_query(qt) for qt in question_texts]
        except Exception:
            topic_vecs = []
            chapter_vecs = []
            question_vecs = []

        suggestions: list[TopicMappingSuggestion] = []
        for idx, q_text in enumerate(question_texts):
            q_tokens = _tokenize(q_text)
            q_vec = question_vecs[idx] if idx < len(question_vecs) else None

            best_topic: Topic | None = None
            best_topic_score = 0.0
            for t_idx, topic in enumerate(topics):
                kw = _keyword_score(q_tokens, f"{topic.topic_name} {topic.description or ''}")
                sem = (
                    max(0.0, cosine_similarity(q_vec, topic_vecs[t_idx]))
                    if q_vec is not None and t_idx < len(topic_vecs)
                    else 0.0
                )
                score = 0.55 * sem + 0.45 * kw
                if score > best_topic_score:
                    best_topic_score = score
                    best_topic = topic

            best_chapter: Chapter | None = None
            best_chapter_score = 0.0
            for c_idx, ch in enumerate(chapters):
                kw = _keyword_score(q_tokens, f"{ch.title} {ch.description or ''}")
                sem = (
                    max(0.0, cosine_similarity(q_vec, chapter_vecs[c_idx]))
                    if q_vec is not None and c_idx < len(chapter_vecs)
                    else 0.0
                )
                score = 0.55 * sem + 0.45 * kw
                if score > best_chapter_score:
                    best_chapter_score = score
                    best_chapter = ch

            # Also check indexed Phase 4 textbook chunks for deeper chapter grounding
            best_chunk_chapter_id: uuid.UUID | None = None
            best_chunk_score = 0.0
            if chunks:
                for chunk in chunks:
                    if chunk.chapter_id is None:
                        continue
                    kw = _keyword_score(q_tokens, chunk.chunk_text[:600])
                    sem = (
                        max(0.0, cosine_similarity(q_vec, chunk.embedding))
                        if q_vec is not None and chunk.embedding
                        else 0.0
                    )
                    score = 0.60 * sem + 0.40 * kw
                    if score > best_chunk_score:
                        best_chunk_score = score
                        best_chunk_chapter_id = chunk.chapter_id

            # Combine evidence cleanly
            if best_topic is not None and best_topic_score >= MIN_MAPPING_CONFIDENCE and best_topic_score >= max(best_chapter_score, best_chunk_score) * 0.82:
                suggestions.append(
                    TopicMappingSuggestion(
                        suggested_chapter_id=best_topic.chapter_id,
                        suggested_topic_id=best_topic.id,
                        confidence=round(min(0.99, best_topic_score), 3),
                        method="topic_hybrid_similarity",
                    )
                )
            elif best_chunk_chapter_id is not None and best_chunk_score >= MIN_MAPPING_CONFIDENCE and best_chunk_score >= best_chapter_score:
                # Try picking best topic inside that matched chapter
                chapter_topics = [t for t in topics if t.chapter_id == best_chunk_chapter_id]
                matched_topic_id: uuid.UUID | None = None
                if chapter_topics:
                    t_scores = [
                        (
                            t.id,
                            _keyword_score(q_tokens, f"{t.topic_name} {t.description or ''}"),
                        )
                        for t in chapter_topics
                    ]
                    t_scores.sort(key=lambda pair: -pair[1])
                    if t_scores[0][1] >= 0.25:
                        matched_topic_id = t_scores[0][0]
                suggestions.append(
                    TopicMappingSuggestion(
                        suggested_chapter_id=best_chunk_chapter_id,
                        suggested_topic_id=matched_topic_id,
                        confidence=round(min(0.99, best_chunk_score), 3),
                        method="textbook_rag_chunk_similarity",
                    )
                )
            elif best_chapter is not None and best_chapter_score >= MIN_MAPPING_CONFIDENCE:
                suggestions.append(
                    TopicMappingSuggestion(
                        suggested_chapter_id=best_chapter.id,
                        suggested_topic_id=None,
                        confidence=round(min(0.99, best_chapter_score), 3),
                        method="chapter_hybrid_similarity",
                    )
                )
            else:
                suggestions.append(
                    TopicMappingSuggestion(
                        suggested_chapter_id=None,
                        suggested_topic_id=None,
                        confidence=round(max(best_topic_score, best_chapter_score, best_chunk_score), 3)
                        if max(best_topic_score, best_chapter_score, best_chunk_score) > 0
                        else None,
                        method="unmapped_low_confidence",
                    )
                )

        return suggestions
