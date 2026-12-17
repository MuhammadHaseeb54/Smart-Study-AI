from __future__ import annotations

from datetime import date, datetime
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.content import Book, Chapter, ContentLanguage, ContentStatus, LearningMaterial
from app.models.planner import (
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


class PlannerRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    # -------------------------------------------------------------------------
    # Student Profile & Canonical Textbook Resolution
    # -------------------------------------------------------------------------
    def get_student_profile_by_user_id(self, user_id: uuid.UUID) -> StudentProfile | None:
        from app.models.student import StudentSubject

        stmt = (
            select(StudentProfile)
            .options(
                joinedload(StudentProfile.user),
                joinedload(StudentProfile.board),
                joinedload(StudentProfile.academic_class),
                joinedload(StudentProfile.academic_session),
                selectinload(StudentProfile.student_subjects).joinedload(StudentSubject.subject),
            )
            .where(StudentProfile.user_id == user_id)
        )
        return self.db.scalar(stmt)

    def get_canonical_books_for_profile(
        self, profile: StudentProfile, subject_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, Book]:
        """Select ONE canonical published textbook per subject to prevent double-counting.

        Ranking preference:
        1. Matches student's academic_session_id AND study medium (language)
        2. Matches student's study medium (language)
        3. Matches student's academic_session_id
        4. Most recently published / created
        """
        if not subject_ids:
            return {}

        stmt = (
            select(Book)
            .options(selectinload(Book.chapters))
            .where(
                Book.board_id == profile.board_id,
                Book.class_id == profile.class_id,
                Book.subject_id.in_(subject_ids),
                Book.status == ContentStatus.PUBLISHED,
            )
        )
        books = list(self.db.scalars(stmt).unique().all())
        preferred_lang = (
            ContentLanguage.URDU
            if profile.medium.value == "urdu"
            else ContentLanguage.ENGLISH
        )

        grouped: dict[uuid.UUID, list[Book]] = {}
        for book in books:
            grouped.setdefault(book.subject_id, []).append(book)

        canonical: dict[uuid.UUID, Book] = {}
        for subject_id, candidates in grouped.items():
            def sort_key(b: Book) -> tuple[int, int, float, float]:
                session_match = (
                    1
                    if (
                        profile.academic_session_id is not None
                        and b.academic_session_id == profile.academic_session_id
                    )
                    else 0
                )
                lang_match = 1 if b.language == preferred_lang else 0
                pub_ts = b.published_at.timestamp() if b.published_at else 0.0
                cre_ts = b.created_at.timestamp() if b.created_at else 0.0
                return (lang_match, session_match, pub_ts, cre_ts)

            candidates.sort(key=sort_key, reverse=True)
            canonical[subject_id] = candidates[0]

        return canonical

    def get_chapter_with_book(self, chapter_id: uuid.UUID) -> Chapter | None:
        stmt = (
            select(Chapter)
            .options(joinedload(Chapter.book).joinedload(Book.subject))
            .where(Chapter.id == chapter_id)
        )
        return self.db.scalar(stmt)

    def get_published_material_counts_by_chapter(
        self, chapter_ids: list[uuid.UUID]
    ) -> dict[uuid.UUID, int]:
        if not chapter_ids:
            return {}
        stmt = (
            select(LearningMaterial.chapter_id, func.count(LearningMaterial.id))
            .where(
                LearningMaterial.chapter_id.in_(chapter_ids),
                LearningMaterial.status == ContentStatus.PUBLISHED,
            )
            .group_by(LearningMaterial.chapter_id)
        )
        rows = self.db.execute(stmt).all()
        return {row[0]: int(row[1]) for row in rows if row[0] is not None}

    # -------------------------------------------------------------------------
    # Study Preferences
    # -------------------------------------------------------------------------
    def get_preferences(self, student_id: uuid.UUID) -> StudentStudyPreference | None:
        stmt = (
            select(StudentStudyPreference)
            .options(
                selectinload(StudentStudyPreference.priority_subjects).joinedload(
                    StudentPrioritySubject.subject
                )
            )
            .where(StudentStudyPreference.student_id == student_id)
        )
        return self.db.scalar(stmt)

    def save_preferences(self, prefs: StudentStudyPreference) -> StudentStudyPreference:
        self.db.add(prefs)
        self.db.flush()
        return prefs

    # -------------------------------------------------------------------------
    # Study Plans & Tasks
    # -------------------------------------------------------------------------
    def get_active_or_paused_plan(self, student_id: uuid.UUID) -> StudyPlan | None:
        stmt = (
            select(StudyPlan)
            .options(
                selectinload(StudyPlan.tasks).joinedload(StudyPlanTask.subject),
                selectinload(StudyPlan.tasks)
                .joinedload(StudyPlanTask.chapter)
                .joinedload(Chapter.book),
            )
            .where(
                StudyPlan.student_id == student_id,
                StudyPlan.status.in_([StudyPlanStatus.ACTIVE, StudyPlanStatus.PAUSED]),
            )
            .order_by(StudyPlan.created_at.desc())
        )
        return self.db.scalars(stmt).unique().first()

    def get_active_plan(self, student_id: uuid.UUID) -> StudyPlan | None:
        stmt = (
            select(StudyPlan)
            .options(
                selectinload(StudyPlan.tasks).joinedload(StudyPlanTask.subject),
                selectinload(StudyPlan.tasks)
                .joinedload(StudyPlanTask.chapter)
                .joinedload(Chapter.book),
            )
            .where(
                StudyPlan.student_id == student_id,
                StudyPlan.status == StudyPlanStatus.ACTIVE,
            )
            .order_by(StudyPlan.created_at.desc())
        )
        return self.db.scalars(stmt).unique().first()

    def get_plan_by_id(self, student_id: uuid.UUID, plan_id: uuid.UUID) -> StudyPlan | None:
        stmt = (
            select(StudyPlan)
            .options(
                selectinload(StudyPlan.tasks).joinedload(StudyPlanTask.subject),
                selectinload(StudyPlan.tasks)
                .joinedload(StudyPlanTask.chapter)
                .joinedload(Chapter.book),
            )
            .where(StudyPlan.id == plan_id, StudyPlan.student_id == student_id)
        )
        return self.db.scalars(stmt).unique().first()

    def list_plans(self, student_id: uuid.UUID, limit: int = 20) -> list[StudyPlan]:
        stmt = (
            select(StudyPlan)
            .options(selectinload(StudyPlan.tasks))
            .where(StudyPlan.student_id == student_id)
            .order_by(StudyPlan.created_at.desc())
            .limit(limit)
        )
        return list(self.db.scalars(stmt).unique().all())

    def list_active_plans_for_archiving(self, student_id: uuid.UUID) -> list[StudyPlan]:
        stmt = (
            select(StudyPlan)
            .options(selectinload(StudyPlan.tasks))
            .where(
                StudyPlan.student_id == student_id,
                StudyPlan.status.in_([StudyPlanStatus.ACTIVE, StudyPlanStatus.PAUSED]),
            )
        )
        return list(self.db.scalars(stmt).unique().all())

    def get_task_by_id(self, student_id: uuid.UUID, task_id: uuid.UUID) -> StudyPlanTask | None:
        stmt = (
            select(StudyPlanTask)
            .options(
                joinedload(StudyPlanTask.subject),
                joinedload(StudyPlanTask.chapter).joinedload(Chapter.book),
                joinedload(StudyPlanTask.study_plan),
            )
            .where(StudyPlanTask.id == task_id, StudyPlanTask.student_id == student_id)
        )
        return self.db.scalar(stmt)

    def list_tasks_for_date(
        self,
        student_id: uuid.UUID,
        target_date: date,
        *,
        plan_id: uuid.UUID | None = None,
    ) -> list[StudyPlanTask]:
        stmt = (
            select(StudyPlanTask)
            .options(
                joinedload(StudyPlanTask.subject),
                joinedload(StudyPlanTask.chapter).joinedload(Chapter.book),
            )
            .where(
                StudyPlanTask.student_id == student_id,
                StudyPlanTask.scheduled_date == target_date,
            )
            .order_by(StudyPlanTask.start_time.asc(), StudyPlanTask.created_at.asc())
        )
        if plan_id is not None:
            stmt = stmt.where(StudyPlanTask.study_plan_id == plan_id)
        return list(self.db.scalars(stmt).unique().all())

    def list_completed_tasks_in_range(
        self, student_id: uuid.UUID, start_date: date, end_date: date
    ) -> list[StudyPlanTask]:
        stmt = (
            select(StudyPlanTask)
            .where(
                StudyPlanTask.student_id == student_id,
                StudyPlanTask.status == StudyTaskStatus.COMPLETED,
                StudyPlanTask.scheduled_date >= start_date,
                StudyPlanTask.scheduled_date <= end_date,
            )
            .order_by(StudyPlanTask.scheduled_date.asc(), StudyPlanTask.start_time.asc())
        )
        return list(self.db.scalars(stmt).all())

    def list_all_tasks_for_student(self, student_id: uuid.UUID) -> list[StudyPlanTask]:
        stmt = (
            select(StudyPlanTask)
            .options(
                joinedload(StudyPlanTask.subject),
                joinedload(StudyPlanTask.chapter).joinedload(Chapter.book),
            )
            .where(StudyPlanTask.student_id == student_id)
            .order_by(StudyPlanTask.scheduled_date.asc(), StudyPlanTask.start_time.asc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def list_active_plan_tasks(
        self, student_id: uuid.UUID, plan_id: uuid.UUID
    ) -> list[StudyPlanTask]:
        stmt = (
            select(StudyPlanTask)
            .options(
                joinedload(StudyPlanTask.subject),
                joinedload(StudyPlanTask.chapter).joinedload(Chapter.book),
            )
            .where(
                StudyPlanTask.student_id == student_id,
                StudyPlanTask.study_plan_id == plan_id,
            )
            .order_by(StudyPlanTask.scheduled_date.asc(), StudyPlanTask.start_time.asc())
        )
        return list(self.db.scalars(stmt).unique().all())

    def has_revision_task(
        self,
        student_id: uuid.UUID,
        chapter_id: uuid.UUID,
        scheduled_date: date,
        plan_id: uuid.UUID | None = None,
    ) -> bool:
        stmt = select(func.count(StudyPlanTask.id)).where(
            StudyPlanTask.student_id == student_id,
            StudyPlanTask.chapter_id == chapter_id,
            StudyPlanTask.task_type == StudyTaskType.REVISION,
            StudyPlanTask.scheduled_date == scheduled_date,
            StudyPlanTask.status != StudyTaskStatus.SKIPPED,
        )
        if plan_id is not None:
            stmt = stmt.where(StudyPlanTask.study_plan_id == plan_id)
        return (self.db.scalar(stmt) or 0) > 0

    # -------------------------------------------------------------------------
    # Study Sessions
    # -------------------------------------------------------------------------
    def get_active_session(self, student_id: uuid.UUID) -> StudySession | None:
        stmt = (
            select(StudySession)
            .options(
                joinedload(StudySession.subject),
                joinedload(StudySession.chapter),
                joinedload(StudySession.study_plan_task),
            )
            .where(
                StudySession.student_id == student_id,
                StudySession.status.in_([StudySessionStatus.ACTIVE, StudySessionStatus.PAUSED]),
            )
            .order_by(StudySession.started_at.desc())
        )
        return self.db.scalars(stmt).unique().first()

    def get_session_by_id(
        self, student_id: uuid.UUID, session_id: uuid.UUID
    ) -> StudySession | None:
        stmt = (
            select(StudySession)
            .options(
                joinedload(StudySession.subject),
                joinedload(StudySession.chapter),
                joinedload(StudySession.study_plan_task),
            )
            .where(StudySession.id == session_id, StudySession.student_id == student_id)
        )
        return self.db.scalar(stmt)

    def list_sessions(
        self,
        student_id: uuid.UUID,
        *,
        since: datetime | None = None,
        limit: int | None = 50,
    ) -> list[StudySession]:
        stmt = (
            select(StudySession)
            .options(
                joinedload(StudySession.subject),
                joinedload(StudySession.chapter),
                joinedload(StudySession.study_plan_task),
            )
            .where(StudySession.student_id == student_id)
            .order_by(StudySession.started_at.desc())
        )
        if since is not None:
            stmt = stmt.where(StudySession.started_at >= since)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self.db.scalars(stmt).unique().all())

    def list_finished_sessions(
        self, student_id: uuid.UUID, *, since: datetime | None = None
    ) -> list[StudySession]:
        stmt = (
            select(StudySession)
            .options(joinedload(StudySession.subject))
            .where(
                StudySession.student_id == student_id,
                StudySession.status.in_(
                    [StudySessionStatus.COMPLETED, StudySessionStatus.INTERRUPTED]
                ),
            )
            .order_by(StudySession.started_at.asc())
        )
        if since is not None:
            stmt = stmt.where(StudySession.started_at >= since)
        return list(self.db.scalars(stmt).unique().all())

    # -------------------------------------------------------------------------
    # Chapter Progress
    # -------------------------------------------------------------------------
    def get_chapter_progress_map(
        self, student_id: uuid.UUID, chapter_ids: list[uuid.UUID] | None = None
    ) -> dict[uuid.UUID, StudentChapterProgress]:
        stmt = select(StudentChapterProgress).where(
            StudentChapterProgress.student_id == student_id
        )
        if chapter_ids is not None:
            if not chapter_ids:
                return {}
            stmt = stmt.where(StudentChapterProgress.chapter_id.in_(chapter_ids))
        rows = list(self.db.scalars(stmt).all())
        return {row.chapter_id: row for row in rows}

    def get_chapter_progress(
        self, student_id: uuid.UUID, chapter_id: uuid.UUID
    ) -> StudentChapterProgress | None:
        stmt = select(StudentChapterProgress).where(
            StudentChapterProgress.student_id == student_id,
            StudentChapterProgress.chapter_id == chapter_id,
        )
        return self.db.scalar(stmt)

    # -------------------------------------------------------------------------
    # Daily Goals
    # -------------------------------------------------------------------------
    def get_daily_goal(
        self, student_id: uuid.UUID, goal_date: date
    ) -> StudentDailyGoal | None:
        stmt = select(StudentDailyGoal).where(
            StudentDailyGoal.student_id == student_id,
            StudentDailyGoal.goal_date == goal_date,
        )
        return self.db.scalar(stmt)

    def list_daily_goals(
        self, student_id: uuid.UUID, *, days: int = 30, up_to: date | None = None
    ) -> list[StudentDailyGoal]:
        stmt = (
            select(StudentDailyGoal)
            .where(StudentDailyGoal.student_id == student_id)
            .order_by(StudentDailyGoal.goal_date.desc())
        )
        if up_to is not None:
            stmt = stmt.where(StudentDailyGoal.goal_date <= up_to)
        stmt = stmt.limit(days)
        return list(self.db.scalars(stmt).all())

    # -------------------------------------------------------------------------
    # Notifications
    # -------------------------------------------------------------------------
    def list_notifications(
        self, student_id: uuid.UUID, *, unread_only: bool = False, limit: int = 50
    ) -> list[StudentNotification]:
        stmt = (
            select(StudentNotification)
            .where(StudentNotification.student_id == student_id)
            .order_by(StudentNotification.created_at.desc())
            .limit(limit)
        )
        if unread_only:
            stmt = stmt.where(StudentNotification.read_at.is_(None))
        return list(self.db.scalars(stmt).all())

    def get_notification_by_id(
        self, student_id: uuid.UUID, notification_id: uuid.UUID
    ) -> StudentNotification | None:
        stmt = select(StudentNotification).where(
            StudentNotification.id == notification_id,
            StudentNotification.student_id == student_id,
        )
        return self.db.scalar(stmt)

    def notification_exists_by_dedupe(
        self, student_id: uuid.UUID, dedupe_key: str
    ) -> bool:
        stmt = select(func.count(StudentNotification.id)).where(
            StudentNotification.student_id == student_id,
            StudentNotification.dedupe_key == dedupe_key,
        )
        return (self.db.scalar(stmt) or 0) > 0
