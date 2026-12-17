from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
import math
import uuid
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status
from sqlalchemy import delete as sa_delete
from sqlalchemy.orm import Session

from app.core.security import utc_now
from app.models.content import Book, Chapter, ContentStatus
from app.models.planner import (
    ChapterProgressStatus,
    DailyGoalStatus,
    NotificationType,
    RevisionFrequency,
    StudentChapterProgress,
    StudentDailyGoal,
    StudentNotification,
    StudentPrioritySubject,
    StudentStudyPreference,
    StudyPlan,
    StudyPlanStatus,
    StudyPlanTask,
    StudySession,
    StudySessionStatus,
    StudyTaskStatus,
    StudyTaskType,
)
from app.models.student import StudentProfile
from app.models.user import User
from app.repositories.planner_repository import PlannerRepository
from app.schemas.academic import (
    AcademicClassResponse,
    AcademicSessionResponse,
    EducationBoardResponse,
    SubjectResponse,
)
from app.schemas.planner import (
    WEEKDAY_ORDER,
    ChapterCompleteRequest,
    ChapterProgressResponse,
    ChapterProgressUpdateRequest,
    DailyGoalResponse,
    DailyGoalUpdateRequest,
    DailyStudyPointResponse,
    PersonalizedDashboardResponse,
    PrioritySubjectConfigSchema,
    StreakSummaryResponse,
    StudentNotificationResponse,
    StudyPlanGenerateRequest,
    StudyPlanRegenerateDayRequest,
    StudyPlanResponse,
    StudyPlanSummaryResponse,
    StudyPlanTaskResponse,
    StudyPreferencesResponse,
    StudyPreferencesUpdateRequest,
    StudySessionFinishRequest,
    StudySessionResponse,
    StudySessionStartRequest,
    StudyTaskCompleteRequest,
    StudyTaskCreateRequest,
    StudyTaskRescheduleRequest,
    StudyTaskUpdateRequest,
    StudyTimeAnalyticsResponse,
    SubjectAnalyticsResponse,
    SubjectPriorityBreakdownResponse,
    SubjectProgressResponse,
    SubjectStudyTimeItemResponse,
    TaskAnalyticsResponse,
    WeekdayKey,
)
from app.services.planner_engine import (
    WEEKDAY_INDEX_TO_KEY,
    ChapterEngineInput,
    DueRevisionInput,
    PreservedTaskBlock,
    SubjectEngineInput,
    compute_revision_dates,
    compute_subject_priorities,
    generate_schedule,
    intervals_overlap,
    minutes_to_time,
    time_to_minutes,
)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _get_zone(tz_name: str | None) -> ZoneInfo:
    try:
        return ZoneInfo(tz_name or "Asia/Karachi")
    except ZoneInfoNotFoundError:
        return ZoneInfo("UTC")


def _local_now(tz_name: str | None) -> datetime:
    return utc_now().astimezone(_get_zone(tz_name))


def _local_date(dt: datetime, tz_name: str | None) -> date:
    return _ensure_utc(dt).astimezone(_get_zone(tz_name)).date()


def _parse_study_days(raw: str) -> list[WeekdayKey]:
    parts = {item.strip().lower() for item in raw.split(",") if item.strip()}
    ordered: list[WeekdayKey] = [day for day in WEEKDAY_ORDER if day in parts]
    return ordered or ["mon", "tue", "wed", "thu", "fri", "sat"]


def _session_elapsed_seconds(session: StudySession, now: datetime | None = None) -> int:
    if session.status in (StudySessionStatus.COMPLETED, StudySessionStatus.INTERRUPTED):
        return max(0, session.duration_seconds)
    base = max(0, session.accumulated_active_seconds)
    if session.status == StudySessionStatus.ACTIVE:
        ref = _ensure_utc(session.last_resumed_at or session.started_at)
        current = _ensure_utc(now or utc_now())
        delta = max(0, int((current - ref).total_seconds()))
        return base + delta
    return base


