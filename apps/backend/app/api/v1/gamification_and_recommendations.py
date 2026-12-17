from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.permissions import require_admin, require_student
from app.models.user import User
from app.repositories.student_repository import StudentRepository
from app.schemas.gamification import (
    AchievementCreateRequest,
    AchievementResponse,
    AchievementUpdateRequest,
    AdminGamificationOverviewResponse,
    AdminLeaderboardSettingsSchema,
    GamificationRuleCreateRequest,
    GamificationRuleResponse,
    GamificationRuleUpdateRequest,
    GamificationStreakResponse,
    GamificationSummaryResponse,
    LeaderboardPreferenceResponse,
    LeaderboardPreferenceUpdateRequest,
    LeaderboardResponse,
    PointsTransactionResponse,
    RecommendationAddToPlanResponse,
    ReverseTransactionRequest,
    StudentRecommendationResponse,
)
from app.services.gamification_service import GamificationService
from app.services.leaderboard_service import LeaderboardService
from app.services.recommendation_service import RecommendationService

router = APIRouter(tags=["Gamification, Leaderboards & Recommendations"])


def _require_student_profile(db: Session, user: User):
    profile = StudentRepository(db).get_by_user_id(user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Complete academic onboarding first.",
        )
    return profile


# ---------------------------------------------------------------------------
# Student Gamification Summary, Points Ledger, Achievements & Streaks
# ---------------------------------------------------------------------------


