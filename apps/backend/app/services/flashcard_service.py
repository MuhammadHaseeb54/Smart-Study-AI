from __future__ import annotations

from datetime import datetime, timedelta
import re
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import utc_now
from app.models.academic import Subject
from app.models.content import Chapter, ContentAuditLog
from app.models.gamification import (
    Flashcard,
    FlashcardDeck,
    FlashcardMasteryStatus,
    FlashcardRating,
    FlashcardSourceType,
    FlashcardStatus,
    FlashcardVisibility,
    StudentFlashcardProgress,
)
from app.models.student import StudentProfile
from app.models.user import User
from app.repositories.assessment_repository import ensure_utc
from app.repositories.gamification_repository import GamificationRepository
from app.schemas.gamification import (
    FlashcardCreateInput,
    FlashcardDeckCreateRequest,
    FlashcardDeckDetailResponse,
    FlashcardDeckGenerateAiRequest,
    FlashcardDeckSummaryResponse,
    FlashcardDeckUpdateRequest,
    FlashcardItemResponse,
    FlashcardProgressSummaryResponse,
    FlashcardReviewRequest,
    FlashcardReviewResponse,
)
from app.services.gamification_service import GamificationService
from app.services.retrieval_service import RetrievalService


def compute_next_spaced_repetition(
    *,
    rating: FlashcardRating,
    prev_interval_days: float,
    prev_consecutive_good: int,
    now: datetime,
) -> tuple[float, int, datetime, FlashcardMasteryStatus]:
    """Configurable adaptive spaced repetition scheduler (transparent intervals, non-scientific claim)."""
    settings = get_settings()
    again_min = max(1, settings.FLASHCARD_INTERVAL_AGAIN_MINUTES)
    diff_days = float(max(1, settings.FLASHCARD_INTERVAL_DIFFICULT_DAYS))
    good_days = float(max(1, settings.FLASHCARD_INTERVAL_GOOD_DAYS))
    easy_days = float(max(1, settings.FLASHCARD_INTERVAL_EASY_DAYS))

    if rating == FlashcardRating.AGAIN:
        interval_days = round(again_min / (60.0 * 24.0), 4)
        next_at = now + timedelta(minutes=again_min)
        return interval_days, 0, next_at, FlashcardMasteryStatus.LEARNING

    if rating == FlashcardRating.DIFFICULT:
        interval_days = round(max(diff_days, prev_interval_days * 1.0), 2)
        next_at = now + timedelta(days=interval_days)
        return interval_days, 0, next_at, FlashcardMasteryStatus.LEARNING

    if rating == FlashcardRating.GOOD:
        consec = prev_consecutive_good + 1
        if prev_interval_days < good_days:
            interval_days = good_days
        else:
            interval_days = round(min(30.0, prev_interval_days * 1.6), 2)
        next_at = now + timedelta(days=interval_days)
        mastery = (
            FlashcardMasteryStatus.MASTERED
            if consec >= 3
            else FlashcardMasteryStatus.REVIEWING
        )
        return interval_days, consec, next_at, mastery

    # EASY
    consec = prev_consecutive_good + 1
    if prev_interval_days < easy_days:
        interval_days = easy_days
    else:
        interval_days = round(min(60.0, prev_interval_days * 2.0), 2)
    next_at = now + timedelta(days=interval_days)
    mastery = (
        FlashcardMasteryStatus.MASTERED
        if consec >= 2
        else FlashcardMasteryStatus.REVIEWING
    )
    return interval_days, consec, next_at, mastery


