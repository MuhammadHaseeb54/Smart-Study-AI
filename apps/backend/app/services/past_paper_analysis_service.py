from __future__ import annotations

from dataclasses import dataclass
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.academic import AcademicClass, EducationBoard, Subject
from app.models.assessment import (
    Question,
    QuestionSource,
    QuestionType,
    VerificationStatus,
)
from app.models.content import ContentStatus, PastPaper
from app.schemas.assessment import (
    ChapterDistributionItemResponse,
    PastPaperAnalysisOverviewResponse,
    QuestionTypeDistributionItemResponse,
    SupportingPaperItemResponse,
    TopicFrequencyItemResponse,
    YearQuestionDistributionItem,
)

HISTORICAL_ACCURACY_DISCLAIMER = (
    "This analysis is based on the verified past papers available in SmartStudy AI. "
    "It describes historical patterns and does not guarantee future examination questions."
)


@dataclass
class _PaperOccurrence:
    paper: PastPaper
    question: Question
    marks: float | None
    exam_year: int


class PastPaperAnalysisService:
    """Computes strictly factual historical topic frequency & exam trends from verified past papers."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def _collect_verified_occurrences(
        self,
        *,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID | None = None,
        subject_ids: list[uuid.UUID] | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        paper_ids: list[uuid.UUID] | None = None,
        question_type: QuestionType | None = None,
    ) -> tuple[list[PastPaper], list[_PaperOccurrence]]:
        # 1. Load published past papers matching scope
        paper_stmt = (
            select(PastPaper)
            .options(
                selectinload(PastPaper.board),
                selectinload(PastPaper.academic_class),
                selectinload(PastPaper.subject),
            )
            .where(
                PastPaper.board_id == board_id,
                PastPaper.class_id == class_id,
                PastPaper.status == ContentStatus.PUBLISHED,
            )
        )
        if subject_id is not None:
            paper_stmt = paper_stmt.where(PastPaper.subject_id == subject_id)
        elif subject_ids:
            paper_stmt = paper_stmt.where(PastPaper.subject_id.in_(subject_ids))
        if year_from is not None:
            paper_stmt = paper_stmt.where(PastPaper.exam_year >= year_from)
        if year_to is not None:
            paper_stmt = paper_stmt.where(PastPaper.exam_year <= year_to)
        if paper_ids:
            paper_stmt = paper_stmt.where(PastPaper.id.in_(paper_ids))

        papers = list(self.db.scalars(paper_stmt.order_by(PastPaper.exam_year.asc())).all())
        if not papers:
            return [], []

        paper_by_id = {p.id: p for p in papers}
        matching_paper_ids = list(paper_by_id.keys())

        # 2. Load verified QuestionSource links for those papers
        src_stmt = (
            select(QuestionSource)
            .join(Question, QuestionSource.question_id == Question.id)
            .options(
                selectinload(QuestionSource.question).options(
                    selectinload(Question.chapter),
                    selectinload(Question.topic),
                    selectinload(Question.subject),
                )
            )
            .where(
                QuestionSource.past_paper_id.in_(matching_paper_ids),
                Question.verification_status == VerificationStatus.VERIFIED,
                Question.is_active.is_(True),
            )
        )
        if question_type is not None:
            src_stmt = src_stmt.where(Question.question_type == question_type)

        sources = list(self.db.scalars(src_stmt).all())

        occurrences: list[_PaperOccurrence] = []
        seen_pairs: set[tuple[uuid.UUID, uuid.UUID, str]] = set()
        papers_with_verified_questions: set[uuid.UUID] = set()

        for src in sources:
            paper = paper_by_id.get(src.past_paper_id)
            if paper is None or src.question is None:
                continue
            dedupe_key = (paper.id, src.question.id, src.source_question_number or "")
            if dedupe_key in seen_pairs:
                continue
            seen_pairs.add(dedupe_key)
            papers_with_verified_questions.add(paper.id)
            marks_val = src.marks if src.marks is not None else src.question.marks
            occurrences.append(
                _PaperOccurrence(
                    paper=paper,
                    question=src.question,
                    marks=marks_val,
                    exam_year=src.exam_year or paper.exam_year,
                )
            )

        # Also check any verified Question whose source_paper_id points directly without QuestionSource row
        direct_stmt = (
            select(Question)
            .options(
                selectinload(Question.chapter),
                selectinload(Question.topic),
                selectinload(Question.subject),
            )
            .where(
                Question.source_paper_id.in_(matching_paper_ids),
                Question.verification_status == VerificationStatus.VERIFIED,
                Question.is_active.is_(True),
            )
        )
        if question_type is not None:
            direct_stmt = direct_stmt.where(Question.question_type == question_type)

        linked_q_paper_pairs = {(o.paper.id, o.question.id) for o in occurrences}
        for q in self.db.scalars(direct_stmt).all():
            if q.source_paper_id is None:
                continue
            if (q.source_paper_id, q.id) in linked_q_paper_pairs:
                continue
            paper = paper_by_id.get(q.source_paper_id)
            if paper is None:
                continue
            papers_with_verified_questions.add(paper.id)
            occurrences.append(
                _PaperOccurrence(
                    paper=paper,
                    question=q,
                    marks=q.marks,
                    exam_year=q.source_year or paper.exam_year,
                )
            )

        # Distinct analyzed papers = papers that have at least 1 verified question (never inflate or double-count!)
        analyzed_papers = [p for p in papers if p.id in papers_with_verified_questions]
        return analyzed_papers, occurrences

    def get_overview(
        self,
        *,
        board_id: uuid.UUID,
        class_id: uuid.UUID,
        subject_id: uuid.UUID | None = None,
        subject_ids: list[uuid.UUID] | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
        paper_ids: list[uuid.UUID] | None = None,
        question_type: QuestionType | None = None,
    ) -> PastPaperAnalysisOverviewResponse:
        board = self.db.get(EducationBoard, board_id)
        academic_class = self.db.get(AcademicClass, class_id)
        subject = self.db.get(Subject, subject_id) if subject_id else None

        analyzed_papers, occurrences = self._collect_verified_occurrences(
            board_id=board_id,
            class_id=class_id,
            subject_id=subject_id,
            subject_ids=subject_ids,
            year_from=year_from,
            year_to=year_to,
            paper_ids=paper_ids,
            question_type=question_type,
        )

        papers_count = len(analyzed_papers)
        questions_count = len(occurrences)
        years = sorted({p.exam_year for p in analyzed_papers})
        yr_from = years[0] if years else None
        yr_to = years[-1] if years else None

        if papers_count == 0:
            limitation = (
                "No verified past paper questions are currently available for this selection. "
                "Historical trends will appear once past papers are uploaded, extracted, and verified."
            )
        elif papers_count < 3:
            limitation = (
                f"Limited historical sample: only {papers_count} verified past paper(s) analyzed "
                f"({yr_from}–{yr_to}). Interpret frequency percentages cautiously until more years are verified."
            )
        else:
            limitation = None

        top_topics = self._compute_topic_frequencies(analyzed_papers, occurrences)
        chapter_dist = self._compute_chapter_distribution(occurrences)
        yearly_trends = self._compute_yearly_trends(analyzed_papers, occurrences)
        q_types = self._compute_question_types(occurrences)

        per_paper_counts: dict[uuid.UUID, int] = {}
        for occ in occurrences:
            per_paper_counts[occ.paper.id] = per_paper_counts.get(occ.paper.id, 0) + 1

        supporting = [
            SupportingPaperItemResponse(
                id=p.id,
                title=p.title,
                exam_year=p.exam_year,
                exam_type=p.exam_type.value,
                verified_questions_count=per_paper_counts.get(p.id, 0),
            )
            for p in analyzed_papers
        ]

        return PastPaperAnalysisOverviewResponse(
            board_name=board.name if board else "",
            class_name=academic_class.name if academic_class else "",
            subject_id=subject_id,
            subject_name=subject.name if subject else None,
            papers_analyzed=papers_count,
            verified_questions_analyzed=questions_count,
            year_from=yr_from,
            year_to=yr_to,
            data_limitation_note=limitation,
            accuracy_disclaimer=HISTORICAL_ACCURACY_DISCLAIMER,
            top_topics=top_topics,
            chapter_distribution=chapter_dist,
            yearly_trends=yearly_trends,
            question_types=q_types,
            supporting_papers=supporting,
        )

    def get_topic_frequency(self, **kwargs) -> list[TopicFrequencyItemResponse]:
        return self.get_overview(**kwargs).top_topics

    def get_chapter_distribution(self, **kwargs) -> list[ChapterDistributionItemResponse]:
        return self.get_overview(**kwargs).chapter_distribution

    def get_yearly_trends(self, **kwargs) -> list[YearQuestionDistributionItem]:
        return self.get_overview(**kwargs).yearly_trends

    def get_question_types(self, **kwargs) -> list[QuestionTypeDistributionItemResponse]:
        return self.get_overview(**kwargs).question_types

    @staticmethod
    def _compute_topic_frequencies(
        analyzed_papers: list[PastPaper], occurrences: list[_PaperOccurrence]
    ) -> list[TopicFrequencyItemResponse]:
        total_papers = len(analyzed_papers)
        if total_papers == 0 or not occurrences:
            return []

        buckets: dict[str, dict[str, object]] = {}
        for occ in occurrences:
            q = occ.question
            if q.topic is not None:
                key = f"topic:{q.topic.id}"
                topic_id = q.topic.id
                topic_name = q.topic.topic_name
            elif q.chapter is not None:
                key = f"chapter:{q.chapter.id}"
                topic_id = None
                topic_name = f"Chapter {q.chapter.chapter_number}: {q.chapter.title} (General)"
            else:
                key = "unmapped"
                topic_id = None
                topic_name = "Unassigned Topic"

            ch_id = q.chapter.id if q.chapter else None
            ch_title = (
                f"Chapter {q.chapter.chapter_number}: {q.chapter.title}" if q.chapter else None
            )

            entry = buckets.setdefault(
                key,
                {
                    "topic_id": topic_id,
                    "topic_name": topic_name,
                    "chapter_id": ch_id,
                    "chapter_title": ch_title,
                    "appearances": 0,
                    "paper_ids": set(),
                    "years": set(),
                    "question_types": set(),
                    "marks_total": 0.0,
                    "marks_present": False,
                    "papers_with_marks": set(),
                },
            )
            entry["appearances"] = int(entry["appearances"]) + 1  # type: ignore[arg-type]
            entry["paper_ids"].add(occ.paper.id)  # type: ignore[union-attr]
            entry["years"].add(occ.exam_year)  # type: ignore[union-attr]
            entry["question_types"].add(q.question_type.value)  # type: ignore[union-attr]
            if occ.marks is not None:
                entry["marks_present"] = True
                entry["marks_total"] = float(entry["marks_total"]) + float(occ.marks)  # type: ignore[arg-type]
                entry["papers_with_marks"].add(occ.paper.id)  # type: ignore[union-attr]

        items: list[TopicFrequencyItemResponse] = []
        for entry in buckets.values():
            paper_ids_set: set[uuid.UUID] = entry["paper_ids"]  # type: ignore[assignment]
            papers_with_topic = len(paper_ids_set)
            coverage_pct = round((papers_with_topic / total_papers) * 100.0, 1)
            marks_present = bool(entry["marks_present"])
            marks_total = round(float(entry["marks_total"]), 1) if marks_present else None  # type: ignore[arg-type]
            papers_with_marks_count = len(entry["papers_with_marks"])  # type: ignore[arg-type]
            avg_marks = (
                round(float(entry["marks_total"]) / papers_with_marks_count, 2)  # type: ignore[arg-type]
                if marks_present and papers_with_marks_count > 0
                else None
            )

            if total_papers >= 2 and coverage_pct >= 66.0:
                hist_label = "Frequently appeared in analyzed papers"
            elif papers_with_topic >= 2:
                hist_label = "Appeared in several previous examinations"
            else:
                hist_label = "Historical trend"

            items.append(
                TopicFrequencyItemResponse(
                    topic_id=entry["topic_id"],  # type: ignore[arg-type]
                    topic_name=str(entry["topic_name"]),
                    chapter_id=entry["chapter_id"],  # type: ignore[arg-type]
                    chapter_title=entry["chapter_title"],  # type: ignore[arg-type]
                    appearances=int(entry["appearances"]),  # type: ignore[arg-type]
                    papers_with_topic=papers_with_topic,
                    paper_coverage_percentage=coverage_pct,
                    years_found=sorted(entry["years"]),  # type: ignore[arg-type]
                    question_types=sorted(entry["question_types"]),  # type: ignore[arg-type]
                    total_verified_marks=marks_total,
                    average_marks_per_paper=avg_marks,
                    historical_label=hist_label,
                )
            )

        items.sort(
            key=lambda x: (-x.papers_with_topic, -x.appearances, x.topic_name.lower())
        )
        return items

    @staticmethod
    def _compute_chapter_distribution(
        occurrences: list[_PaperOccurrence],
    ) -> list[ChapterDistributionItemResponse]:
        total = len(occurrences)
        if total == 0:
            return []
        counts: dict[str, tuple[uuid.UUID | None, str, int]] = {}
        for occ in occurrences:
            ch = occ.question.chapter
            if ch is not None:
                key = str(ch.id)
                title = f"Chapter {ch.chapter_number}: {ch.title}"
                ch_id = ch.id
            else:
                key = "unassigned"
                title = "Unassigned Chapter"
                ch_id = None
            prev = counts.get(key)
            counts[key] = (ch_id, title, (prev[2] + 1) if prev else 1)

        res = [
            ChapterDistributionItemResponse(
                chapter_id=ch_id,
                chapter_title=title,
                question_count=cnt,
                share_percentage=round((cnt / total) * 100.0, 1),
            )
            for ch_id, title, cnt in counts.values()
        ]
        res.sort(key=lambda x: (-x.question_count, x.chapter_title))
        return res

    @staticmethod
    def _compute_yearly_trends(
        analyzed_papers: list[PastPaper], occurrences: list[_PaperOccurrence]
    ) -> list[YearQuestionDistributionItem]:
        year_papers: dict[int, set[uuid.UUID]] = {}
        year_questions: dict[int, int] = {}
        for p in analyzed_papers:
            year_papers.setdefault(p.exam_year, set()).add(p.id)
            year_questions.setdefault(p.exam_year, 0)
        for occ in occurrences:
            year_papers.setdefault(occ.exam_year, set()).add(occ.paper.id)
            year_questions[occ.exam_year] = year_questions.get(occ.exam_year, 0) + 1
        return [
            YearQuestionDistributionItem(
                exam_year=yr,
                paper_count=len(year_papers[yr]),
                question_count=year_questions.get(yr, 0),
            )
            for yr in sorted(year_papers.keys())
        ]

    @staticmethod
    def _compute_question_types(
        occurrences: list[_PaperOccurrence],
    ) -> list[QuestionTypeDistributionItemResponse]:
        total = len(occurrences)
        if total == 0:
            return []
        counts: dict[str, int] = {}
        for occ in occurrences:
            qt = occ.question.question_type.value
            counts[qt] = counts.get(qt, 0) + 1
        res = [
            QuestionTypeDistributionItemResponse(
                question_type=qt,
                count=cnt,
                share_percentage=round((cnt / total) * 100.0, 1),
            )
            for qt, cnt in counts.items()
        ]
        res.sort(key=lambda x: (-x.count, x.question_type))
        return res
