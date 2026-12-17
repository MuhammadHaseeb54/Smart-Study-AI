from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin, require_student
from app.core.rate_limit import rate_limit
from app.models.funzone import FunZoneCategory, FunZonePackVerificationStatus
from app.models.user import User
from app.repositories.student_repository import StudentRepository
from app.schemas.auth import MessageResponse
from app.schemas.funzone import (
    AdminFunZoneAnalyticsResponse,
    AdminFunZonePackCreateRequest,
    AdminFunZonePackResponse,
    AdminFunZonePackUpdateRequest,
    FunZoneActivityCardResponse,
    FunZoneActivityDetailResponse,
    FunZoneCompleteRequest,
    FunZoneCompleteResponse,
    FunZoneDashboardResponse,
    FunZoneEventRequest,
    FunZoneEventResponse,
    FunZoneHistoryPageResponse,
    FunZoneRecommendationItemResponse,
    FunZoneSessionCreateRequest,
    FunZoneSessionStateResponse,
    FunZoneStudentStatsResponse,
)
from app.services.funzone_engine_service import FunZoneEngineService

router = APIRouter(prefix="/funzone", tags=["FunZone Interactive Learning"])

event_rate_limit = rate_limit("funzone_event", max_requests=120, window_seconds=60)
complete_rate_limit = rate_limit("funzone_complete", max_requests=30, window_seconds=60)


def _require_student_profile(db: Session, user: User):
    profile = StudentRepository(db).get_by_user_id(user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete academic onboarding before entering FunZone.",
        )
    return profile


# ---------------------------------------------------------------------------
# Student FunZone Dashboard, Catalogue, Setup & Shared Game Sessions
# ---------------------------------------------------------------------------


@router.get("/dashboard", response_model=FunZoneDashboardResponse)
def get_funzone_dashboard(
    interface_language: str | None = Query(default=None),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunZoneDashboardResponse:
    profile = _require_student_profile(db, current_user)
    return FunZoneEngineService(db).get_dashboard(
        profile, interface_language=interface_language
    )


@router.get("/activities", response_model=list[FunZoneActivityCardResponse])
def list_funzone_activities(
    category: FunZoneCategory | None = Query(default=None),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[FunZoneActivityCardResponse]:
    profile = _require_student_profile(db, current_user)
    return FunZoneEngineService(db).list_activities(profile, category=category)


@router.get("/activities/{slug}", response_model=FunZoneActivityDetailResponse)
def get_funzone_activity_detail(
    slug: str,
    interface_language: str | None = Query(default=None),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunZoneActivityDetailResponse:
    profile = _require_student_profile(db, current_user)
    return FunZoneEngineService(db).get_activity_detail(
        profile, slug, interface_language=interface_language
    )


@router.post(
    "/sessions",
    response_model=FunZoneSessionStateResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_funzone_session(
    payload: FunZoneSessionCreateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunZoneSessionStateResponse:
    profile = _require_student_profile(db, current_user)
    return FunZoneEngineService(db).create_session(profile, payload)


@router.get("/sessions/{session_id}", response_model=FunZoneSessionStateResponse)
def get_funzone_session(
    session_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunZoneSessionStateResponse:
    profile = _require_student_profile(db, current_user)
    return FunZoneEngineService(db).get_session(profile, session_id)


@router.post(
    "/sessions/{session_id}/event",
    response_model=FunZoneEventResponse,
    dependencies=[Depends(event_rate_limit)],
)
def submit_funzone_event(
    session_id: uuid.UUID,
    payload: FunZoneEventRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunZoneEventResponse:
    profile = _require_student_profile(db, current_user)
    return FunZoneEngineService(db).submit_event(profile, session_id, payload)


@router.post(
    "/sessions/{session_id}/complete",
    response_model=FunZoneCompleteResponse,
    dependencies=[Depends(complete_rate_limit)],
)
def complete_funzone_session(
    session_id: uuid.UUID,
    payload: FunZoneCompleteRequest | None = None,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunZoneCompleteResponse:
    profile = _require_student_profile(db, current_user)
    return FunZoneEngineService(db).complete_session(profile, session_id, payload)


@router.get("/history", response_model=FunZoneHistoryPageResponse)
def get_funzone_history(
    activity_slug: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=50),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunZoneHistoryPageResponse:
    profile = _require_student_profile(db, current_user)
    return FunZoneEngineService(db).get_history(
        profile, activity_slug=activity_slug, page=page, page_size=page_size
    )


@router.get("/stats", response_model=FunZoneStudentStatsResponse)
def get_funzone_stats(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> FunZoneStudentStatsResponse:
    profile = _require_student_profile(db, current_user)
    return FunZoneEngineService(db).get_student_stats(profile)


@router.get("/recommendations", response_model=list[FunZoneRecommendationItemResponse])
def get_funzone_recommendations(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[FunZoneRecommendationItemResponse]:
    profile = _require_student_profile(db, current_user)
    return FunZoneEngineService(db).get_zuno_recommendations(profile)


# ---------------------------------------------------------------------------
# Admin FunZone Content Pack Management, Verification & Analytics
# ---------------------------------------------------------------------------


@router.get("/admin/packs", response_model=list[AdminFunZonePackResponse])
def list_admin_funzone_packs(
    activity_slug: str | None = Query(default=None),
    verification_status: FunZonePackVerificationStatus | None = Query(default=None),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AdminFunZonePackResponse]:
    return FunZoneEngineService(db).list_admin_packs(
        activity_slug=activity_slug, verification_status=verification_status
    )


@router.post(
    "/admin/packs",
    response_model=AdminFunZonePackResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_funzone_pack(
    payload: AdminFunZonePackCreateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminFunZonePackResponse:
    return FunZoneEngineService(db).create_admin_pack(payload, actor=admin_user)


@router.patch("/admin/packs/{pack_id}", response_model=AdminFunZonePackResponse)
def update_admin_funzone_pack(
    pack_id: uuid.UUID,
    payload: AdminFunZonePackUpdateRequest,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminFunZonePackResponse:
    return FunZoneEngineService(db).update_admin_pack(pack_id, payload, actor=admin_user)


@router.delete("/admin/packs/{pack_id}", response_model=MessageResponse)
def delete_admin_funzone_pack(
    pack_id: uuid.UUID,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> MessageResponse:
    FunZoneEngineService(db).delete_admin_pack(pack_id, actor=admin_user)
    return MessageResponse(message="FunZone content pack deleted.")


@router.get("/admin/analytics", response_model=AdminFunZoneAnalyticsResponse)
def get_admin_funzone_analytics(
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminFunZoneAnalyticsResponse:
    return FunZoneEngineService(db).get_admin_analytics()