class PlannerService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = PlannerRepository(db)

    # -------------------------------------------------------------------------
    # Profile & Preference Helpers
    # -------------------------------------------------------------------------
    def _require_student_profile(self, user: User) -> StudentProfile:
        profile = self.repo.get_student_profile_by_user_id(user.id)
        if not profile:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please complete academic onboarding before using the study planner.",
            )
        return profile

    def _get_or_create_preferences(self, profile: StudentProfile) -> StudentStudyPreference:
        prefs = self.repo.get_preferences(profile.id)
        if prefs:
            return prefs

        default_target = profile.daily_study_minutes or 120
        default_target = max(15, min(300, default_target))
        prefs = StudentStudyPreference(
            student_id=profile.id,
            daily_target_minutes=default_target,
            preferred_start_time=time(16, 0),
            preferred_end_time=time(21, 0),
            preferred_session_minutes=45,
            break_duration_minutes=10,
            study_days="mon,tue,wed,thu,fri,sat",
            revision_frequency=RevisionFrequency.SPACED_1_3_7,
            timezone="Asia/Karachi",
            exam_date=profile.exam_date,
            min_streak_minutes=15,
            notifications_enabled=True,
        )
        self.repo.save_preferences(prefs)
        self.db.commit()
        refreshed = self.repo.get_preferences(profile.id)
        assert refreshed is not None
        return refreshed

    def _selected_subject_ids(self, profile: StudentProfile) -> list[uuid.UUID]:
        return [link.subject_id for link in profile.student_subjects if link.subject is not None]

    def _serialize_preferences(self, prefs: StudentStudyPreference) -> StudyPreferencesResponse:
        return StudyPreferencesResponse(
            id=prefs.id,
            student_id=prefs.student_id,
            daily_target_minutes=prefs.daily_target_minutes,
            preferred_start_time=prefs.preferred_start_time,
            preferred_end_time=prefs.preferred_end_time,
            preferred_session_minutes=prefs.preferred_session_minutes,
            break_duration_minutes=prefs.break_duration_minutes,
            study_days=_parse_study_days(prefs.study_days),
            revision_frequency=prefs.revision_frequency,
            timezone=prefs.timezone,
            exam_date=prefs.exam_date,
            min_streak_minutes=prefs.min_streak_minutes,
            notifications_enabled=prefs.notifications_enabled,
            priority_subjects=[
                PrioritySubjectConfigSchema(
                    subject_id=ps.subject_id,
                    subject_name=ps.subject.name if ps.subject else None,
                    priority_level=ps.priority_level,
                    self_estimated_difficulty=ps.self_estimated_difficulty,
                )
                for ps in prefs.priority_subjects
            ],
            created_at=prefs.created_at,
            updated_at=prefs.updated_at,
        )

    def get_preferences(self, user: User) -> StudyPreferencesResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        return self._serialize_preferences(prefs)

    def update_preferences(
        self, user: User, payload: StudyPreferencesUpdateRequest
    ) -> StudyPreferencesResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        selected_ids = set(self._selected_subject_ids(profile))

        for item in payload.priority_subjects:
            if item.subject_id not in selected_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="All priority subjects must belong to your selected academic subjects.",
                )

        prefs.daily_target_minutes = payload.daily_target_minutes
        prefs.preferred_start_time = payload.preferred_start_time
        prefs.preferred_end_time = payload.preferred_end_time
        prefs.preferred_session_minutes = payload.preferred_session_minutes
        prefs.break_duration_minutes = payload.break_duration_minutes
        prefs.study_days = ",".join(payload.study_days)
        prefs.revision_frequency = payload.revision_frequency
        prefs.timezone = payload.timezone
        prefs.exam_date = payload.exam_date
        prefs.min_streak_minutes = payload.min_streak_minutes
        prefs.notifications_enabled = payload.notifications_enabled

        # Replace priority subjects cleanly
        prefs.priority_subjects.clear()
        self.db.flush()
        for item in payload.priority_subjects:
            prefs.priority_subjects.append(
                StudentPrioritySubject(
                    preferences_id=prefs.id,
                    subject_id=item.subject_id,
                    priority_level=item.priority_level,
                    self_estimated_difficulty=item.self_estimated_difficulty,
                )
            )

        # Keep Phase 1 student profile fields in sync
        profile.daily_study_minutes = payload.daily_target_minutes
        profile.exam_date = payload.exam_date

        # Refresh today's daily goal target if it exists
        today = _local_now(prefs.timezone).date()
        today_goal = self.repo.get_daily_goal(profile.id, today)
        if today_goal is not None:
            today_goal.target_minutes = payload.daily_target_minutes
            self._recompute_daily_goal_status(today_goal, today)

        self.db.commit()
        refreshed = self.repo.get_preferences(profile.id)
        assert refreshed is not None
        return self._serialize_preferences(refreshed)

    # -------------------------------------------------------------------------
    # Subject Engine Input Builder & Priority Breakdown
    # -------------------------------------------------------------------------
    def _build_subject_engine_inputs(
        self,
        profile: StudentProfile,
        prefs: StudentStudyPreference,
        *,
        today: date,
    ) -> tuple[list[SubjectEngineInput], dict[uuid.UUID, Book], dict[uuid.UUID, StudentChapterProgress]]:
        selected_links = [link for link in profile.student_subjects if link.subject is not None]
        subject_ids = [link.subject_id for link in selected_links]
        canonical_books = self.repo.get_canonical_books_for_profile(profile, subject_ids)

        all_chapter_ids: list[uuid.UUID] = []
        for book in canonical_books.values():
            for ch in book.chapters:
                if ch.is_active:
                    all_chapter_ids.append(ch.id)

        progress_map = self.repo.get_chapter_progress_map(profile.id, all_chapter_ids)
        priority_cfg = {ps.subject_id: ps for ps in prefs.priority_subjects}

        # Study minutes and last studied date per subject from actual finished sessions
        finished_sessions = self.repo.list_finished_sessions(profile.id)
        session_seconds_by_subject: dict[uuid.UUID, int] = {}
        last_studied_by_subject: dict[uuid.UUID, datetime] = {}
        for sess in finished_sessions:
            session_seconds_by_subject[sess.subject_id] = (
                session_seconds_by_subject.get(sess.subject_id, 0) + max(0, sess.duration_seconds)
            )
            ts = _ensure_utc(sess.ended_at or sess.started_at)
            prev = last_studied_by_subject.get(sess.subject_id)
            if prev is None or ts > prev:
                last_studied_by_subject[sess.subject_id] = ts

        # Pending revision tasks per subject
        active_plan = self.repo.get_active_or_paused_plan(profile.id)
        pending_rev_by_subject: dict[uuid.UUID, int] = {}
        if active_plan:
            for t in active_plan.tasks:
                if (
                    t.task_type == StudyTaskType.REVISION
                    and t.status in (StudyTaskStatus.PENDING, StudyTaskStatus.IN_PROGRESS, StudyTaskStatus.RESCHEDULED)
                ):
                    pending_rev_by_subject[t.subject_id] = (
                        pending_rev_by_subject.get(t.subject_id, 0) + 1
                    )

        engine_inputs: list[SubjectEngineInput] = []
        for link in selected_links:
            subj = link.subject
            cfg = priority_cfg.get(subj.id)
            book = canonical_books.get(subj.id)
            active_chapters = (
                sorted(
                    [ch for ch in book.chapters if ch.is_active],
                    key=lambda c: (c.display_order, c.chapter_number),
                )
                if book
                else []
            )
            ch_inputs: list[ChapterEngineInput] = []
            completed_count = 0
            for ch in active_chapters:
                prog = progress_map.get(ch.id)
                st = prog.status if prog else ChapterProgressStatus.NOT_STARTED
                if st == ChapterProgressStatus.COMPLETED:
                    completed_count += 1
                ch_inputs.append(
                    ChapterEngineInput(
                        chapter_id=ch.id,
                        chapter_number=ch.chapter_number,
                        chapter_title=ch.title,
                        book_id=ch.book_id,
                        start_page=ch.start_page,
                        end_page=ch.end_page,
                        status=st,
                        total_study_minutes=prog.total_study_minutes if prog else 0,
                        estimated_minutes_override=prog.estimated_minutes_override if prog else None,
                        display_order=ch.display_order,
                    )
                )

            last_ts = last_studied_by_subject.get(subj.id)
            days_since: int | None = None
            if last_ts is not None:
                days_since = max(0, (today - _local_date(last_ts, prefs.timezone)).days)

            total_study_mins = session_seconds_by_subject.get(subj.id, 0) // 60
            engine_inputs.append(
                SubjectEngineInput(
                    subject_id=subj.id,
                    subject_name=subj.name,
                    priority_level=cfg.priority_level if cfg else 1,
                    self_estimated_difficulty=cfg.self_estimated_difficulty if cfg else 3,
                    total_chapters=len(active_chapters),
                    completed_chapters=completed_count,
                    total_study_minutes=total_study_mins,
                    days_since_last_studied=days_since,
                    pending_revision_count=pending_rev_by_subject.get(subj.id, 0),
                    chapters=ch_inputs,
                )
            )

        return engine_inputs, canonical_books, progress_map

    def _collect_due_revisions(
        self,
        profile: StudentProfile,
        prefs: StudentStudyPreference,
        canonical_books: dict[uuid.UUID, Book],
        progress_map: dict[uuid.UUID, StudentChapterProgress],
        *,
        start_date: date,
        end_date: date,
    ) -> list[DueRevisionInput]:
        study_days_set = set(_parse_study_days(prefs.study_days))
        subject_name_by_id = {
            link.subject_id: link.subject.name
            for link in profile.student_subjects
            if link.subject is not None
        }
        revisions: list[DueRevisionInput] = []
        for subject_id, book in canonical_books.items():
            for ch in book.chapters:
                if not ch.is_active:
                    continue
                prog = progress_map.get(ch.id)
                if not prog or prog.status != ChapterProgressStatus.COMPLETED or not prog.completed_at:
                    continue
                completed_day = _local_date(prog.completed_at, prefs.timezone)
                for rev_date in compute_revision_dates(completed_day, prefs.revision_frequency):
                    target_date = self._next_study_day_on_or_after(rev_date, study_days_set)
                    if start_date <= target_date <= end_date:
                        revisions.append(
                            DueRevisionInput(
                                scheduled_date=target_date,
                                subject_id=subject_id,
                                subject_name=subject_name_by_id.get(subject_id, "Subject"),
                                chapter_id=ch.id,
                                chapter_number=ch.chapter_number,
                                chapter_title=ch.title,
                                duration_minutes=min(30, prefs.preferred_session_minutes),
                            )
                        )
        return revisions

    def _next_study_day_on_or_after(self, start_d: date, study_days_set: set[str]) -> date:
        cur = start_d
        for _ in range(7):
            if WEEKDAY_INDEX_TO_KEY[cur.weekday()] in study_days_set:
                return cur
            cur += timedelta(days=1)
        return start_d

    # -------------------------------------------------------------------------
    # Serialization Helpers
    # -------------------------------------------------------------------------
    def _serialize_tasks(self, tasks: list[StudyPlanTask]) -> list[StudyPlanTaskResponse]:
        chapter_ids = [t.chapter_id for t in tasks if t.chapter_id is not None]
        mat_counts = self.repo.get_published_material_counts_by_chapter(chapter_ids)
        return [
            StudyPlanTaskResponse(
                id=t.id,
                study_plan_id=t.study_plan_id,
                subject_id=t.subject_id,
                subject_name=t.subject.name if t.subject else "Subject",
                chapter_id=t.chapter_id,
                chapter_title=t.chapter.title if t.chapter else None,
                chapter_number=t.chapter.chapter_number if t.chapter else None,
                book_id=t.chapter.book_id if t.chapter else None,
                related_materials_count=mat_counts.get(t.chapter_id, 0) if t.chapter_id else 0,
                task_title=t.task_title,
                task_description=t.task_description,
                task_type=t.task_type,
                scheduled_date=t.scheduled_date,
                start_time=t.start_time,
                end_time=t.end_time,
                estimated_duration_minutes=t.estimated_duration_minutes,
                actual_duration_minutes=t.actual_duration_minutes,
                priority_score=round(t.priority_score, 2),
                priority_reason=t.priority_reason,
                status=t.status,
                completed_at=t.completed_at,
                created_at=t.created_at,
                updated_at=t.updated_at,
            )
            for t in tasks
        ]

    def _serialize_plan_summary(self, plan: StudyPlan) -> StudyPlanSummaryResponse:
        total = len(plan.tasks)
        completed = sum(1 for t in plan.tasks if t.status == StudyTaskStatus.COMPLETED)
        return StudyPlanSummaryResponse(
            id=plan.id,
            title=plan.title,
            start_date=plan.start_date,
            end_date=plan.end_date,
            exam_date=plan.exam_date,
            daily_target_minutes=plan.daily_target_minutes,
            status=plan.status,
            total_tasks=total,
            completed_tasks=completed,
            feasibility_warning=plan.feasibility_warning,
            created_at=plan.created_at,
        )

    def _serialize_plan(
        self,
        plan: StudyPlan,
        profile: StudentProfile,
        prefs: StudentStudyPreference,
    ) -> StudyPlanResponse:
        today = _local_now(prefs.timezone).date()
        engine_inputs, _, _ = self._build_subject_engine_inputs(profile, prefs, today=today)
        days_until_exam = (plan.exam_date - today).days if plan.exam_date else None
        priorities = compute_subject_priorities(engine_inputs, days_until_exam=days_until_exam)
        sorted_tasks = sorted(
            plan.tasks,
            key=lambda t: (t.scheduled_date, t.start_time or time(23, 59), t.created_at),
        )
        return StudyPlanResponse(
            id=plan.id,
            student_id=plan.student_id,
            title=plan.title,
            start_date=plan.start_date,
            end_date=plan.end_date,
            exam_date=plan.exam_date,
            daily_target_minutes=plan.daily_target_minutes,
            preferred_session_minutes=plan.preferred_session_minutes,
            break_duration_minutes=plan.break_duration_minutes,
            generation_method=plan.generation_method,
            status=plan.status,
            feasibility_warning=plan.feasibility_warning,
            plan_summary=plan.plan_summary,
            total_tasks=len(sorted_tasks),
            completed_tasks=sum(1 for t in sorted_tasks if t.status == StudyTaskStatus.COMPLETED),
            priority_breakdown=[
                SubjectPriorityBreakdownResponse(
                    subject_id=p.subject_id,
                    subject_name=p.subject_name,
                    priority_score=p.priority_score,
                    weakness_score=p.weakness_score,
                    difficulty_score=p.difficulty_score,
                    urgency_score=p.urgency_score,
                    revision_score=p.revision_score,
                    is_initial_estimate=p.is_initial_estimate,
                    explanation=p.explanation,
                )
                for p in priorities
            ],
            tasks=self._serialize_tasks(sorted_tasks),
            created_at=plan.created_at,
            updated_at=plan.updated_at,
        )

    def _serialize_session(self, sess: StudySession) -> StudySessionResponse:
        return StudySessionResponse(
            id=sess.id,
            study_plan_task_id=sess.study_plan_task_id,
            task_title=sess.study_plan_task.task_title if sess.study_plan_task else None,
            subject_id=sess.subject_id,
            subject_name=sess.subject.name if sess.subject else "Subject",
            chapter_id=sess.chapter_id,
            chapter_title=sess.chapter.title if sess.chapter else None,
            chapter_number=sess.chapter.chapter_number if sess.chapter else None,
            started_at=_ensure_utc(sess.started_at),
            last_resumed_at=_ensure_utc(sess.last_resumed_at) if sess.last_resumed_at else None,
            paused_at=_ensure_utc(sess.paused_at) if sess.paused_at else None,
            ended_at=_ensure_utc(sess.ended_at) if sess.ended_at else None,
            elapsed_active_seconds=_session_elapsed_seconds(sess),
            duration_seconds=sess.duration_seconds,
            status=sess.status,
            notes=sess.notes,
            created_at=_ensure_utc(sess.created_at),
        )

    # -------------------------------------------------------------------------
    # Study Plan Operations
    # -------------------------------------------------------------------------
    def generate_study_plan(
        self, user: User, payload: StudyPlanGenerateRequest
    ) -> StudyPlanResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        today = _local_now(prefs.timezone).date()

        start_date = payload.start_date or today
        end_date = payload.end_date or (start_date + timedelta(days=payload.days_count - 1))
        if end_date < start_date:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Plan end date cannot be earlier than start date.",
            )

        exam_date = payload.exam_date if payload.exam_date is not None else prefs.exam_date
        daily_target = payload.daily_target_minutes or prefs.daily_target_minutes
        window_mins = time_to_minutes(prefs.preferred_end_time) - time_to_minutes(
            prefs.preferred_start_time
        )
        if daily_target > window_mins:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Daily target ({daily_target} min) exceeds your study window "
                    f"({window_mins} min). Adjust your Study Preferences first."
                ),
            )

        engine_inputs, canonical_books, progress_map = self._build_subject_engine_inputs(
            profile, prefs, today=today
        )
        if not engine_inputs:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No subjects are selected in your academic profile.",
            )

        # Preserve already-completed tasks in the date range so regeneration NEVER overwrites
        # completed student work or creates overlapping time blocks on those days.
        completed_existing = self.repo.list_completed_tasks_in_range(
            profile.id, start_date, end_date
        )
        preserved_blocks = [
            PreservedTaskBlock(
                scheduled_date=t.scheduled_date,
                start_time=t.start_time,
                end_time=t.end_time,
                duration_minutes=t.actual_duration_minutes or t.estimated_duration_minutes,
                task_type=t.task_type,
                chapter_id=t.chapter_id,
            )
            for t in completed_existing
        ]

        due_revisions = (
            self._collect_due_revisions(
                profile,
                prefs,
                canonical_books,
                progress_map,
                start_date=start_date,
                end_date=end_date,
            )
            if payload.include_revisions
            else []
        )

        result = generate_schedule(
            start_date=start_date,
            end_date=end_date,
            study_days=_parse_study_days(prefs.study_days),
            preferred_start_time=prefs.preferred_start_time,
            preferred_end_time=prefs.preferred_end_time,
            daily_target_minutes=daily_target,
            preferred_session_minutes=prefs.preferred_session_minutes,
            break_duration_minutes=prefs.break_duration_minutes,
            subjects=engine_inputs,
            exam_date=exam_date,
            due_revisions=due_revisions,
            preserved_tasks=preserved_blocks,
            today_date=today,
        )

        # Archive any previously active/paused plans while preserving their historical records
        for old_plan in self.repo.list_active_plans_for_archiving(profile.id):
            old_plan.status = StudyPlanStatus.ARCHIVED

        title = (
            payload.title.strip()
            if payload.title
            else f"Study Plan ({start_date.strftime('%b %d')} – {end_date.strftime('%b %d, %Y')})"
        )
        new_plan = StudyPlan(
            student_id=profile.id,
            title=title,
            start_date=start_date,
            end_date=end_date,
            exam_date=exam_date,
            daily_target_minutes=daily_target,
            preferred_session_minutes=prefs.preferred_session_minutes,
            break_duration_minutes=prefs.break_duration_minutes,
            generation_method="rule_based_v1",
            status=StudyPlanStatus.ACTIVE,
            feasibility_warning=result.feasibility_warning,
            plan_summary=result.plan_summary,
        )
        self.db.add(new_plan)
        self.db.flush()

        for draft in result.tasks:
            self.db.add(
                StudyPlanTask(
                    study_plan_id=new_plan.id,
                    student_id=profile.id,
                    subject_id=draft.subject_id,
                    chapter_id=draft.chapter_id,
                    task_title=draft.task_title,
                    task_description=draft.task_description,
                    task_type=draft.task_type,
                    scheduled_date=draft.scheduled_date,
                    start_time=draft.start_time,
                    end_time=draft.end_time,
                    estimated_duration_minutes=draft.estimated_duration_minutes,
                    actual_duration_minutes=0,
                    priority_score=draft.priority_score,
                    priority_reason=draft.priority_reason,
                    status=StudyTaskStatus.PENDING,
                )
            )

        self.db.flush()
        self._sync_daily_goal_for_date(profile, prefs, today)
        self.db.commit()

        saved_plan = self.repo.get_plan_by_id(profile.id, new_plan.id)
        assert saved_plan is not None
        return self._serialize_plan(saved_plan, profile, prefs)

    def get_active_plan(self, user: User) -> StudyPlanResponse | None:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        plan = self.repo.get_active_or_paused_plan(profile.id)
        if not plan:
            return None
        return self._serialize_plan(plan, profile, prefs)

    def list_plans(self, user: User) -> list[StudyPlanSummaryResponse]:
        profile = self._require_student_profile(user)
        plans = self.repo.list_plans(profile.id)
        return [self._serialize_plan_summary(plan) for plan in plans]

    def get_plan_by_id(self, user: User, plan_id: uuid.UUID) -> StudyPlanResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        plan = self.repo.get_plan_by_id(profile.id, plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Study plan not found."
            )
        return self._serialize_plan(plan, profile, prefs)

    def pause_plan(self, user: User, plan_id: uuid.UUID) -> StudyPlanResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        plan = self.repo.get_plan_by_id(profile.id, plan_id)
        if not plan:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study plan not found.")
        if plan.status != StudyPlanStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only an active study plan can be paused.",
            )
        plan.status = StudyPlanStatus.PAUSED
        self.db.commit()
        refreshed = self.repo.get_plan_by_id(profile.id, plan.id)
        assert refreshed is not None
        return self._serialize_plan(refreshed, profile, prefs)

    def resume_plan(self, user: User, plan_id: uuid.UUID) -> StudyPlanResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        plan = self.repo.get_plan_by_id(profile.id, plan_id)
        if not plan:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study plan not found.")
        if plan.status != StudyPlanStatus.PAUSED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only a paused study plan can be resumed.",
            )
        plan.status = StudyPlanStatus.ACTIVE
        self.db.commit()
        refreshed = self.repo.get_plan_by_id(profile.id, plan.id)
        assert refreshed is not None
        return self._serialize_plan(refreshed, profile, prefs)

    def regenerate_day(
        self, user: User, plan_id: uuid.UUID, payload: StudyPlanRegenerateDayRequest
    ) -> StudyPlanResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        plan = self.repo.get_plan_by_id(profile.id, plan_id)
        if not plan:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study plan not found.")
        if plan.status not in (StudyPlanStatus.ACTIVE, StudyPlanStatus.PAUSED):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot regenerate tasks on a completed or archived study plan.",
            )

        today = _local_now(prefs.timezone).date()
        target_date = payload.target_date or today

        # Keep completed & in_progress tasks untouched; remove only pending/skipped/rescheduled
        preserved_blocks: list[PreservedTaskBlock] = []
        for task in list(plan.tasks):
            if task.scheduled_date != target_date:
                continue
            if task.status in (StudyTaskStatus.COMPLETED, StudyTaskStatus.IN_PROGRESS):
                preserved_blocks.append(
                    PreservedTaskBlock(
                        scheduled_date=task.scheduled_date,
                        start_time=task.start_time,
                        end_time=task.end_time,
                        duration_minutes=task.actual_duration_minutes
                        or task.estimated_duration_minutes,
                        task_type=task.task_type,
                        chapter_id=task.chapter_id,
                    )
                )
            else:
                self.db.delete(task)
        self.db.flush()

        # Also include any completed tasks from archived plans on that date
        other_completed = self.repo.list_completed_tasks_in_range(
            profile.id, target_date, target_date
        )
        for t in other_completed:
            if t.study_plan_id != plan.id:
                preserved_blocks.append(
                    PreservedTaskBlock(
                        scheduled_date=t.scheduled_date,
                        start_time=t.start_time,
                        end_time=t.end_time,
                        duration_minutes=t.actual_duration_minutes or t.estimated_duration_minutes,
                        task_type=t.task_type,
                        chapter_id=t.chapter_id,
                    )
                )

        engine_inputs, canonical_books, progress_map = self._build_subject_engine_inputs(
            profile, prefs, today=today
        )
        due_revisions = self._collect_due_revisions(
            profile,
            prefs,
            canonical_books,
            progress_map,
            start_date=target_date,
            end_date=target_date,
        )
        # Ensure target_date is schedulable when explicitly regenerated by the student
        study_days = list(set(_parse_study_days(prefs.study_days)) | {WEEKDAY_INDEX_TO_KEY[target_date.weekday()]})
        result = generate_schedule(
            start_date=target_date,
            end_date=target_date,
            study_days=study_days,
            preferred_start_time=prefs.preferred_start_time,
            preferred_end_time=prefs.preferred_end_time,
            daily_target_minutes=plan.daily_target_minutes,
            preferred_session_minutes=plan.preferred_session_minutes,
            break_duration_minutes=plan.break_duration_minutes,
            subjects=engine_inputs,
            exam_date=plan.exam_date,
            due_revisions=due_revisions,
            preserved_tasks=preserved_blocks,
            today_date=today,
        )

        for draft in result.tasks:
            self.db.add(
                StudyPlanTask(
                    study_plan_id=plan.id,
                    student_id=profile.id,
                    subject_id=draft.subject_id,
                    chapter_id=draft.chapter_id,
                    task_title=draft.task_title,
                    task_description=draft.task_description,
                    task_type=draft.task_type,
                    scheduled_date=draft.scheduled_date,
                    start_time=draft.start_time,
                    end_time=draft.end_time,
                    estimated_duration_minutes=draft.estimated_duration_minutes,
                    actual_duration_minutes=0,
                    priority_score=draft.priority_score,
                    priority_reason=draft.priority_reason,
                    status=StudyTaskStatus.PENDING,
                )
            )

        self.db.flush()
        self._sync_daily_goal_for_date(profile, prefs, target_date)
        self.db.commit()

        refreshed = self.repo.get_plan_by_id(profile.id, plan.id)
        assert refreshed is not None
        return self._serialize_plan(refreshed, profile, prefs)

    # -------------------------------------------------------------------------
    # Study Task Operations
    # -------------------------------------------------------------------------
    def get_today_tasks(self, user: User) -> list[StudyPlanTaskResponse]:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        today = _local_now(prefs.timezone).date()
        active_plan = self.repo.get_active_or_paused_plan(profile.id)
        if not active_plan:
            return []
        tasks = [t for t in active_plan.tasks if t.scheduled_date == today]
        tasks.sort(key=lambda t: (t.start_time or time(23, 59), t.created_at))
        return self._serialize_tasks(tasks)

    def _assert_no_overlap(
        self,
        student_id: uuid.UUID,
        plan_id: uuid.UUID,
        scheduled_date: date,
        start_time: time | None,
        end_time: time | None,
        *,
        exclude_task_id: uuid.UUID | None = None,
    ) -> None:
        if start_time is None or end_time is None:
            return
        existing = self.repo.list_tasks_for_date(student_id, scheduled_date, plan_id=plan_id)
        for other in existing:
            if exclude_task_id is not None and other.id == exclude_task_id:
                continue
            if other.status == StudyTaskStatus.SKIPPED:
                continue
            if intervals_overlap(start_time, end_time, other.start_time, other.end_time):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"Time slot {start_time.strftime('%H:%M')}–{end_time.strftime('%H:%M')} "
                        f"overlaps with '{other.task_title}' "
                        f"({other.start_time.strftime('%H:%M')}–{other.end_time.strftime('%H:%M')})."
                    ),
                )

    def _find_next_free_slot(
        self,
        student_id: uuid.UUID,
        plan_id: uuid.UUID,
        prefs: StudentStudyPreference,
        target_date: date,
        duration_minutes: int,
        *,
        exclude_task_id: uuid.UUID | None = None,
    ) -> tuple[time, time]:
        existing = [
            t
            for t in self.repo.list_tasks_for_date(student_id, target_date, plan_id=plan_id)
            if t.status != StudyTaskStatus.SKIPPED
            and (exclude_task_id is None or t.id != exclude_task_id)
            and t.start_time is not None
            and t.end_time is not None
        ]
        busy = sorted(
            (time_to_minutes(t.start_time), time_to_minutes(t.end_time))  # type: ignore[arg-type]
            for t in existing
        )
        cursor = time_to_minutes(prefs.preferred_start_time)
        window_end = time_to_minutes(prefs.preferred_end_time)
        brk = prefs.break_duration_minutes

        for b_start, b_end in busy:
            if cursor + duration_minutes <= b_start:
                return minutes_to_time(cursor), minutes_to_time(cursor + duration_minutes)
            cursor = max(cursor, b_end + brk)

        if cursor + duration_minutes <= window_end:
            return minutes_to_time(cursor), minutes_to_time(cursor + duration_minutes)

        # If preferred window is full, place cleanly after the last busy block before 23:45
        fallback_start = min(cursor, 23 * 60 + 45 - duration_minutes)
        fallback_end = fallback_start + duration_minutes
        return minutes_to_time(fallback_start), minutes_to_time(fallback_end)

    def create_task(
        self, user: User, payload: StudyTaskCreateRequest
    ) -> StudyPlanTaskResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)

        selected_subject_ids = {s.subject_id for s in profile.student_subjects}
        if payload.subject_id not in selected_subject_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected subject does not belong to your academic profile.",
            )

        if payload.chapter_id is not None:
            chapter = self.db.get(Chapter, payload.chapter_id)
            if not chapter or not chapter.book or chapter.book.subject_id != payload.subject_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected chapter does not belong to the chosen subject.",
                )

        plan = self.repo.get_active_plan(profile.id)
        if not plan:
            plan = StudyPlan(
                student_id=profile.id,
                title="Custom Weekly Study Plan",
                start_date=payload.scheduled_date,
                end_date=payload.scheduled_date + timedelta(days=6),
                exam_date=prefs.exam_date,
                daily_target_minutes=prefs.daily_target_minutes,
                preferred_session_minutes=prefs.preferred_session_minutes,
                break_duration_minutes=prefs.break_duration_minutes,
                generation_method="custom_student_schedule",
                status=StudyPlanStatus.ACTIVE,
                plan_summary="Student-created weekly timetable tasks.",
            )
            self.db.add(plan)
            self.db.flush()
        else:
            if payload.scheduled_date < plan.start_date:
                plan.start_date = payload.scheduled_date
            if payload.scheduled_date > plan.end_date:
                plan.end_date = payload.scheduled_date

        duration_mins = payload.estimated_duration_minutes or prefs.preferred_session_minutes
        start_t = payload.start_time
        end_t = payload.end_time
        if start_t is not None and end_t is not None:
            diff = time_to_minutes(end_t) - time_to_minutes(start_t)
            if diff <= 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="End time must be later than start time.",
                )
            duration_mins = diff
        elif start_t is not None:
            end_t = minutes_to_time(min(23 * 60 + 55, time_to_minutes(start_t) + duration_mins))
        else:
            start_t, end_t = self._find_next_available_slot(
                profile.id, plan.id, payload.scheduled_date, duration_mins, prefs
            )

        self._assert_no_overlap(
            profile.id,
            plan.id,
            payload.scheduled_date,
            start_t,
            end_t,
        )

        task = StudyPlanTask(
            study_plan_id=plan.id,
            student_id=profile.id,
            subject_id=payload.subject_id,
            chapter_id=payload.chapter_id,
            task_title=payload.task_title.strip(),
            task_description=payload.task_description.strip()
            if payload.task_description
            else None,
            task_type=payload.task_type,
            scheduled_date=payload.scheduled_date,
            start_time=start_t,
            end_time=end_t,
            estimated_duration_minutes=duration_mins,
            actual_duration_minutes=0,
            priority_score=50.0,
            priority_reason="Added manually by student.",
            status=StudyTaskStatus.PENDING,
        )
        self.db.add(task)
        self.db.flush()
        self._sync_daily_goal_for_date(profile, prefs, payload.scheduled_date)
        self.db.commit()

        refreshed = self.repo.get_task_by_id(profile.id, task.id)
        assert refreshed is not None
        return self._serialize_tasks([refreshed])[0]

    def delete_task(self, user: User, task_id: uuid.UUID) -> None:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        task = self.repo.get_task_by_id(profile.id, task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study task not found.")

        task_date = task.scheduled_date
        target_id = task.id
        self.db.execute(sa_delete(StudyPlanTask).where(StudyPlanTask.id == target_id))
        self.db.flush()
        self.db.expire_all()
        # Re-fetch lightweight references for daily goal sync
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        self._sync_daily_goal_for_date(profile, prefs, task_date)
        self.db.commit()

    def update_task(
        self, user: User, task_id: uuid.UUID, payload: StudyTaskUpdateRequest
    ) -> StudyPlanTaskResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        task = self.repo.get_task_by_id(profile.id, task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study task not found.")

        new_date = payload.scheduled_date or task.scheduled_date
        new_duration = payload.estimated_duration_minutes or task.estimated_duration_minutes
        new_start = payload.start_time if payload.start_time is not None else task.start_time
        new_end = payload.end_time if payload.end_time is not None else task.end_time
        if payload.start_time is not None and payload.end_time is None:
            new_end = minutes_to_time(time_to_minutes(payload.start_time) + new_duration)

        if new_start is not None and new_end is not None:
            if time_to_minutes(new_end) <= time_to_minutes(new_start):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="End time must be later than start time.",
                )
            self._assert_no_overlap(
                profile.id,
                task.study_plan_id,
                new_date,
                new_start,
                new_end,
                exclude_task_id=task.id,
            )

        old_date = task.scheduled_date
        if payload.task_title is not None:
            task.task_title = payload.task_title.strip()
        if payload.task_description is not None:
            task.task_description = payload.task_description
        task.scheduled_date = new_date
        task.start_time = new_start
        task.end_time = new_end
        task.estimated_duration_minutes = new_duration
        if payload.status is not None:
            task.status = payload.status
            if payload.status == StudyTaskStatus.COMPLETED and task.completed_at is None:
                task.completed_at = utc_now()

        self.db.flush()
        self._sync_daily_goal_for_date(profile, prefs, old_date)
        if new_date != old_date:
            self._sync_daily_goal_for_date(profile, prefs, new_date)
        self.db.commit()

        refreshed = self.repo.get_task_by_id(profile.id, task.id)
        assert refreshed is not None
        return self._serialize_tasks([refreshed])[0]

    def complete_task(
        self, user: User, task_id: uuid.UUID, payload: StudyTaskCompleteRequest
    ) -> StudyPlanTaskResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        task = self.repo.get_task_by_id(profile.id, task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study task not found.")

        task.status = StudyTaskStatus.COMPLETED
        task.completed_at = utc_now()
        if payload.actual_duration_minutes is not None:
            task.actual_duration_minutes = max(
                task.actual_duration_minutes, payload.actual_duration_minutes
            )

        self.db.flush()
        self._sync_daily_goal_for_date(profile, prefs, task.scheduled_date)
        self.db.commit()

        refreshed = self.repo.get_task_by_id(profile.id, task.id)
        assert refreshed is not None
        return self._serialize_tasks([refreshed])[0]

    def skip_task(self, user: User, task_id: uuid.UUID) -> StudyPlanTaskResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        task = self.repo.get_task_by_id(profile.id, task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study task not found.")
        if task.status == StudyTaskStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Completed tasks cannot be marked as skipped.",
            )
        task.status = StudyTaskStatus.SKIPPED
        self.db.flush()
        self._sync_daily_goal_for_date(profile, prefs, task.scheduled_date)
        self.db.commit()

        refreshed = self.repo.get_task_by_id(profile.id, task.id)
        assert refreshed is not None
        return self._serialize_tasks([refreshed])[0]

    def reschedule_task(
        self, user: User, task_id: uuid.UUID, payload: StudyTaskRescheduleRequest
    ) -> StudyPlanTaskResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        task = self.repo.get_task_by_id(profile.id, task_id)
        if not task:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Study task not found.")
        if task.status == StudyTaskStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Completed tasks cannot be rescheduled.",
            )

        duration = payload.estimated_duration_minutes or task.estimated_duration_minutes
        if payload.start_time is not None:
            new_start = payload.start_time
            new_end = payload.end_time or minutes_to_time(time_to_minutes(new_start) + duration)
            if time_to_minutes(new_end) <= time_to_minutes(new_start):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="End time must be later than start time.",
                )
            self._assert_no_overlap(
                profile.id,
                task.study_plan_id,
                payload.scheduled_date,
                new_start,
                new_end,
                exclude_task_id=task.id,
            )
        else:
            new_start, new_end = self._find_next_free_slot(
                profile.id,
                task.study_plan_id,
                prefs,
                payload.scheduled_date,
                duration,
                exclude_task_id=task.id,
            )

        old_date = task.scheduled_date
        task.scheduled_date = payload.scheduled_date
        task.start_time = new_start
        task.end_time = new_end
        task.estimated_duration_minutes = duration
        task.status = StudyTaskStatus.RESCHEDULED

        self.db.flush()
        self._sync_daily_goal_for_date(profile, prefs, old_date)
        if payload.scheduled_date != old_date:
            self._sync_daily_goal_for_date(profile, prefs, payload.scheduled_date)
        self.db.commit()

        refreshed = self.repo.get_task_by_id(profile.id, task.id)
        assert refreshed is not None
        return self._serialize_tasks([refreshed])[0]

    # -------------------------------------------------------------------------
    # Study Session Timer Operations
    # -------------------------------------------------------------------------
    def start_session(
        self, user: User, payload: StudySessionStartRequest
    ) -> StudySessionResponse:
        profile = self._require_student_profile(user)
        existing_active = self.repo.get_active_session(profile.id)
        if existing_active is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You already have an active or paused study session. Finish it before starting another.",
            )

        selected_ids = set(self._selected_subject_ids(profile))
        task: StudyPlanTask | None = None
        subject_id = payload.subject_id
        chapter_id = payload.chapter_id

        if payload.study_plan_task_id is not None:
            task = self.repo.get_task_by_id(profile.id, payload.study_plan_task_id)
            if not task:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Study task not found."
                )
            subject_id = task.subject_id
            chapter_id = chapter_id or task.chapter_id

        if subject_id is None or subject_id not in selected_ids:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Selected subject must belong to your academic profile.",
            )

        if chapter_id is not None:
            chapter = self.repo.get_chapter_with_book(chapter_id)
            if (
                not chapter
                or not chapter.is_active
                or chapter.book.status != ContentStatus.PUBLISHED
                or chapter.book.subject_id != subject_id
                or chapter.book.board_id != profile.board_id
                or chapter.book.class_id != profile.class_id
            ):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Selected chapter is not a published chapter for your academic profile and subject.",
                )

        now = utc_now()
        session = StudySession(
            student_id=profile.id,
            study_plan_task_id=task.id if task else None,
            subject_id=subject_id,
            chapter_id=chapter_id,
            started_at=now,
            last_resumed_at=now,
            paused_at=None,
            accumulated_active_seconds=0,
            ended_at=None,
            duration_seconds=0,
            status=StudySessionStatus.ACTIVE,
            notes=payload.notes,
        )
        self.db.add(session)

        if task is not None and task.status in (
            StudyTaskStatus.PENDING,
            StudyTaskStatus.RESCHEDULED,
        ):
            task.status = StudyTaskStatus.IN_PROGRESS

        self.db.commit()
        saved = self.repo.get_session_by_id(profile.id, session.id)
        assert saved is not None
        return self._serialize_session(saved)

    def get_active_session(self, user: User) -> StudySessionResponse | None:
        profile = self._require_student_profile(user)
        sess = self.repo.get_active_session(profile.id)
        if not sess:
            return None
        return self._serialize_session(sess)

    def pause_session(self, user: User, session_id: uuid.UUID) -> StudySessionResponse:
        profile = self._require_student_profile(user)
        sess = self.repo.get_session_by_id(profile.id, session_id)
        if not sess:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Study session not found."
            )
        if sess.status != StudySessionStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only an active study session can be paused.",
            )
        now = utc_now()
        ref = _ensure_utc(sess.last_resumed_at or sess.started_at)
        delta = max(0, int((now - ref).total_seconds()))
        sess.accumulated_active_seconds = max(0, sess.accumulated_active_seconds) + delta
        sess.paused_at = now
        sess.last_resumed_at = None
        sess.status = StudySessionStatus.PAUSED
        self.db.commit()

        refreshed = self.repo.get_session_by_id(profile.id, sess.id)
        assert refreshed is not None
        return self._serialize_session(refreshed)

    def resume_session(self, user: User, session_id: uuid.UUID) -> StudySessionResponse:
        profile = self._require_student_profile(user)
        sess = self.repo.get_session_by_id(profile.id, session_id)
        if not sess:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Study session not found."
            )
        if sess.status != StudySessionStatus.PAUSED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only a paused study session can be resumed.",
            )
        now = utc_now()
        sess.last_resumed_at = now
        sess.paused_at = None
        sess.status = StudySessionStatus.ACTIVE
        self.db.commit()

        refreshed = self.repo.get_session_by_id(profile.id, sess.id)
        assert refreshed is not None
        return self._serialize_session(refreshed)

    def finish_session(
        self, user: User, session_id: uuid.UUID, payload: StudySessionFinishRequest
    ) -> StudySessionResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        sess = self.repo.get_session_by_id(profile.id, session_id)
        if not sess:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Study session not found."
            )
        if sess.status in (StudySessionStatus.COMPLETED, StudySessionStatus.INTERRUPTED):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This study session is already finished.",
            )

        now = utc_now()
        total_active_seconds = _session_elapsed_seconds(sess, now=now)
        sess.accumulated_active_seconds = total_active_seconds
        sess.duration_seconds = total_active_seconds
        sess.ended_at = now
        sess.last_resumed_at = None
        sess.paused_at = None
        sess.status = (
            StudySessionStatus.INTERRUPTED
            if payload.interrupted
            else StudySessionStatus.COMPLETED
        )
        if payload.notes is not None:
            sess.notes = payload.notes

        session_minutes = (
            max(1, math.ceil(total_active_seconds / 60)) if total_active_seconds >= 30 else 0
        )

        # Update linked task actual time (and mark complete only if student requested)
        if sess.study_plan_task is not None:
            sess.study_plan_task.actual_duration_minutes += session_minutes
            if payload.mark_task_completed:
                sess.study_plan_task.status = StudyTaskStatus.COMPLETED
                sess.study_plan_task.completed_at = now

        # Update chapter time without EVER auto-completing the chapter from timer alone
        if sess.chapter_id is not None:
            prog = self.repo.get_chapter_progress(profile.id, sess.chapter_id)
            if prog is None:
                prog = StudentChapterProgress(
                    student_id=profile.id,
                    chapter_id=sess.chapter_id,
                    status=ChapterProgressStatus.IN_PROGRESS,
                    completion_percentage=10 if session_minutes > 0 else 0,
                    total_study_minutes=session_minutes,
                    completed_manually=False,
                    last_studied_at=now,
                )
                self.db.add(prog)
            else:
                prog.total_study_minutes += session_minutes
                prog.last_studied_at = now
                if prog.status == ChapterProgressStatus.NOT_STARTED:
                    prog.status = ChapterProgressStatus.IN_PROGRESS
                    if prog.completion_percentage == 0 and session_minutes > 0:
                        prog.completion_percentage = 10

        self.db.flush()
        session_local_date = _local_date(sess.started_at, prefs.timezone)
        self._sync_daily_goal_for_date(profile, prefs, session_local_date)
        if sess.study_plan_task is not None and sess.study_plan_task.scheduled_date != session_local_date:
            self._sync_daily_goal_for_date(profile, prefs, sess.study_plan_task.scheduled_date)

        # Phase 6: Award study session points, update streak & evaluate achievements transactionally
        if sess.status == StudySessionStatus.COMPLETED:
            from app.services.gamification_service import GamificationService

            gamif = GamificationService(self.db)
            gamif.award_points(
                student_id=profile.id,
                rule_activity_type="study_session_complete",
                source_type="study_session",
                source_id=str(sess.id),
                idempotency_key=f"study_session:{sess.id}",
                description=f"Completed {session_minutes}m focused study session",
            )
            gamif.record_learning_event(
                student_id=profile.id,
                activity_type="study_session",
                source_id=str(sess.id),
                occurred_at=now,
                metadata={"duration_seconds": total_active_seconds},
            )
            gamif.evaluate_achievements(profile.id)

        self.db.commit()

        refreshed = self.repo.get_session_by_id(profile.id, sess.id)
        assert refreshed is not None
        return self._serialize_session(refreshed)

    def list_sessions(self, user: User, limit: int = 50) -> list[StudySessionResponse]:
        profile = self._require_student_profile(user)
        sessions = self.repo.list_sessions(profile.id, limit=limit)
        return [self._serialize_session(sess) for sess in sessions]

    # -------------------------------------------------------------------------
    # Daily Goals & Streaks
    # -------------------------------------------------------------------------
    def _recompute_daily_goal_status(self, goal: StudentDailyGoal, today: date) -> None:
        if goal.completed_minutes >= goal.target_minutes and goal.target_minutes > 0:
            goal.status = DailyGoalStatus.ACHIEVED
        elif goal.completed_minutes > 0 or goal.completed_tasks > 0:
            goal.status = (
                DailyGoalStatus.MISSED
                if goal.goal_date < today
                else DailyGoalStatus.IN_PROGRESS
            )
        else:
            goal.status = (
                DailyGoalStatus.MISSED
                if goal.goal_date < today
                else DailyGoalStatus.NOT_STARTED
            )

    def _sync_daily_goal_for_date(
        self, profile: StudentProfile, prefs: StudentStudyPreference, target_date: date
    ) -> StudentDailyGoal:
        today = _local_now(prefs.timezone).date()
        goal = self.repo.get_daily_goal(profile.id, target_date)
        if goal is None:
            goal = StudentDailyGoal(
                student_id=profile.id,
                goal_date=target_date,
                target_minutes=prefs.daily_target_minutes,
                completed_minutes=0,
                target_tasks=0,
                completed_tasks=0,
                status=DailyGoalStatus.NOT_STARTED,
            )
            self.db.add(goal)

        # Calculate actual completed minutes on target_date from finished study sessions
        finished_sessions = self.repo.list_finished_sessions(profile.id)
        total_seconds = sum(
            max(0, s.duration_seconds)
            for s in finished_sessions
            if _local_date(s.started_at, prefs.timezone) == target_date
        )
        completed_minutes = (
            max(1, round(total_seconds / 60)) if total_seconds >= 30 else 0
        )

        # Calculate tasks for target_date from active/paused plan (plus any completed tasks that day)
        active_plan = self.repo.get_active_or_paused_plan(profile.id)
        day_tasks = (
            [t for t in active_plan.tasks if t.scheduled_date == target_date]
            if active_plan
            else []
        )
        non_skipped = [t for t in day_tasks if t.status != StudyTaskStatus.SKIPPED]
        completed_tasks_count = sum(
            1 for t in day_tasks if t.status == StudyTaskStatus.COMPLETED
        )

        goal.completed_minutes = completed_minutes
        goal.target_tasks = len(non_skipped)
        goal.completed_tasks = completed_tasks_count
        self._recompute_daily_goal_status(goal, today)
        self.db.flush()
        return goal

    def _serialize_daily_goal(self, goal: StudentDailyGoal) -> DailyGoalResponse:
        remaining_minutes = max(0, goal.target_minutes - goal.completed_minutes)
        remaining_tasks = max(0, goal.target_tasks - goal.completed_tasks)
        pct = (
            min(100, round((goal.completed_minutes / goal.target_minutes) * 100))
            if goal.target_minutes > 0
            else 0
        )
        return DailyGoalResponse(
            id=goal.id,
            goal_date=goal.goal_date,
            target_minutes=goal.target_minutes,
            completed_minutes=goal.completed_minutes,
            remaining_minutes=remaining_minutes,
            target_tasks=goal.target_tasks,
            completed_tasks=goal.completed_tasks,
            remaining_tasks=remaining_tasks,
            completion_percentage=pct,
            status=goal.status,
        )

    def get_today_goal(self, user: User) -> DailyGoalResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        today = _local_now(prefs.timezone).date()
        goal = self._sync_daily_goal_for_date(profile, prefs, today)
        self.db.commit()
        return self._serialize_daily_goal(goal)

    def update_today_goal(
        self, user: User, payload: DailyGoalUpdateRequest
    ) -> DailyGoalResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        today = _local_now(prefs.timezone).date()
        goal = self._sync_daily_goal_for_date(profile, prefs, today)
        goal.target_minutes = payload.target_minutes
        self._recompute_daily_goal_status(goal, today)
        self.db.commit()
        return self._serialize_daily_goal(goal)

    def get_daily_goal_history(self, user: User, days: int = 30) -> list[DailyGoalResponse]:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        today = _local_now(prefs.timezone).date()
        self._sync_daily_goal_for_date(profile, prefs, today)
        self.db.commit()
        goals = self.repo.list_daily_goals(profile.id, days=days, up_to=today)
        return [self._serialize_daily_goal(g) for g in goals]

    def compute_streak(
        self, profile: StudentProfile, prefs: StudentStudyPreference
    ) -> StreakSummaryResponse:
        today = _local_now(prefs.timezone).date()
        threshold_mins = max(1, prefs.min_streak_minutes)
        finished = self.repo.list_finished_sessions(profile.id)

        seconds_by_day: dict[date, int] = {}
        for sess in finished:
            day = _local_date(sess.started_at, prefs.timezone)
            if day > today:
                continue
            seconds_by_day[day] = seconds_by_day.get(day, 0) + max(0, sess.duration_seconds)

        qualifying_days = sorted(
            d for d, secs in seconds_by_day.items() if (secs / 60.0) >= threshold_mins
        )
        qualifying_set = set(qualifying_days)
        studied_today = today in qualifying_set

        # Current streak: consecutive qualifying days ending today, or ending yesterday
        # if student hasn't yet finished today's session.
        current_streak = 0
        cursor = today if studied_today else (today - timedelta(days=1))
        while cursor in qualifying_set:
            current_streak += 1
            cursor -= timedelta(days=1)

        longest_streak = 0
        run = 0
        prev_day: date | None = None
        for d in qualifying_days:
            if prev_day is not None and (d - prev_day).days == 1:
                run += 1
            else:
                run = 1
            if run > longest_streak:
                longest_streak = run
            prev_day = d

        return StreakSummaryResponse(
            current_streak=current_streak,
            longest_streak=longest_streak,
            total_active_days=len(qualifying_days),
            qualifying_threshold_minutes=threshold_mins,
            timezone=prefs.timezone,
            studied_today=studied_today,
        )

    def get_streaks(self, user: User) -> StreakSummaryResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        return self.compute_streak(profile, prefs)

    # -------------------------------------------------------------------------
    # Subject & Chapter Progress
    # -------------------------------------------------------------------------
    def _compute_subject_progress_list(
        self, profile: StudentProfile, prefs: StudentStudyPreference
    ) -> list[SubjectProgressResponse]:
        today = _local_now(prefs.timezone).date()
        selected_links = [link for link in profile.student_subjects if link.subject is not None]
        subject_ids = [link.subject_id for link in selected_links]
        canonical_books = self.repo.get_canonical_books_for_profile(profile, subject_ids)

        all_chapter_ids: list[uuid.UUID] = []
        for book in canonical_books.values():
            for ch in book.chapters:
                if ch.is_active:
                    all_chapter_ids.append(ch.id)

        progress_map = self.repo.get_chapter_progress_map(profile.id, all_chapter_ids)
        finished = self.repo.list_finished_sessions(profile.id)

        seconds_by_subject: dict[uuid.UUID, int] = {}
        last_studied_by_subject: dict[uuid.UUID, datetime] = {}
        for sess in finished:
            seconds_by_subject[sess.subject_id] = (
                seconds_by_subject.get(sess.subject_id, 0) + max(0, sess.duration_seconds)
            )
            ts = _ensure_utc(sess.ended_at or sess.started_at)
            prev = last_studied_by_subject.get(sess.subject_id)
            if prev is None or ts > prev:
                last_studied_by_subject[sess.subject_id] = ts

        priority_cfg = {ps.subject_id: ps for ps in prefs.priority_subjects}

        items: list[SubjectProgressResponse] = []
        for link in selected_links:
            subj = link.subject
            book = canonical_books.get(subj.id)
            active_chapters = (
                [ch for ch in book.chapters if ch.is_active] if book else []
            )
            total_ch = len(active_chapters)
            completed_ch = 0
            in_prog_ch = 0
            latest_ts = last_studied_by_subject.get(subj.id)

            for ch in active_chapters:
                prog = progress_map.get(ch.id)
                if not prog:
                    continue
                if prog.status == ChapterProgressStatus.COMPLETED:
                    completed_ch += 1
                elif prog.status == ChapterProgressStatus.IN_PROGRESS:
                    in_prog_ch += 1
                if prog.last_studied_at:
                    ch_ts = _ensure_utc(prog.last_studied_at)
                    if latest_ts is None or ch_ts > latest_ts:
                        latest_ts = ch_ts

            pending_ch = max(0, total_ch - completed_ch - in_prog_ch)
            pct = round((completed_ch / total_ch) * 100.0, 1) if total_ch > 0 else 0.0
            total_mins = seconds_by_subject.get(subj.id, 0) // 60

            # Transparent rule-based attention flags (activity & syllabus progress — NOT quiz mastery)
            reasons: list[str] = []
            cfg = priority_cfg.get(subj.id)
            if cfg and cfg.priority_level >= 3 and pct < 50.0:
                reasons.append("marked high priority in preferences")
            if total_mins == 0 and total_ch > 0:
                reasons.append("no study sessions recorded yet")
            elif latest_ts is not None:
                days_gap = (today - _local_date(latest_ts, prefs.timezone)).days
                if days_gap >= 7 and pct < 100.0:
                    reasons.append(f"not studied in {days_gap} days")
            if total_ch > 0 and pct < 25.0 and total_mins > 0:
                reasons.append(f"only {completed_ch}/{total_ch} chapters completed")

            items.append(
                SubjectProgressResponse(
                    subject_id=subj.id,
                    subject_name=subj.name,
                    subject_code=subj.code,
                    canonical_book_id=book.id if book else None,
                    canonical_book_title=book.title if book else None,
                    total_chapters=total_ch,
                    completed_chapters=completed_ch,
                    in_progress_chapters=in_prog_ch,
                    pending_chapters=pending_ch,
                    completion_percentage=pct,
                    total_study_minutes=total_mins,
                    last_studied_at=latest_ts,
                    needs_attention=len(reasons) > 0,
                    attention_reason="; ".join(reasons).capitalize() + "." if reasons else None,
                )
            )

        items.sort(key=lambda i: (not i.needs_attention, i.completion_percentage, i.subject_name.lower()))
        return items

    def get_subject_progress(self, user: User) -> list[SubjectProgressResponse]:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        return self._compute_subject_progress_list(profile, prefs)

    def get_chapter_progress_list(
        self, user: User, *, subject_id: uuid.UUID | None = None
    ) -> list[ChapterProgressResponse]:
        profile = self._require_student_profile(user)
        selected_ids = self._selected_subject_ids(profile)
        if subject_id is not None:
            if subject_id not in selected_ids:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Subject is not part of your selected academic subjects.",
                )
            target_subject_ids = [subject_id]
        else:
            target_subject_ids = selected_ids

        canonical_books = self.repo.get_canonical_books_for_profile(profile, target_subject_ids)
        subject_name_by_id = {
            link.subject_id: link.subject.name
            for link in profile.student_subjects
            if link.subject is not None
        }

        all_chapter_ids: list[uuid.UUID] = []
        for book in canonical_books.values():
            for ch in book.chapters:
                if ch.is_active:
                    all_chapter_ids.append(ch.id)

        progress_map = self.repo.get_chapter_progress_map(profile.id, all_chapter_ids)
        rows: list[ChapterProgressResponse] = []
        for sid in target_subject_ids:
            book = canonical_books.get(sid)
            if not book:
                continue
            active_chapters = sorted(
                [ch for ch in book.chapters if ch.is_active],
                key=lambda c: (c.display_order, c.chapter_number),
            )
            for ch in active_chapters:
                prog = progress_map.get(ch.id)
                rows.append(
                    ChapterProgressResponse(
                        chapter_id=ch.id,
                        book_id=book.id,
                        book_title=book.title,
                        subject_id=sid,
                        subject_name=subject_name_by_id.get(sid, "Subject"),
                        chapter_number=ch.chapter_number,
                        chapter_title=ch.title,
                        start_page=ch.start_page,
                        end_page=ch.end_page,
                        status=prog.status if prog else ChapterProgressStatus.NOT_STARTED,
                        completion_percentage=prog.completion_percentage if prog else 0,
                        total_study_minutes=prog.total_study_minutes if prog else 0,
                        completed_manually=prog.completed_manually if prog else False,
                        estimated_minutes_override=prog.estimated_minutes_override if prog else None,
                        last_studied_at=_ensure_utc(prog.last_studied_at)
                        if (prog and prog.last_studied_at)
                        else None,
                        completed_at=_ensure_utc(prog.completed_at)
                        if (prog and prog.completed_at)
                        else None,
                    )
                )
        return rows

    def _validate_student_chapter(self, profile: StudentProfile, chapter_id: uuid.UUID) -> Chapter:
        chapter = self.repo.get_chapter_with_book(chapter_id)
        selected_ids = set(self._selected_subject_ids(profile))
        if (
            not chapter
            or not chapter.is_active
            or chapter.book.status != ContentStatus.PUBLISHED
            or chapter.book.board_id != profile.board_id
            or chapter.book.class_id != profile.class_id
            or chapter.book.subject_id not in selected_ids
        ):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Chapter not found in your published syllabus.",
            )
        return chapter

    def _schedule_revisions_for_completed_chapter(
        self,
        profile: StudentProfile,
        prefs: StudentStudyPreference,
        chapter: Chapter,
        completed_date: date,
    ) -> list[StudyPlanTask]:
        active_plan = self.repo.get_active_or_paused_plan(profile.id)
        if not active_plan:
            return []

        study_days_set = set(_parse_study_days(prefs.study_days))
        rev_dates = compute_revision_dates(completed_date, prefs.revision_frequency)
        duration = min(30, prefs.preferred_session_minutes)
        created: list[StudyPlanTask] = []

        for raw_date in rev_dates:
            target_date = self._next_study_day_on_or_after(raw_date, study_days_set)
            if self.repo.has_revision_task(
                profile.id, chapter.id, target_date, plan_id=active_plan.id
            ):
                continue
            start_t, end_t = self._find_next_free_slot(
                profile.id, active_plan.id, prefs, target_date, duration
            )
            rev_task = StudyPlanTask(
                study_plan_id=active_plan.id,
                student_id=profile.id,
                subject_id=chapter.book.subject_id,
                chapter_id=chapter.id,
                task_title=f"Revise Ch. {chapter.chapter_number}: {chapter.title}",
                task_description=(
                    f"Spaced revision ({prefs.revision_frequency.value.replace('_', ' ')}) "
                    f"triggered after completing Chapter {chapter.chapter_number}."
                ),
                task_type=StudyTaskType.REVISION,
                scheduled_date=target_date,
                start_time=start_t,
                end_time=end_t,
                estimated_duration_minutes=duration,
                actual_duration_minutes=0,
                priority_score=75.0,
                priority_reason=(
                    f"Scheduled spaced revision after completing {chapter.book.subject.name} "
                    f"Chapter {chapter.chapter_number}."
                ),
                status=StudyTaskStatus.PENDING,
            )
            self.db.add(rev_task)
            self.db.flush()
            created.append(rev_task)

        return created

    def update_chapter_progress(
        self,
        user: User,
        chapter_id: uuid.UUID,
        payload: ChapterProgressUpdateRequest,
    ) -> ChapterProgressResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        chapter = self._validate_student_chapter(profile, chapter_id)
        prog = self.repo.get_chapter_progress(profile.id, chapter_id)
        now = utc_now()

        if prog is None:
            prog = StudentChapterProgress(
                student_id=profile.id,
                chapter_id=chapter_id,
                status=ChapterProgressStatus.NOT_STARTED,
                completion_percentage=0,
                total_study_minutes=0,
                completed_manually=False,
            )
            self.db.add(prog)

        if payload.clear_estimated_override:
            prog.estimated_minutes_override = None
        elif payload.estimated_minutes_override is not None:
            prog.estimated_minutes_override = payload.estimated_minutes_override

        if payload.completion_percentage is not None:
            prog.completion_percentage = payload.completion_percentage
            if payload.status is None:
                if payload.completion_percentage == 100:
                    prog.status = ChapterProgressStatus.COMPLETED
                    prog.completed_manually = True
                    prog.completed_at = prog.completed_at or now
                elif payload.completion_percentage > 0:
                    prog.status = ChapterProgressStatus.IN_PROGRESS
                    prog.completed_manually = False
                    prog.completed_at = None
                else:
                    prog.status = ChapterProgressStatus.NOT_STARTED
                    prog.completed_manually = False
                    prog.completed_at = None

        if payload.status is not None:
            prog.status = payload.status
            if payload.status == ChapterProgressStatus.COMPLETED:
                prog.completion_percentage = 100
                prog.completed_manually = True
                prog.completed_at = prog.completed_at or now
            elif payload.status == ChapterProgressStatus.NOT_STARTED:
                prog.completion_percentage = 0
                prog.completed_manually = False
                prog.completed_at = None
            else:
                prog.completed_manually = False
                prog.completed_at = None
                if prog.completion_percentage == 0 or prog.completion_percentage == 100:
                    prog.completion_percentage = 50

        self.db.flush()
        if prog.status == ChapterProgressStatus.COMPLETED:
            self._schedule_revisions_for_completed_chapter(
                profile, prefs, chapter, _local_now(prefs.timezone).date()
            )
        self.db.commit()

        return ChapterProgressResponse(
            chapter_id=chapter.id,
            book_id=chapter.book_id,
            book_title=chapter.book.title,
            subject_id=chapter.book.subject_id,
            subject_name=chapter.book.subject.name,
            chapter_number=chapter.chapter_number,
            chapter_title=chapter.title,
            start_page=chapter.start_page,
            end_page=chapter.end_page,
            status=prog.status,
            completion_percentage=prog.completion_percentage,
            total_study_minutes=prog.total_study_minutes,
            completed_manually=prog.completed_manually,
            estimated_minutes_override=prog.estimated_minutes_override,
            last_studied_at=_ensure_utc(prog.last_studied_at) if prog.last_studied_at else None,
            completed_at=_ensure_utc(prog.completed_at) if prog.completed_at else None,
        )

    def complete_chapter(
        self, user: User, chapter_id: uuid.UUID, payload: ChapterCompleteRequest
    ) -> ChapterProgressResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        chapter = self._validate_student_chapter(profile, chapter_id)
        prog = self.repo.get_chapter_progress(profile.id, chapter_id)
        now = utc_now()

        if prog is None:
            prog = StudentChapterProgress(
                student_id=profile.id,
                chapter_id=chapter_id,
                status=ChapterProgressStatus.COMPLETED,
                completion_percentage=100,
                total_study_minutes=0,
                completed_manually=True,
                completed_at=now,
            )
            self.db.add(prog)
        else:
            prog.status = ChapterProgressStatus.COMPLETED
            prog.completion_percentage = 100
            prog.completed_manually = True
            prog.completed_at = prog.completed_at or now

        self.db.flush()
        if payload.schedule_revisions:
            self._schedule_revisions_for_completed_chapter(
                profile, prefs, chapter, _local_now(prefs.timezone).date()
            )
        self.db.commit()

        return ChapterProgressResponse(
            chapter_id=chapter.id,
            book_id=chapter.book_id,
            book_title=chapter.book.title,
            subject_id=chapter.book.subject_id,
            subject_name=chapter.book.subject.name,
            chapter_number=chapter.chapter_number,
            chapter_title=chapter.title,
            start_page=chapter.start_page,
            end_page=chapter.end_page,
            status=prog.status,
            completion_percentage=prog.completion_percentage,
            total_study_minutes=prog.total_study_minutes,
            completed_manually=prog.completed_manually,
            estimated_minutes_override=prog.estimated_minutes_override,
            last_studied_at=_ensure_utc(prog.last_studied_at) if prog.last_studied_at else None,
            completed_at=_ensure_utc(prog.completed_at) if prog.completed_at else None,
        )

    # -------------------------------------------------------------------------
    # Analytics
    # -------------------------------------------------------------------------
    def get_study_time_analytics(self, user: User) -> StudyTimeAnalyticsResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        today = _local_now(prefs.timezone).date()
        start_30 = today - timedelta(days=29)
        start_7 = today - timedelta(days=6)

        finished = self.repo.list_finished_sessions(profile.id)
        seconds_by_day: dict[date, int] = {}
        sessions_by_day: dict[date, int] = {}
        seconds_by_subject: dict[uuid.UUID, int] = {}
        subject_names: dict[uuid.UUID, str] = {
            link.subject_id: link.subject.name
            for link in profile.student_subjects
            if link.subject is not None
        }

        for sess in finished:
            d = _local_date(sess.started_at, prefs.timezone)
            if d > today:
                continue
            secs = max(0, sess.duration_seconds)
            if d >= start_30:
                seconds_by_day[d] = seconds_by_day.get(d, 0) + secs
                sessions_by_day[d] = sessions_by_day.get(d, 0) + 1
            seconds_by_subject[sess.subject_id] = seconds_by_subject.get(sess.subject_id, 0) + secs
            if sess.subject and sess.subject_id not in subject_names:
                subject_names[sess.subject_id] = sess.subject.name

        goals = self.repo.list_daily_goals(profile.id, days=14, up_to=today)
        target_by_day = {g.goal_date: g.target_minutes for g in goals}

        last_7_days: list[DailyStudyPointResponse] = []
        weekly_secs = 0
        for offset in range(7):
            d = start_7 + timedelta(days=offset)
            secs = seconds_by_day.get(d, 0)
            weekly_secs += secs
            mins = max(1, round(secs / 60)) if secs >= 30 else 0
            last_7_days.append(
                DailyStudyPointResponse(
                    date=d,
                    label=d.strftime("%a"),
                    minutes=mins,
                    target_minutes=target_by_day.get(d, prefs.daily_target_minutes),
                    sessions_count=sessions_by_day.get(d, 0),
                )
            )

        monthly_secs = sum(seconds_by_day.values())
        weekly_total = sum(p.minutes for p in last_7_days)
        monthly_total = max(1, round(monthly_secs / 60)) if monthly_secs >= 30 else 0

        total_subject_mins = sum(
            max(1, round(s / 60)) if s >= 30 else 0 for s in seconds_by_subject.values()
        )
        subject_breakdown: list[SubjectStudyTimeItemResponse] = []
        for sid, name in subject_names.items():
            secs = seconds_by_subject.get(sid, 0)
            mins = max(1, round(secs / 60)) if secs >= 30 else 0
            share = round((mins / total_subject_mins) * 100.0, 1) if total_subject_mins > 0 else 0.0
            subject_breakdown.append(
                SubjectStudyTimeItemResponse(
                    subject_id=sid,
                    subject_name=name,
                    total_minutes=mins,
                    share_percentage=share,
                )
            )
        subject_breakdown.sort(key=lambda item: (-item.total_minutes, item.subject_name.lower()))

        return StudyTimeAnalyticsResponse(
            last_7_days=last_7_days,
            weekly_total_minutes=weekly_total,
            monthly_total_minutes=monthly_total,
            average_daily_minutes_7d=round(weekly_total / 7.0, 1),
            subject_study_time=subject_breakdown,
        )

    def get_task_analytics(self, user: User) -> TaskAnalyticsResponse:
        profile = self._require_student_profile(user)
        tasks = self.repo.list_all_tasks_for_student(profile.id)
        total = len(tasks)
        completed = sum(1 for t in tasks if t.status == StudyTaskStatus.COMPLETED)
        pending = sum(1 for t in tasks if t.status == StudyTaskStatus.PENDING)
        in_progress = sum(1 for t in tasks if t.status == StudyTaskStatus.IN_PROGRESS)
        skipped = sum(1 for t in tasks if t.status == StudyTaskStatus.SKIPPED)
        rescheduled = sum(1 for t in tasks if t.status == StudyTaskStatus.RESCHEDULED)
        rate = round((completed / total) * 100.0, 1) if total > 0 else 0.0
        return TaskAnalyticsResponse(
            total_tasks=total,
            completed_tasks=completed,
            pending_tasks=pending,
            in_progress_tasks=in_progress,
            skipped_tasks=skipped,
            rescheduled_tasks=rescheduled,
            completion_rate_percentage=rate,
        )

    def get_subject_analytics(self, user: User) -> SubjectAnalyticsResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        subjects = self._compute_subject_progress_list(profile, prefs)

        studied = [s for s in subjects if s.total_study_minutes > 0]
        most_studied = (
            max(studied, key=lambda s: s.total_study_minutes).subject_name
            if studied
            else None
        )
        least_studied = (
            min(subjects, key=lambda s: (s.total_study_minutes, s.subject_name.lower())).subject_name
            if subjects
            else None
        )
        requiring_attention = [s for s in subjects if s.needs_attention]

        return SubjectAnalyticsResponse(
            subjects=subjects,
            most_studied_subject=most_studied,
            least_studied_subject=least_studied,
            subjects_requiring_attention=requiring_attention,
            methodology_note=(
                "Subject attention indicators are based on your logged study time, chapter "
                "completion progress, and self-selected priority preferences — not quiz or exam "
                "scores (assessments will be added in a future phase)."
            ),
        )

    # -------------------------------------------------------------------------
    # Notifications & Reminders (Idempotent In-App Generation)
    # -------------------------------------------------------------------------
    def _refresh_in_app_notifications(
        self, profile: StudentProfile, prefs: StudentStudyPreference
    ) -> None:
        if not prefs.notifications_enabled:
            return
        today = _local_now(prefs.timezone).date()
        now = utc_now()
        active_plan = self.repo.get_active_or_paused_plan(profile.id)

        def create_once(
            dedupe_key: str,
            title: str,
            message: str,
            n_type: NotificationType,
            related_task_id: uuid.UUID | None = None,
        ) -> None:
            if self.repo.notification_exists_by_dedupe(profile.id, dedupe_key):
                return
            self.db.add(
                StudentNotification(
                    student_id=profile.id,
                    title=title,
                    message=message,
                    notification_type=n_type,
                    related_task_id=related_task_id,
                    dedupe_key=dedupe_key,
                    scheduled_at=now,
                )
            )

        if active_plan:
            today_pending = [
                t
                for t in active_plan.tasks
                if t.scheduled_date == today
                and t.status in (StudyTaskStatus.PENDING, StudyTaskStatus.RESCHEDULED)
            ]
            if today_pending:
                first = today_pending[0]
                slot = first.start_time.strftime("%I:%M %p").lstrip("0") if first.start_time else "today"
                create_once(
                    dedupe_key=f"upcoming:{today.isoformat()}:{first.id}",
                    title=f"Upcoming Task: {first.subject.name if first.subject else 'Study'}",
                    message=(
                        f"{first.task_title} is scheduled for {slot} "
                        f"({first.estimated_duration_minutes} min). You have {len(today_pending)} "
                        "pending task(s) today."
                    ),
                    n_type=NotificationType.UPCOMING_TASK,
                    related_task_id=first.id,
                )

            overdue = [
                t
                for t in active_plan.tasks
                if t.scheduled_date < today
                and t.status in (StudyTaskStatus.PENDING, StudyTaskStatus.IN_PROGRESS)
            ]
            if overdue:
                create_once(
                    dedupe_key=f"overdue:{today.isoformat()}:{len(overdue)}",
                    title=f"{len(overdue)} Overdue Study Task(s)",
                    message=(
                        f"You have {len(overdue)} unfinished task(s) from earlier dates "
                        f"(e.g., '{overdue[0].task_title}'). Reschedule or complete them to stay on track."
                    ),
                    n_type=NotificationType.OVERDUE_TASK,
                    related_task_id=overdue[0].id,
                )

            due_revs = [
                t
                for t in active_plan.tasks
                if t.task_type == StudyTaskType.REVISION
                and t.scheduled_date <= today + timedelta(days=1)
                and t.status in (StudyTaskStatus.PENDING, StudyTaskStatus.RESCHEDULED)
            ]
            if due_revs:
                create_once(
                    dedupe_key=f"revision:{today.isoformat()}:{due_revs[0].id}",
                    title="Revision Reminder",
                    message=(
                        f"Time to revise: '{due_revs[0].task_title}' is scheduled for "
                        f"{due_revs[0].scheduled_date.isoformat()}."
                    ),
                    n_type=NotificationType.REVISION_REMINDER,
                    related_task_id=due_revs[0].id,
                )

        # Daily goal reminder if remaining minutes > 0
        goal = self.repo.get_daily_goal(profile.id, today)
        if goal and goal.completed_minutes < goal.target_minutes:
            rem = goal.target_minutes - goal.completed_minutes
            create_once(
                dedupe_key=f"daily_goal:{today.isoformat()}",
                title="Daily Study Goal Reminder",
                message=(
                    f"You have {rem} minutes remaining toward today's "
                    f"{goal.target_minutes}-minute study goal."
                ),
                n_type=NotificationType.DAILY_GOAL,
            )

        # Approaching exam reminder (<= 14 days)
        if prefs.exam_date is not None:
            days_left = (prefs.exam_date - today).days
            if 0 <= days_left <= 14:
                create_once(
                    dedupe_key=f"exam:{prefs.exam_date.isoformat()}:{today.isoformat()}",
                    title=f"Exam Approaching ({days_left} day(s) left)",
                    message=(
                        f"Your target exam date ({prefs.exam_date.isoformat()}) is {days_left} "
                        "day(s) away. Review your priority subjects and revision tasks."
                    ),
                    n_type=NotificationType.EXAM_APPROACHING,
                )

        self.db.flush()

    def _serialize_notification(self, item: StudentNotification) -> StudentNotificationResponse:
        return StudentNotificationResponse(
            id=item.id,
            title=item.title,
            message=item.message,
            notification_type=item.notification_type,
            related_task_id=item.related_task_id,
            scheduled_at=_ensure_utc(item.scheduled_at),
            read_at=_ensure_utc(item.read_at) if item.read_at else None,
            created_at=_ensure_utc(item.created_at),
        )

    def list_notifications(
        self, user: User, *, unread_only: bool = False
    ) -> list[StudentNotificationResponse]:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        today = _local_now(prefs.timezone).date()
        self._sync_daily_goal_for_date(profile, prefs, today)
        self._refresh_in_app_notifications(profile, prefs)
        self.db.commit()
        items = self.repo.list_notifications(profile.id, unread_only=unread_only)
        return [self._serialize_notification(n) for n in items]

    def mark_notification_read(
        self, user: User, notification_id: uuid.UUID
    ) -> StudentNotificationResponse:
        profile = self._require_student_profile(user)
        item = self.repo.get_notification_by_id(profile.id, notification_id)
        if not item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found."
            )
        if item.read_at is None:
            item.read_at = utc_now()
            self.db.commit()
        return self._serialize_notification(item)

    def mark_all_notifications_read(self, user: User) -> int:
        profile = self._require_student_profile(user)
        unread = self.repo.list_notifications(profile.id, unread_only=True, limit=200)
        now = utc_now()
        for item in unread:
            item.read_at = now
        self.db.commit()
        return len(unread)

    # -------------------------------------------------------------------------
    # Personalized Student Dashboard
    # -------------------------------------------------------------------------
    def get_personalized_dashboard(self, user: User) -> PersonalizedDashboardResponse:
        profile = self._require_student_profile(user)
        prefs = self._get_or_create_preferences(profile)
        local_dt = _local_now(prefs.timezone)
        today = local_dt.date()

        goal = self._sync_daily_goal_for_date(profile, prefs, today)
        self._refresh_in_app_notifications(profile, prefs)
        self.db.commit()

        streak = self.compute_streak(profile, prefs)
        active_plan = self.repo.get_active_or_paused_plan(profile.id)
        active_session = self.repo.get_active_session(profile.id)

        today_tasks_models: list[StudyPlanTask] = []
        upcoming_models: list[StudyPlanTask] = []
        overdue_models: list[StudyPlanTask] = []
        revision_models: list[StudyPlanTask] = []

        if active_plan:
            for task in active_plan.tasks:
                if task.scheduled_date == today:
                    today_tasks_models.append(task)
                elif (
                    task.scheduled_date > today
                    and task.scheduled_date <= today + timedelta(days=7)
                    and task.status in (StudyTaskStatus.PENDING, StudyTaskStatus.RESCHEDULED)
                ):
                    upcoming_models.append(task)
                elif (
                    task.scheduled_date < today
                    and task.status in (StudyTaskStatus.PENDING, StudyTaskStatus.IN_PROGRESS)
                ):
                    overdue_models.append(task)

                if (
                    task.task_type == StudyTaskType.REVISION
                    and task.status in (StudyTaskStatus.PENDING, StudyTaskStatus.IN_PROGRESS, StudyTaskStatus.RESCHEDULED)
                ):
                    revision_models.append(task)

        today_tasks_models.sort(key=lambda t: (t.start_time or time(23, 59), t.created_at))
        upcoming_models.sort(key=lambda t: (t.scheduled_date, t.start_time or time(23, 59)))
        overdue_models.sort(key=lambda t: (t.scheduled_date, t.start_time or time(23, 59)))
        revision_models.sort(key=lambda t: (t.scheduled_date, t.start_time or time(23, 59)))

        hour = local_dt.hour
        if hour < 12:
            salutation = "Good Morning"
        elif hour < 17:
            salutation = "Good Afternoon"
        else:
            salutation = "Good Evening"

        first_name = (profile.user.full_name.strip().split() or ["Student"])[0]
        pending_today_count = sum(
            1
            for t in today_tasks_models
            if t.status in (StudyTaskStatus.PENDING, StudyTaskStatus.IN_PROGRESS, StudyTaskStatus.RESCHEDULED)
        )
        greeting = f"{salutation}, {first_name}!"
        if pending_today_count > 0:
            greeting = f"{salutation}, {first_name}! You have {pending_today_count} study task(s) scheduled today."

        exam_date = prefs.exam_date or profile.exam_date
        days_until_exam = (exam_date - today).days if exam_date is not None else None

        subject_progress = self._compute_subject_progress_list(profile, prefs)
        notifications = self.repo.list_notifications(profile.id, limit=10)
        unread_count = sum(1 for n in self.repo.list_notifications(profile.id, unread_only=True, limit=100))

        selected_subjects = [
            SubjectResponse.model_validate(link.subject)
            for link in profile.student_subjects
            if link.subject is not None
        ]

        return PersonalizedDashboardResponse(
            greeting=greeting,
            first_name=first_name,
            full_name=profile.user.full_name,
            current_local_date=today,
            academic_class=AcademicClassResponse.model_validate(profile.academic_class),
            board=EducationBoardResponse.model_validate(profile.board),
            academic_session=(
                AcademicSessionResponse.model_validate(profile.academic_session)
                if profile.academic_session
                else None
            ),
            medium=profile.medium,
            preferred_language=profile.preferred_language,
            selected_subjects=selected_subjects,
            exam_date=exam_date,
            days_until_exam=days_until_exam,
            daily_goal=self._serialize_daily_goal(goal),
            streak=streak,
            active_plan=self._serialize_plan_summary(active_plan) if active_plan else None,
            active_session=self._serialize_session(active_session) if active_session else None,
            today_tasks=self._serialize_tasks(today_tasks_models),
            upcoming_tasks=self._serialize_tasks(upcoming_models[:6]),
            overdue_tasks=self._serialize_tasks(overdue_models[:6]),
            revision_tasks=self._serialize_tasks(revision_models[:6]),
            subject_progress=subject_progress,
            unread_notifications_count=unread_count,
            recent_notifications=[self._serialize_notification(n) for n in notifications[:5]],
        )
