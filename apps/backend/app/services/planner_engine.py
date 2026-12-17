from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, time, timedelta
import uuid

from app.models.planner import ChapterProgressStatus, RevisionFrequency, StudyTaskType

WEEKDAY_INDEX_TO_KEY: dict[int, str] = {
    0: "mon",
    1: "tue",
    2: "wed",
    3: "thu",
    4: "fri",
    5: "sat",
    6: "sun",
}


def time_to_minutes(value: time) -> int:
    return value.hour * 60 + value.minute


def minutes_to_time(total_minutes: int) -> time:
    clamped = max(0, min(total_minutes, 23 * 60 + 59))
    return time(hour=clamped // 60, minute=clamped % 60)


def intervals_overlap(
    start_a: time | None,
    end_a: time | None,
    start_b: time | None,
    end_b: time | None,
) -> bool:
    """Return True if two [start, end) intervals strictly overlap."""
    if start_a is None or end_a is None or start_b is None or end_b is None:
        return False
    a0, a1 = time_to_minutes(start_a), time_to_minutes(end_a)
    b0, b1 = time_to_minutes(start_b), time_to_minutes(end_b)
    return a0 < b1 and b0 < a1


@dataclass(frozen=True)
class ChapterEngineInput:
    chapter_id: uuid.UUID
    chapter_number: str
    chapter_title: str
    book_id: uuid.UUID
    start_page: int | None
    end_page: int | None
    status: ChapterProgressStatus
    total_study_minutes: int
    estimated_minutes_override: int | None
    display_order: int


@dataclass(frozen=True)
class SubjectEngineInput:
    subject_id: uuid.UUID
    subject_name: str
    priority_level: int = 1
    self_estimated_difficulty: int = 3
    total_chapters: int = 0
    completed_chapters: int = 0
    total_study_minutes: int = 0
    days_since_last_studied: int | None = None
    pending_revision_count: int = 0
    chapters: list[ChapterEngineInput] = field(default_factory=list)


@dataclass(frozen=True)
class ComputedSubjectPriority:
    subject_id: uuid.UUID
    subject_name: str
    priority_score: float
    weakness_score: float
    difficulty_score: float
    urgency_score: float
    revision_score: float
    is_initial_estimate: bool
    explanation: str


@dataclass(frozen=True)
class DueRevisionInput:
    scheduled_date: date
    subject_id: uuid.UUID
    subject_name: str
    chapter_id: uuid.UUID
    chapter_number: str
    chapter_title: str
    duration_minutes: int = 30


@dataclass(frozen=True)
class PreservedTaskBlock:
    scheduled_date: date
    start_time: time | None
    end_time: time | None
    duration_minutes: int
    task_type: StudyTaskType
    chapter_id: uuid.UUID | None


@dataclass(frozen=True)
class GeneratedTaskDraft:
    subject_id: uuid.UUID
    chapter_id: uuid.UUID | None
    task_title: str
    task_description: str | None
    task_type: StudyTaskType
    scheduled_date: date
    start_time: time
    end_time: time
    estimated_duration_minutes: int
    priority_score: float
    priority_reason: str


@dataclass(frozen=True)
class GeneratedScheduleResult:
    tasks: list[GeneratedTaskDraft]
    priority_breakdown: list[ComputedSubjectPriority]
    feasibility_warning: str | None
    plan_summary: str


def compute_revision_offsets(frequency: RevisionFrequency) -> list[int]:
    if frequency == RevisionFrequency.DAILY:
        return [1, 2, 3]
    if frequency == RevisionFrequency.EVERY_3_DAYS:
        return [3, 6, 9]
    if frequency == RevisionFrequency.WEEKLY:
        return [7, 14, 21]
    # Default: SPACED_1_3_7
    return [1, 3, 7]


def compute_revision_dates(completed_on: date, frequency: RevisionFrequency) -> list[date]:
    return [completed_on + timedelta(days=offset) for offset in compute_revision_offsets(frequency)]


def estimate_chapter_total_minutes(
    chapter: ChapterEngineInput, preferred_session_minutes: int
) -> int:
    if chapter.estimated_minutes_override is not None and chapter.estimated_minutes_override >= 15:
        return chapter.estimated_minutes_override
    if (
        chapter.start_page is not None
        and chapter.end_page is not None
        and chapter.end_page >= chapter.start_page
    ):
        page_count = chapter.end_page - chapter.start_page + 1
        return max(30, min(180, page_count * 8))
    return max(45, preferred_session_minutes)


def estimate_chapter_remaining_minutes(
    chapter: ChapterEngineInput, preferred_session_minutes: int
) -> int:
    total = estimate_chapter_total_minutes(chapter, preferred_session_minutes)
    return max(15, total - max(0, chapter.total_study_minutes))


def compute_subject_priorities(
    subjects: list[SubjectEngineInput],
    *,
    days_until_exam: int | None,
) -> list[ComputedSubjectPriority]:
    """Deterministic rule-based priority engine.

    Formula:
        Priority Score = 0.35 * W + 0.30 * D + 0.20 * U + 0.15 * R

    All components are normalized to 0..100. Because Phase 3 does not include
    quizzes or exams yet, W represents an initial study-attention estimate derived
    from student priority level, syllabus incompletion, and low recent study
    activity, transparently flagged via is_initial_estimate=True.
    """
    results: list[ComputedSubjectPriority] = []
    priority_base_map = {1: 35.0, 2: 58.0, 3: 78.0}

    for subj in subjects:
        total_ch = max(0, subj.total_chapters)
        completed_ch = min(total_ch, max(0, subj.completed_chapters))
        remaining_ch = max(0, total_ch - completed_ch)
        remaining_ratio = (remaining_ch / total_ch) if total_ch > 0 else 0.5

        # W: Initial estimate combining student priority & activity/incompletion
        base_w = priority_base_map.get(subj.priority_level, 35.0)
        incompletion_bonus = remaining_ratio * 14.0
        if subj.total_study_minutes == 0:
            activity_bonus = 8.0
        elif subj.days_since_last_studied is not None and subj.days_since_last_studied >= 5:
            activity_bonus = 6.0
        else:
            activity_bonus = 0.0
        weakness_score = round(min(100.0, max(0.0, base_w + incompletion_bonus + activity_bonus)), 2)

        # D: Self-estimated difficulty (1..5 -> 20..100)
        clamped_diff = min(5, max(1, subj.self_estimated_difficulty))
        difficulty_score = round(clamped_diff * 20.0, 2)

        # U: Exam urgency & remaining syllabus share
        if days_until_exam is None:
            urgency_score = round(35.0 + 35.0 * remaining_ratio, 2)
        else:
            if days_until_exam <= 7:
                time_pressure = 100.0
            elif days_until_exam <= 21:
                time_pressure = 85.0
            elif days_until_exam <= 45:
                time_pressure = 65.0
            elif days_until_exam <= 90:
                time_pressure = 45.0
            else:
                time_pressure = 25.0
            urgency_score = round(
                min(100.0, 0.55 * time_pressure + 0.45 * (remaining_ratio * 100.0)), 2
            )

        # R: Revision need from due revisions + staleness
        staleness_points = 0.0
        if subj.days_since_last_studied is not None:
            if subj.days_since_last_studied >= 7:
                staleness_points = 25.0
            elif subj.days_since_last_studied >= 3:
                staleness_points = 10.0
        revision_score = round(
            min(100.0, subj.pending_revision_count * 35.0 + staleness_points), 2
        )

        priority_score = round(
            0.35 * weakness_score
            + 0.30 * difficulty_score
            + 0.20 * urgency_score
            + 0.15 * revision_score,
            2,
        )

        # Build clear human-readable explanation
        explanation_parts = [
            f"Initial estimate (no quiz scores yet)",
            f"priority {subj.priority_level}/3",
            f"difficulty {clamped_diff}/5",
        ]
        if total_ch > 0:
            explanation_parts.append(f"{remaining_ch}/{total_ch} chapters remaining")
        else:
            explanation_parts.append("no published chapters linked yet")
        if days_until_exam is not None:
            explanation_parts.append(f"{max(0, days_until_exam)}d to exam")
        if subj.pending_revision_count > 0:
            explanation_parts.append(f"{subj.pending_revision_count} revision(s) due")
        if subj.total_study_minutes == 0:
            explanation_parts.append("not studied yet")

        results.append(
            ComputedSubjectPriority(
                subject_id=subj.subject_id,
                subject_name=subj.subject_name,
                priority_score=priority_score,
                weakness_score=weakness_score,
                difficulty_score=difficulty_score,
                urgency_score=urgency_score,
                revision_score=revision_score,
                is_initial_estimate=True,
                explanation="; ".join(explanation_parts) + ".",
            )
        )

    results.sort(key=lambda item: (-item.priority_score, item.subject_name.lower()))
    return results


def _subtract_busy_intervals(
    window_start: int,
    window_end: int,
    busy_blocks: list[tuple[int, int]],
    break_minutes: int,
) -> list[tuple[int, int]]:
    """Return sorted free [start, end) minute intervals inside the study window."""
    if window_end <= window_start:
        return []
    expanded: list[tuple[int, int]] = []
    for b_start, b_end in busy_blocks:
        if b_end <= window_start or b_start >= window_end:
            continue
        pad_start = max(window_start, b_start - break_minutes)
        pad_end = min(window_end, b_end + break_minutes)
        expanded.append((pad_start, pad_end))

    if not expanded:
        return [(window_start, window_end)]

    expanded.sort()
    merged: list[tuple[int, int]] = [expanded[0]]
    for cur_start, cur_end in expanded[1:]:
        prev_start, prev_end = merged[-1]
        if cur_start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, cur_end))
        else:
            merged.append((cur_start, cur_end))

    free: list[tuple[int, int]] = []
    cursor = window_start
    for b_start, b_end in merged:
        if b_start > cursor:
            free.append((cursor, b_start))
        cursor = max(cursor, b_end)
    if cursor < window_end:
        free.append((cursor, window_end))
    return free