class FlashcardService:
    """Manages shared, AI-generated textbook, and personal flashcard decks + spaced repetition."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = GamificationRepository(db)
        self.gamification = GamificationService(db)

    # ------------------------------------------------------------------
    # Admin Flashcard Deck Management & AI Review Workflow
    # ------------------------------------------------------------------

    def list_decks_admin(
        self,
        *,
        status_filter: FlashcardStatus | None = None,
        subject_id: uuid.UUID | None = None,
    ) -> list[FlashcardDeckSummaryResponse]:
        decks = self.repo.list_admin_decks(status=status_filter, subject_id=subject_id)
        return [self._serialize_deck_summary(d, {}) for d in decks]

    def create_deck_admin(
        self, payload: FlashcardDeckCreateRequest, actor: User
    ) -> FlashcardDeckDetailResponse:
        if payload.class_id is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="class_id is required when creating an admin flashcard deck.",
            )
        deck = FlashcardDeck(
            title=payload.title.strip(),
            description=payload.description.strip() if payload.description else None,
            class_id=payload.class_id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            topic_id=payload.topic_id,
            created_by=actor.id,
            owner_student_id=None,
            visibility=FlashcardVisibility.SHARED,
            source_type=FlashcardSourceType.ADMIN_CREATED,
            status=payload.status,
        )
        self.db.add(deck)
        self.db.flush()
        for idx, card in enumerate(payload.cards):
            self.db.add(
                Flashcard(
                    deck_id=deck.id,
                    question=card.question.strip(),
                    answer=card.answer.strip(),
                    explanation=card.explanation.strip() if card.explanation else None,
                    difficulty=card.difficulty,
                    source_reference=card.source_reference,
                    source_book_id=card.source_book_id,
                    source_page=card.source_page,
                    source_type=FlashcardSourceType.ADMIN_CREATED,
                    status=payload.status,
                    display_order=idx,
                )
            )
        self.db.add(
            ContentAuditLog(
                resource_type="flashcard_deck",
                resource_id=deck.id,
                action="flashcard_deck_created",
                actor_id=actor.id,
                details=f"Created shared flashcard deck '{deck.title}' ({len(payload.cards)} cards)",
            )
        )
        self.db.commit()
        loaded = self.repo.get_deck(deck.id)
        assert loaded is not None
        return self._serialize_deck_detail(loaded, {})

    def update_deck_admin(
        self, deck_id: uuid.UUID, payload: FlashcardDeckUpdateRequest, actor: User
    ) -> FlashcardDeckSummaryResponse:
        deck = self.repo.get_deck(deck_id)
        if deck is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deck not found.")
        if payload.title is not None:
            deck.title = payload.title.strip()
        if payload.description is not None:
            deck.description = payload.description.strip() or None
        if payload.status is not None:
            deck.status = payload.status
            for card in deck.cards:
                card.status = payload.status
        self.db.add(
            ContentAuditLog(
                resource_type="flashcard_deck",
                resource_id=deck.id,
                action="flashcard_deck_updated",
                actor_id=actor.id,
                details=f"Updated deck '{deck.title}' (status={deck.status.value})",
            )
        )
        self.db.commit()
        loaded = self.repo.get_deck(deck.id)
        assert loaded is not None
        return self._serialize_deck_summary(loaded, {})

    def add_card_to_deck_admin(
        self, deck_id: uuid.UUID, payload: FlashcardCreateInput, actor: User
    ) -> FlashcardItemResponse:
        deck = self.repo.get_deck(deck_id)
        if deck is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deck not found.")
        card = Flashcard(
            deck_id=deck.id,
            question=payload.question.strip(),
            answer=payload.answer.strip(),
            explanation=payload.explanation.strip() if payload.explanation else None,
            difficulty=payload.difficulty,
            source_reference=payload.source_reference,
            source_book_id=payload.source_book_id,
            source_page=payload.source_page,
            source_type=FlashcardSourceType.ADMIN_CREATED,
            status=deck.status,
            display_order=len(deck.cards),
        )
        self.db.add(card)
        self.db.commit()
        self.db.refresh(card)
        return self._serialize_card(card, None)

    # ------------------------------------------------------------------
    # Student Flashcards: Browse, Personal Create, AI Generate, Review
    # ------------------------------------------------------------------

    def list_decks_student(
        self,
        *,
        profile: StudentProfile,
        subject_id: uuid.UUID | None = None,
        chapter_id: uuid.UUID | None = None,
        topic_id: uuid.UUID | None = None,
    ) -> list[FlashcardDeckSummaryResponse]:
        enrolled = [
            link.subject_id for link in profile.student_subjects if link.subject is not None
        ]
        if subject_id is not None and enrolled and subject_id not in enrolled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Subject is not in your enrolled academic profile.",
            )
        decks = self.repo.list_student_accessible_decks(
            student_id=profile.id,
            class_id=profile.class_id,
            subject_ids=enrolled,
            subject_id=subject_id,
            chapter_id=chapter_id,
            topic_id=topic_id,
        )
        progress_map = {
            p.flashcard_id: p for p in self.repo.list_student_flashcard_progress(profile.id)
        }
        return [self._serialize_deck_summary(d, progress_map) for d in decks]

    def get_deck_student(
        self, *, profile: StudentProfile, deck_id: uuid.UUID
    ) -> FlashcardDeckDetailResponse:
        deck = self.repo.get_deck(deck_id)
        if deck is None or not self._can_student_access_deck(profile, deck):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Flashcard deck not found."
            )
        progress_map = {
            p.flashcard_id: p for p in self.repo.list_student_flashcard_progress(profile.id)
        }
        return self._serialize_deck_detail(deck, progress_map)

    def create_personal_deck(
        self,
        *,
        profile: StudentProfile,
        actor: User,
        payload: FlashcardDeckCreateRequest,
    ) -> FlashcardDeckDetailResponse:
        enrolled = {
            link.subject_id for link in profile.student_subjects if link.subject is not None
        }
        if enrolled and payload.subject_id not in enrolled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only create personal decks for your enrolled subjects.",
            )
        deck = FlashcardDeck(
            title=payload.title.strip(),
            description=payload.description.strip() if payload.description else None,
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            topic_id=payload.topic_id,
            created_by=actor.id,
            owner_student_id=profile.id,
            visibility=FlashcardVisibility.PERSONAL,
            source_type=FlashcardSourceType.STUDENT_CREATED,
            status=FlashcardStatus.PUBLISHED,
        )
        self.db.add(deck)
        self.db.flush()
        for idx, card in enumerate(payload.cards):
            self.db.add(
                Flashcard(
                    deck_id=deck.id,
                    question=card.question.strip(),
                    answer=card.answer.strip(),
                    explanation=card.explanation.strip() if card.explanation else None,
                    difficulty=card.difficulty,
                    source_reference=card.source_reference or "Personal study note",
                    source_type=FlashcardSourceType.STUDENT_CREATED,
                    status=FlashcardStatus.PUBLISHED,
                    display_order=idx,
                )
            )
        self.db.commit()
        loaded = self.repo.get_deck(deck.id)
        assert loaded is not None
        return self._serialize_deck_detail(loaded, {})

    def generate_ai_deck(
        self,
        *,
        profile: StudentProfile,
        actor: User,
        payload: FlashcardDeckGenerateAiRequest,
    ) -> FlashcardDeckDetailResponse:
        """Generates textbook-grounded flashcards using Phase 4 RetrievalService.

        Personal AI decks are immediately available to the requesting student;
        Shared AI decks are strictly saved as `pending_review` until Admin approves!
        """
        enrolled = {
            link.subject_id for link in profile.student_subjects if link.subject is not None
        }
        if enrolled and payload.subject_id not in enrolled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Subject is not in your enrolled academic profile.",
            )
        subj = self.db.get(Subject, payload.subject_id)
        if subj is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")
        chapter = self.db.get(Chapter, payload.chapter_id) if payload.chapter_id else None
        ch_title = f"Chapter {chapter.chapter_number}: {chapter.title}" if chapter else None

        retrieval = RetrievalService(self.db).retrieve(
            profile=profile,
            query=f"{subj.name} {ch_title or ''} definitions formulas key concepts",
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            top_k=6,
            force_chapter_only=payload.chapter_id is not None,
        )
        if not retrieval.hits:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "No indexed published textbook passages are available for this selection. "
                    "AI flashcards are strictly grounded in approved textbooks."
                ),
            )

        cards_draft = self._extract_grounded_flashcards(retrieval.hits, payload.card_count)
        if not cards_draft:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract structured study flashcards from indexed textbook passages.",
            )

        is_shared = payload.visibility == FlashcardVisibility.SHARED
        deck_status = (
            FlashcardStatus.PENDING_REVIEW if is_shared else FlashcardStatus.PUBLISHED
        )
        deck = FlashcardDeck(
            title=(
                payload.title.strip()
                if payload.title
                else f"AI Study Cards: {ch_title or subj.name}"
            )[:220],
            description="Generated from indexed Punjab Board textbook content (AI-assisted).",
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            topic_id=payload.topic_id,
            created_by=actor.id,
            owner_student_id=None if is_shared else profile.id,
            visibility=payload.visibility,
            source_type=FlashcardSourceType.AI_GENERATED,
            status=deck_status,
        )
        self.db.add(deck)
        self.db.flush()

        for idx, (front, back, expl, ref, book_id, page_no) in enumerate(cards_draft):
            self.db.add(
                Flashcard(
                    deck_id=deck.id,
                    question=front,
                    answer=back,
                    explanation=expl,
                    difficulty="medium",
                    source_reference=ref,
                    source_book_id=book_id,
                    source_page=page_no,
                    source_type=FlashcardSourceType.AI_GENERATED,
                    status=deck_status,
                    display_order=idx,
                )
            )
        self.db.commit()
        loaded = self.repo.get_deck(deck.id)
        assert loaded is not None
        return self._serialize_deck_detail(loaded, {})

    def review_flashcard(
        self,
        *,
        profile: StudentProfile,
        flashcard_id: uuid.UUID,
        payload: FlashcardReviewRequest,
    ) -> FlashcardReviewResponse:
        card = self.repo.get_flashcard(flashcard_id)
        if card is None or card.deck is None or not self._can_student_access_deck(profile, card.deck):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Flashcard not found."
            )

        now = utc_now()
        prog = self.repo.get_flashcard_progress(profile.id, card.id)
        prev_interval = prog.interval_days if prog else 0.0
        prev_consec = prog.consecutive_good if prog else 0

        interval_days, next_consec, next_review_at, mastery = compute_next_spaced_repetition(
            rating=payload.rating,
            prev_interval_days=prev_interval,
            prev_consecutive_good=prev_consec,
            now=now,
        )

        if prog is None:
            prog = StudentFlashcardProgress(
                student_id=profile.id,
                flashcard_id=card.id,
                review_count=1,
                consecutive_good=next_consec,
                difficulty_rating=payload.rating,
                interval_days=interval_days,
                last_reviewed_at=now,
                next_review_at=next_review_at,
                mastery_status=mastery,
            )
            self.db.add(prog)
        else:
            prog.review_count += 1
            prog.consecutive_good = next_consec
            prog.difficulty_rating = payload.rating
            prog.interval_days = interval_days
            prog.last_reviewed_at = now
            prog.next_review_at = next_review_at
            prog.mastery_status = mastery
        self.db.flush()

        # Award backend points idempotently (daily_limit prevents spam exploitation!)
        points_awarded = self.gamification.award_points(
            student_id=profile.id,
            rule_activity_type="flashcard_review",
            source_type="flashcard_review",
            source_id=f"{card.id}:{prog.review_count}",
            idempotency_key=f"flashcard_review:{profile.id}:{card.id}:{prog.review_count}",
            description=f"Reviewed flashcard ({payload.rating.value})",
        )
        self.gamification.record_learning_event(
            student_id=profile.id,
            activity_type="flashcard_review",
            source_id=f"{card.id}:{prog.review_count}",
            occurred_at=now,
            metadata={"rating": payload.rating.value},
        )
        newly_unlocked = self.gamification.evaluate_achievements(profile.id)
        self.db.commit()

        return FlashcardReviewResponse(
            flashcard_id=card.id,
            review_count=prog.review_count,
            difficulty_rating=payload.rating,
            interval_days=interval_days,
            last_reviewed_at=now,
            next_review_at=next_review_at,
            mastery_status=mastery,
            points_awarded=points_awarded,
            newly_unlocked_achievements=newly_unlocked,
        )

    def toggle_favorite(
        self, *, profile: StudentProfile, flashcard_id: uuid.UUID, is_favorite: bool
    ) -> FlashcardItemResponse:
        card = self.repo.get_flashcard(flashcard_id)
        if card is None or card.deck is None or not self._can_student_access_deck(profile, card.deck):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Flashcard not found."
            )
        prog = self.repo.get_flashcard_progress(profile.id, card.id)
        if prog is None:
            prog = StudentFlashcardProgress(
                student_id=profile.id,
                flashcard_id=card.id,
                is_favorite=is_favorite,
            )
            self.db.add(prog)
        else:
            prog.is_favorite = is_favorite
        self.db.commit()
        return self._serialize_card(card, prog)

    def list_due_flashcards(
        self, *, profile: StudentProfile, limit: int = 30
    ) -> list[FlashcardItemResponse]:
        enrolled = [
            link.subject_id for link in profile.student_subjects if link.subject is not None
        ]
        decks = self.repo.list_student_accessible_decks(
            student_id=profile.id, class_id=profile.class_id, subject_ids=enrolled
        )
        progress_map = {
            p.flashcard_id: p for p in self.repo.list_student_flashcard_progress(profile.id)
        }
        now = utc_now()
        due_items: list[FlashcardItemResponse] = []
        for deck in decks:
            for card in deck.cards:
                if card.status == FlashcardStatus.ARCHIVED:
                    continue
                prog = progress_map.get(card.id)
                if prog is None:
                    due_items.append(self._serialize_card(card, None))
                else:
                    next_rev = ensure_utc(prog.next_review_at)
                    if next_rev is None or next_rev <= now:
                        due_items.append(self._serialize_card(card, prog))
                if len(due_items) >= limit:
                    return due_items
        return due_items

    def get_progress_summary(
        self, profile: StudentProfile
    ) -> FlashcardProgressSummaryResponse:
        rows = self.repo.list_student_flashcard_progress(profile.id)
        now = utc_now()
        due_now = sum(
            1
            for p in rows
            if p.next_review_at is not None and (ensure_utc(p.next_review_at) or now) <= now
        )
        mastered = sum(1 for p in rows if p.mastery_status == FlashcardMasteryStatus.MASTERED)
        learning = sum(
            1
            for p in rows
            if p.mastery_status in (FlashcardMasteryStatus.LEARNING, FlashcardMasteryStatus.REVIEWING)
        )
        favorites = sum(1 for p in rows if p.is_favorite)
        total_reviews = sum(p.review_count for p in rows)
        return FlashcardProgressSummaryResponse(
            total_cards_tracked=len(rows),
            due_now=due_now,
            mastered_count=mastered,
            learning_count=learning,
            favorites_count=favorites,
            total_reviews=total_reviews,
        )

    # ------------------------------------------------------------------
    # Internal Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _can_student_access_deck(profile: StudentProfile, deck: FlashcardDeck) -> bool:
        if deck.class_id != profile.class_id:
            return False
        enrolled = {
            link.subject_id for link in profile.student_subjects if link.subject is not None
        }
        if enrolled and deck.subject_id not in enrolled:
            return False
        if deck.visibility == FlashcardVisibility.SHARED:
            return deck.status == FlashcardStatus.PUBLISHED
        return (
            deck.owner_student_id == profile.id
            and deck.status != FlashcardStatus.ARCHIVED
        )

    @staticmethod
    def _extract_grounded_flashcards(
        hits: list, target_count: int
    ) -> list[tuple[str, str, str, str, uuid.UUID | None, int | None]]:
        def_re = re.compile(
            r"^([A-Z][A-Za-z0-9' \-]{2,48}?)\s+(?:is defined as|is called|refers to|means|states that|is)\s+(.{15,240})$"
        )
        formula_re = re.compile(r"\b([A-Za-z][A-Za-z0-9_]{0,8}\s*=\s*[^,\n.;]{1,36})")
        out: list[tuple[str, str, str, str, uuid.UUID | None, int | None]] = []
        seen: set[str] = set()

        for hit in hits:
            ref = (
                f"{hit.resource_title}, Page {hit.chunk.page_start}"
                if hit.chunk.page_start
                else hit.resource_title
            )
            sentences = re.split(r"(?<=[.!?])\s+|\n+", hit.chunk.chunk_text)
            for raw in sentences:
                sent = " ".join(raw.strip().split())
                if len(sent) < 22:
                    continue
                m = def_re.match(sent)
                if m:
                    term = m.group(1).strip(" :-")
                    defn = m.group(2).strip()
                    key = term.lower()
                    if key not in seen:
                        seen.add(key)
                        out.append(
                            (
                                f"What is {term}?",
                                defn,
                                f"AI-generated study card grounded in {ref}.",
                                ref,
                                hit.chunk.book_id,
                                hit.chunk.page_start,
                            )
                        )
                else:
                    fm = formula_re.search(sent)
                    if fm:
                        expr = fm.group(1).strip()
                        key = f"formula:{expr.lower()}"
                        if key not in seen:
                            seen.add(key)
                            out.append(
                                (
                                    f"State the textbook relation for: {sent.replace(expr, '____')[:140]}",
                                    expr,
                                    f"AI-generated formula card grounded in {ref}.",
                                    ref,
                                    hit.chunk.book_id,
                                    hit.chunk.page_start,
                                )
                            )
                if len(out) >= target_count:
                    return out
        return out

    def _serialize_deck_summary(
        self,
        deck: FlashcardDeck,
        progress_map: dict[uuid.UUID, StudentFlashcardProgress],
    ) -> FlashcardDeckSummaryResponse:
        now = utc_now()
        active_cards = [c for c in deck.cards if c.status != FlashcardStatus.ARCHIVED]
        due = 0
        mastered = 0
        for c in active_cards:
            p = progress_map.get(c.id)
            if p is None:
                due += 1
            else:
                if p.mastery_status == FlashcardMasteryStatus.MASTERED:
                    mastered += 1
                next_rev = ensure_utc(p.next_review_at)
                if next_rev is None or next_rev <= now:
                    due += 1
        return FlashcardDeckSummaryResponse(
            id=deck.id,
            title=deck.title,
            description=deck.description,
            class_id=deck.class_id,
            class_name=deck.academic_class.name if deck.academic_class else "",
            subject_id=deck.subject_id,
            subject_name=deck.subject.name if deck.subject else "",
            chapter_id=deck.chapter_id,
            chapter_title=(
                f"Chapter {deck.chapter.chapter_number}: {deck.chapter.title}"
                if deck.chapter
                else None
            ),
            topic_id=deck.topic_id,
            topic_name=deck.topic.topic_name if deck.topic else None,
            visibility=deck.visibility,
            source_type=deck.source_type,
            status=deck.status,
            total_cards=len(active_cards),
            due_cards=due,
            mastered_cards=mastered,
            created_at=deck.created_at,
        )

    def _serialize_deck_detail(
        self,
        deck: FlashcardDeck,
        progress_map: dict[uuid.UUID, StudentFlashcardProgress],
    ) -> FlashcardDeckDetailResponse:
        summary = self._serialize_deck_summary(deck, progress_map)
        cards = [
            self._serialize_card(c, progress_map.get(c.id))
            for c in deck.cards
            if c.status != FlashcardStatus.ARCHIVED
        ]
        return FlashcardDeckDetailResponse(**summary.model_dump(), cards=cards)

    @staticmethod
    def _serialize_card(
        card: Flashcard, prog: StudentFlashcardProgress | None
    ) -> FlashcardItemResponse:
        now = utc_now()
        next_rev = ensure_utc(prog.next_review_at) if prog else None
        is_due = prog is None or next_rev is None or next_rev <= now
        return FlashcardItemResponse(
            id=card.id,
            deck_id=card.deck_id,
            question=card.question,
            answer=card.answer,
            explanation=card.explanation,
            difficulty=card.difficulty,
            source_reference=card.source_reference,
            source_book_id=card.source_book_id,
            source_page=card.source_page,
            source_type=card.source_type,
            status=card.status,
            review_count=prog.review_count if prog else 0,
            difficulty_rating=prog.difficulty_rating if prog else None,
            is_favorite=prog.is_favorite if prog else False,
            last_reviewed_at=prog.last_reviewed_at if prog else None,
            next_review_at=prog.next_review_at if prog else None,
            mastery_status=prog.mastery_status if prog else FlashcardMasteryStatus.NEW,
            is_due=is_due,
        )
