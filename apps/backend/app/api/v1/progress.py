from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_student
from app.models.user import User
from app.schemas.auth import MessageResponse
from app.schemas.planner import (
    ChapterCompleteRequest,
    ChapterProgressResponse,
    ChapterProgressUpdateRequest,
    DailyGoalResponse,
    DailyGoalUpdateRequest,
    PersonalizedDashboardResponse,
    StreakSummaryResponse,
    StudentNotificationResponse,
    StudyTimeAnalyticsResponse,
    SubjectAnalyticsResponse,
    SubjectProgressResponse,
    TaskAnalyticsResponse,
)
from app.services.planner_service import PlannerService

router = APIRouter(tags=["Daily Goals, Progress, Analytics & Notifications"])


# -----------------------------------------------------------------------------
# Daily Goals
# -----------------------------------------------------------------------------
@router.get("/daily-goals/today", response_model=DailyGoalResponse)
def get_today_daily_goal(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> DailyGoalResponse:
    return PlannerService(db).get_today_goal(current_user)


@router.get("/daily-goals/history", response_model=list[DailyGoalResponse])
def get_daily_goal_history(
    days: int = Query(default=30, ge=1, le=120),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[DailyGoalResponse]:
    return PlannerService(db).get_daily_goal_history(current_user, days=days)


@router.patch("/daily-goals/today", response_model=DailyGoalResponse)
def update_today_daily_goal(
    payload: DailyGoalUpdateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> DailyGoalResponse:
    return PlannerService(db).update_today_goal(current_user, payload)


# -----------------------------------------------------------------------------
# Progress Tracking
# -----------------------------------------------------------------------------
@router.get("/progress/subjects", response_model=list[SubjectProgressResponse])
def get_subject_progress(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[SubjectProgressResponse]:
    return PlannerService(db).get_subject_progress(current_user)


@router.get("/progress/chapters", response_model=list[ChapterProgressResponse])
def get_chapter_progress(
    subject_id: uuid.UUID | None = Query(default=None),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[ChapterProgressResponse]:
    return PlannerService(db).get_chapter_progress_list(current_user, subject_id=subject_id)


@router.patch("/progress/chapters/{chapter_id}", response_model=ChapterProgressResponse)
def update_chapter_progress(
    chapter_id: uuid.UUID,
    payload: ChapterProgressUpdateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> ChapterProgressResponse:
    return PlannerService(db).update_chapter_progress(current_user, chapter_id, payload)


@router.post("/progress/chapters/{chapter_id}/complete", response_model=ChapterProgressResponse)
def complete_chapter(
    chapter_id: uuid.UUID,
    payload: ChapterCompleteRequest | None = None,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> ChapterProgressResponse:
    return PlannerService(db).complete_chapter(
        current_user, chapter_id, payload or ChapterCompleteRequest()
    )


# -----------------------------------------------------------------------------
# Analytics
# -----------------------------------------------------------------------------
@router.get("/analytics/dashboard", response_model=PersonalizedDashboardResponse)
def get_analytics_dashboard(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> PersonalizedDashboardResponse:
    return PlannerService(db).get_personalized_dashboard(current_user)


@router.get("/analytics/study-time", response_model=StudyTimeAnalyticsResponse)
def get_study_time_analytics(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudyTimeAnalyticsResponse:
    return PlannerService(db).get_study_time_analytics(current_user)


@router.get("/analytics/subjects", response_model=SubjectAnalyticsResponse)
def get_subject_analytics(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> SubjectAnalyticsResponse:
    return PlannerService(db).get_subject_analytics(current_user)


@router.get("/analytics/tasks", response_model=TaskAnalyticsResponse)
def get_task_analytics(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> TaskAnalyticsResponse:
    return PlannerService(db).get_task_analytics(current_user)


@router.get("/analytics/streaks", response_model=StreakSummaryResponse)
def get_streak_analytics(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StreakSummaryResponse:
    return PlannerService(db).get_streaks(current_user)


# -----------------------------------------------------------------------------
# Notifications
# -----------------------------------------------------------------------------
@router.get("/notifications", response_model=list[StudentNotificationResponse])
def list_notifications(
    unread_only: bool = Query(default=False),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[StudentNotificationResponse]:
    return PlannerService(db).list_notifications(current_user, unread_only=unread_only)


@router.post(
    "/notifications/{notification_id}/read",
    response_model=StudentNotificationResponse,
)
def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudentNotificationResponse:
    return PlannerService(db).mark_notification_read(current_user, notification_id)


@router.post("/notifications/read-all", response_model=MessageResponse)
def mark_all_notifications_read(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> MessageResponse:
    count = PlannerService(db).mark_all_notifications_read(current_user)
    return MessageResponse(message=f"Marked {count} notification(s) as read.")