def _count_study_days_between(start_d: date, end_d: date, study_days_set: set[str]) -> int:
    if end_d < start_d:
        return 0
    total = 0
    cur = start_d
    while cur <= end_d:
        if WEEKDAY_INDEX_TO_KEY[cur.weekday()] in study_days_set:
            total += 1
        cur += timedelta(days=1)
    return total


def generate_schedule(
    *,
    start_date: date,
    end_date: date,
    study_days: list[str],
    preferred_start_time: time,
    preferred_end_time: time,
    daily_target_minutes: int,
    preferred_session_minutes: int,
    break_duration_minutes: int,
    subjects: list[SubjectEngineInput],
    exam_date: date | None = None,
    due_revisions: list[DueRevisionInput] | None = None,
    preserved_tasks: list[PreservedTaskBlock] | None = None,
    today_date: date | None = None,
) -> GeneratedScheduleResult:
    """Deterministically generate non-overlapping study tasks over [start_date, end_date]."""
    ref_today = today_date or start_date
    days_until_exam = (exam_date - ref_today).days if exam_date is not None else None
    priorities = compute_subject_priorities(subjects, days_until_exam=days_until_exam)
    priority_by_subject = {item.subject_id: item for item in priorities}
    subject_map = {item.subject_id: item for item in subjects}

    if not subjects:
        return GeneratedScheduleResult(
            tasks=[],
            priority_breakdown=[],
            feasibility_warning="Select at least one subject in your academic profile before generating a plan.",
            plan_summary="No tasks generated because no subjects are selected.",
        )

    study_days_set = set(study_days)
    window_start = time_to_minutes(preferred_start_time)
    window_end = time_to_minutes(preferred_end_time)

    # Index preserved tasks by date (completed tasks never get overwritten or overlapped)
    preserved_by_date: dict[date, list[PreservedTaskBlock]] = {}
    for block in preserved_tasks or []:
        preserved_by_date.setdefault(block.scheduled_date, []).append(block)

    # Index due revisions by date
    revisions_by_date: dict[date, list[DueRevisionInput]] = {}
    for rev in due_revisions or []:
        revisions_by_date.setdefault(rev.scheduled_date, []).append(rev)

    # Prepare per-subject incomplete chapter queue with simulated remaining minutes
    # In-progress chapters come first, then not-started ordered by display_order
    subject_chapter_queues: dict[uuid.UUID, list[list[object]]] = {}
    total_remaining_syllabus_minutes = 0
    for subj in subjects:
        incomplete = [
            ch for ch in subj.chapters if ch.status != ChapterProgressStatus.COMPLETED
        ]
        incomplete.sort(
            key=lambda ch: (
                0 if ch.status == ChapterProgressStatus.IN_PROGRESS else 1,
                ch.display_order,
                ch.chapter_number,
            )
        )
        queue: list[list[object]] = []
        for ch in incomplete:
            rem = estimate_chapter_remaining_minutes(ch, preferred_session_minutes)
            total_remaining_syllabus_minutes += rem
            queue.append([ch, rem])
        subject_chapter_queues[subj.subject_id] = queue

    # Weighted round-robin allocation tracker
    total_priority_weight = sum(max(1.0, p.priority_score) for p in priorities)
    allocated_minutes_by_subject: dict[uuid.UUID, float] = {p.subject_id: 0.0 for p in priorities}
    total_allocated_minutes = 0.0

    generated_tasks: list[GeneratedTaskDraft] = []
    window_capacity_shortfall = False
    scheduled_days_count = 0

    cur_date = start_date
    while cur_date <= end_date:
        weekday_key = WEEKDAY_INDEX_TO_KEY[cur_date.weekday()]
        if weekday_key not in study_days_set:
            cur_date += timedelta(days=1)
            continue

        scheduled_days_count += 1
        existing_blocks = preserved_by_date.get(cur_date, [])
        existing_minutes = sum(max(0, b.duration_minutes) for b in existing_blocks)
        remaining_daily_budget = max(0, daily_target_minutes - existing_minutes)

        if remaining_daily_budget < 15:
            cur_date += timedelta(days=1)
            continue

        busy_intervals = [
            (time_to_minutes(b.start_time), time_to_minutes(b.end_time))
            for b in existing_blocks
            if b.start_time is not None and b.end_time is not None
        ]
        existing_revision_chapters = {
            b.chapter_id
            for b in existing_blocks
            if b.task_type == StudyTaskType.REVISION and b.chapter_id is not None
        }

        free_intervals = _subtract_busy_intervals(
            window_start, window_end, busy_intervals, break_duration_minutes
        )

        # Build day-level queue of due revisions (deduplicated against preserved blocks)
        day_revisions: list[DueRevisionInput] = []
        seen_rev_chapters = set(existing_revision_chapters)
        for rev in revisions_by_date.get(cur_date, []):
            if rev.chapter_id not in seen_rev_chapters and rev.subject_id in subject_map:
                seen_rev_chapters.add(rev.chapter_id)
                day_revisions.append(rev)

        last_subject_today: uuid.UUID | None = None
        scheduled_today_minutes = 0

        for interval_start, interval_end in free_intervals:
            cursor = interval_start
            while remaining_daily_budget >= 15 and (interval_end - cursor) >= 15:
                available_slot = interval_end - cursor

                # 1) Prioritize due revision tasks first
                if day_revisions:
                    rev = day_revisions[0]
                    block_minutes = min(
                        rev.duration_minutes,
                        preferred_session_minutes,
                        remaining_daily_budget,
                        available_slot,
                    )
                    if block_minutes < 15:
                        break
                    day_revisions.pop(0)
                    p_info = priority_by_subject[rev.subject_id]
                    generated_tasks.append(
                        GeneratedTaskDraft(
                            subject_id=rev.subject_id,
                            chapter_id=rev.chapter_id,
                            task_title=f"Revise Ch. {rev.chapter_number}: {rev.chapter_title}",
                            task_description=(
                                f"Scheduled spaced revision for {rev.subject_name} "
                                f"Chapter {rev.chapter_number} ({rev.chapter_title})."
                            ),
                            task_type=StudyTaskType.REVISION,
                            scheduled_date=cur_date,
                            start_time=minutes_to_time(cursor),
                            end_time=minutes_to_time(cursor + block_minutes),
                            estimated_duration_minutes=block_minutes,
                            priority_score=p_info.priority_score,
                            priority_reason=(
                                f"Spaced revision scheduled for completed chapter. {p_info.explanation}"
                            ),
                        )
                    )
                    cursor += block_minutes + break_duration_minutes
                    remaining_daily_budget -= block_minutes
                    scheduled_today_minutes += block_minutes
                    last_subject_today = rev.subject_id
                    continue

                # 2) Pick next learning/reading subject via weighted deficit
                desired_block = min(preferred_session_minutes, remaining_daily_budget, available_slot)
                if desired_block < 15:
                    break

                best_subject_id = _select_next_subject(
                    priorities=priorities,
                    allocated_minutes=allocated_minutes_by_subject,
                    total_allocated=total_allocated_minutes + desired_block,
                    total_priority_weight=total_priority_weight,
                    last_subject_today=last_subject_today,
                    subject_chapter_queues=subject_chapter_queues,
                )
                p_info = priority_by_subject[best_subject_id]
                subj_input = subject_map[best_subject_id]
                queue = subject_chapter_queues[best_subject_id]

                chapter_id: uuid.UUID | None = None
                task_type = StudyTaskType.LEARNING
                if queue:
                    ch_obj = queue[0][0]
                    assert isinstance(ch_obj, ChapterEngineInput)
                    rem_ch_mins = int(queue[0][1])
                    chapter_id = ch_obj.chapter_id
                    task_title = f"Study Ch. {ch_obj.chapter_number}: {ch_obj.chapter_title}"
                    page_hint = (
                        f" (Pages {ch_obj.start_page}-{ch_obj.end_page})"
                        if ch_obj.start_page and ch_obj.end_page
                        else ""
                    )
                    task_description = (
                        f"Focused {subj_input.subject_name} session on Chapter "
                        f"{ch_obj.chapter_number}: {ch_obj.chapter_title}{page_hint}."
                    )
                    if rem_ch_mins <= desired_block:
                        queue.pop(0)
                    else:
                        queue[0][1] = rem_ch_mins - desired_block
                elif subj_input.total_chapters > 0 and subj_input.completed_chapters >= subj_input.total_chapters:
                    # All chapters already completed -> schedule revision/practice block
                    task_type = StudyTaskType.PRACTICE
                    task_title = f"{subj_input.subject_name}: Past Paper & Concept Practice"
                    task_description = (
                        f"All chapters in the active {subj_input.subject_name} textbook are complete. "
                        "Use this block for past papers, model papers, and pairing scheme review."
                    )
                else:
                    # Subject has no published textbook chapters yet -> graceful subject block
                    task_type = StudyTaskType.READING
                    task_title = f"{subj_input.subject_name}: Guided Study & Notes Review"
                    task_description = (
                        f"No published textbook chapters are linked yet for {subj_input.subject_name}. "
                        "Review your class notes, learning materials, or past papers."
                    )

                generated_tasks.append(
                    GeneratedTaskDraft(
                        subject_id=best_subject_id,
                        chapter_id=chapter_id,
                        task_title=task_title,
                        task_description=task_description,
                        task_type=task_type,
                        scheduled_date=cur_date,
                        start_time=minutes_to_time(cursor),
                        end_time=minutes_to_time(cursor + desired_block),
                        estimated_duration_minutes=desired_block,
                        priority_score=p_info.priority_score,
                        priority_reason=p_info.explanation,
                    )
                )
                cursor += desired_block + break_duration_minutes
                remaining_daily_budget -= desired_block
                scheduled_today_minutes += desired_block
                allocated_minutes_by_subject[best_subject_id] += desired_block
                total_allocated_minutes += desired_block
                last_subject_today = best_subject_id

        if existing_minutes + scheduled_today_minutes + 15 <= daily_target_minutes:
            window_capacity_shortfall = True

        cur_date += timedelta(days=1)

    # Feasibility checks
    warnings: list[str] = []
    if exam_date is not None:
        if exam_date < start_date:
            warnings.append(
                f"Your configured exam date ({exam_date.isoformat()}) is in the past. "
                "Update your exam date in Study Preferences for accurate urgency scoring."
            )
        else:
            study_days_until_exam = _count_study_days_between(
                start_date, exam_date, study_days_set
            )
            capacity_until_exam = study_days_until_exam * daily_target_minutes
            if total_remaining_syllabus_minutes > capacity_until_exam and total_remaining_syllabus_minutes > 0:
                shortfall = total_remaining_syllabus_minutes - capacity_until_exam
                needed_daily = (
                    (total_remaining_syllabus_minutes + max(1, study_days_until_exam) - 1)
                    // max(1, study_days_until_exam)
                )
                warnings.append(
                    f"Estimated remaining syllabus ({total_remaining_syllabus_minutes} min) exceeds "
                    f"your available study capacity before {exam_date.isoformat()} "
                    f"({capacity_until_exam} min across {study_days_until_exam} study days, "
                    f"shortfall ~{shortfall} min). Consider increasing your daily target toward "
                    f"~{needed_daily} min/day or adding more study days."
                )

    if window_capacity_shortfall:
        warnings.append(
            "Your study window with break intervals could not fit the entire daily study target "
            "on one or more days. Widen your preferred start/end times or shorten break duration."
        )

    feasibility_warning = " ".join(warnings) if warnings else None

    top_subject = priorities[0].subject_name if priorities else "your subjects"
    plan_summary = (
        f"Scheduled {len(generated_tasks)} study task(s) across {scheduled_days_count} study day(s) "
        f"({start_date.isoformat()} to {end_date.isoformat()}) using rule-based priority scoring. "
        f"Highest-priority focus: {top_subject} ({priorities[0].priority_score:.1f}/100)."
    )

    return GeneratedScheduleResult(
        tasks=generated_tasks,
        priority_breakdown=priorities,
        feasibility_warning=feasibility_warning,
        plan_summary=plan_summary,
    )