@router.get("/gamification/summary", response_model=GamificationSummaryResponse)
def get_gamification_summary(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> GamificationSummaryResponse:
    profile = _require_student_profile(db, current_user)
    return GamificationService(db).get_summary(profile)


@router.get("/gamification/points-history", response_model=list[PointsTransactionResponse])
def get_points_history(
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[PointsTransactionResponse]:
    profile = _require_student_profile(db, current_user)
    return GamificationService(db).get_points_history(profile, limit=limit)


@router.get("/gamification/achievements", response_model=list[AchievementResponse])
def get_student_achievements(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[AchievementResponse]:
    profile = _require_student_profile(db, current_user)
    return GamificationService(db).get_student_achievements(profile)


@router.get("/gamification/streak", response_model=GamificationStreakResponse)
def get_student_streak(
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> GamificationStreakResponse:
    profile = _require_student_profile(db, current_user)
    return GamificationService(db).get_streak_summary(profile)


# ---------------------------------------------------------------------------
# Student Privacy-Aware Leaderboards
# ---------------------------------------------------------------------------


@router.get("/leaderboards/weekly", response_model=LeaderboardResponse)
def get_weekly_leaderboard(
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> LeaderboardResponse:
    profile = _require_student_profile(db, current_user)
    return LeaderboardService(db).get_leaderboard(
        profile=profile, period="weekly", limit=limit
    )


@router.get("/leaderboards/monthly", response_model=LeaderboardResponse)
def get_monthly_leaderboard(
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> LeaderboardResponse:
    profile = _require_student_profile(db, current_user)
    return LeaderboardService(db).get_leaderboard(
        profile=profile, period="monthly", limit=limit
    )


@router.get("/leaderboards/all-time", response_model=LeaderboardResponse)
def get_all_time_leaderboard(
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> LeaderboardResponse:
    profile = _require_student_profile(db, current_user)
    return LeaderboardService(db).get_leaderboard(
        profile=profile, period="all_time", limit=limit
    )


@router.put("/leaderboards/preferences", response_model=LeaderboardPreferenceResponse)
def update_leaderboard_preferences(
    payload: LeaderboardPreferenceUpdateRequest,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> LeaderboardPreferenceResponse:
    profile = _require_student_profile(db, current_user)
    return LeaderboardService(db).update_preference(profile, payload)


# ---------------------------------------------------------------------------
# Personalized Learning Recommendations
# ---------------------------------------------------------------------------


@router.get("/recommendations", response_model=list[StudentRecommendationResponse])
def list_student_recommendations(
    include_resolved: bool = Query(default=False),
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> list[StudentRecommendationResponse]:
    profile = _require_student_profile(db, current_user)
    return RecommendationService(db).refresh_and_list(
        profile, include_resolved=include_resolved
    )


@router.post("/recommendations/{rec_id}/complete", response_model=StudentRecommendationResponse)
def complete_recommendation(
    rec_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudentRecommendationResponse:
    profile = _require_student_profile(db, current_user)
    return RecommendationService(db).complete_recommendation(profile, rec_id)


@router.post("/recommendations/{rec_id}/dismiss", response_model=StudentRecommendationResponse)
def dismiss_recommendation(
    rec_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> StudentRecommendationResponse:
    profile = _require_student_profile(db, current_user)
    return RecommendationService(db).dismiss_recommendation(profile, rec_id)


@router.post(
    "/recommendations/{rec_id}/add-to-study-plan",
    response_model=RecommendationAddToPlanResponse,
)
def add_recommendation_to_study_plan(
    rec_id: uuid.UUID,
    current_user: User = Depends(require_student),
    db: Session = Depends(get_db),
) -> RecommendationAddToPlanResponse:
    profile = _require_student_profile(db, current_user)
    return RecommendationService(db).add_to_study_plan(profile, rec_id)


# ---------------------------------------------------------------------------
# Admin Gamification, Rules, Achievements, Transactions & Leaderboard Settings
# ---------------------------------------------------------------------------


@router.get("/admin/gamification/overview", response_model=AdminGamificationOverviewResponse)
def get_admin_gamification_overview(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminGamificationOverviewResponse:
    return GamificationService(db).get_admin_overview()


@router.get("/admin/gamification/rules", response_model=list[GamificationRuleResponse])
def list_admin_gamification_rules(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[GamificationRuleResponse]:
    return GamificationService(db).list_rules()


@router.post(
    "/admin/gamification/rules",
    response_model=GamificationRuleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_gamification_rule(
    payload: GamificationRuleCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> GamificationRuleResponse:
    return GamificationService(db).create_rule(payload, current_user)


@router.put("/admin/gamification/rules/{rule_id}", response_model=GamificationRuleResponse)
def update_admin_gamification_rule(
    rule_id: uuid.UUID,
    payload: GamificationRuleUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> GamificationRuleResponse:
    return GamificationService(db).update_rule(rule_id, payload, current_user)


@router.get("/admin/achievements", response_model=list[AchievementResponse])
def list_admin_achievements(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[AchievementResponse]:
    return GamificationService(db).list_achievements_admin()


@router.post(
    "/admin/achievements",
    response_model=AchievementResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_admin_achievement(
    payload: AchievementCreateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AchievementResponse:
    return GamificationService(db).create_achievement(payload, current_user)


@router.put("/admin/achievements/{achievement_id}", response_model=AchievementResponse)
def update_admin_achievement(
    achievement_id: uuid.UUID,
    payload: AchievementUpdateRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AchievementResponse:
    return GamificationService(db).update_achievement(achievement_id, payload, current_user)


@router.get("/admin/points-transactions", response_model=list[PointsTransactionResponse])
def list_admin_points_transactions(
    student_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=300),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> list[PointsTransactionResponse]:
    return GamificationService(db).list_transactions_admin(student_id=student_id, limit=limit)


@router.post(
    "/admin/points-transactions/{tx_id}/reverse",
    response_model=PointsTransactionResponse,
)
def reverse_admin_points_transaction(
    tx_id: uuid.UUID,
    payload: ReverseTransactionRequest,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> PointsTransactionResponse:
    return GamificationService(db).reverse_transaction(tx_id, payload, current_user)


@router.get(
    "/admin/leaderboard-settings",
    response_model=AdminLeaderboardSettingsSchema,
)
def get_admin_leaderboard_settings(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminLeaderboardSettingsSchema:
    return GamificationService(db).get_leaderboard_settings()


@router.put(
    "/admin/leaderboard-settings",
    response_model=AdminLeaderboardSettingsSchema,
)
def update_admin_leaderboard_settings(
    payload: AdminLeaderboardSettingsSchema,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AdminLeaderboardSettingsSchema:
    return GamificationService(db).update_leaderboard_settings(payload, current_user)