def _select_next_subject(
    *,
    priorities: list[ComputedSubjectPriority],
    allocated_minutes: dict[uuid.UUID, float],
    total_allocated: float,
    total_priority_weight: float,
    last_subject_today: uuid.UUID | None,
    subject_chapter_queues: dict[uuid.UUID, list[list[object]]],
) -> uuid.UUID:
    """Pick subject with largest positive allocation deficit, preferring variety on the same day."""
    candidates = priorities
    # Prefer subjects that still have incomplete chapters if any exist
    with_remaining = [p for p in priorities if subject_chapter_queues.get(p.subject_id)]
    if with_remaining:
        candidates = with_remaining

    # Avoid scheduling the exact same subject back-to-back on the same day when alternatives exist
    if last_subject_today is not None and len(candidates) > 1:
        non_repeat = [p for p in candidates if p.subject_id != last_subject_today]
        if non_repeat:
            candidates = non_repeat

    def deficit(item: ComputedSubjectPriority) -> tuple[float, float, str]:
        target_share = (max(1.0, item.priority_score) / max(1.0, total_priority_weight)) * total_allocated
        gap = target_share - allocated_minutes.get(item.subject_id, 0.0)
        return (gap, item.priority_score, item.subject_name.lower())

    best = max(candidates, key=lambda item: (deficit(item)[0], deficit(item)[1]))
    return best.subject_id
