from __future__ import annotations

from datetime import timedelta
from typing import Literal
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import utc_now
from app.models.gamification import (
    LeaderboardPreference,
    PointsTransaction,
    StudentAchievement,
    StudentStreak,
)
from app.models.student import StudentProfile
from app.repositories.gamification_repository import GamificationRepository
from app.schemas.gamification import (
    LeaderboardEntryResponse,
    LeaderboardPreferenceResponse,
    LeaderboardPreferenceUpdateRequest,
    LeaderboardResponse,
)
from app.services.gamification_service import (
    GamificationService,
    local_day_start_utc,
    to_local_date,
)


def _safe_display_name(full_name: str, custom_nickname: str | None) -> str:
    """Privacy-safe leaderboard label — NEVER returns an email address."""
    if custom_nickname and custom_nickname.strip() and "@" not in custom_nickname:
        return custom_nickname.strip()[:80]
    parts = [p for p in (full_name or "Student").strip().split() if p]
    if len(parts) >= 2:
        return f"{parts[0]} {parts[-1][0].upper()}."
    return parts[0] if parts else "Student"


class LeaderboardService:
    """Computes real, privacy-aware, academic-cohort-scoped leaderboards from points_transactions."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = GamificationRepository(db)
        self.gamification = GamificationService(db)

    def get_preference(self, profile: StudentProfile) -> LeaderboardPreferenceResponse:
        pref = self.repo.get_leaderboard_pref(profile.id)
        if pref is None:
            return LeaderboardPreferenceResponse(display_name=None, is_visible=True)
        return LeaderboardPreferenceResponse(
            display_name=pref.display_name, is_visible=pref.is_visible
        )

    def update_preference(
        self, profile: StudentProfile, payload: LeaderboardPreferenceUpdateRequest
    ) -> LeaderboardPreferenceResponse:
        cleaned_nick = (
            payload.display_name.strip()
            if payload.display_name and payload.display_name.strip()
            else None
        )
        if cleaned_nick and "@" in cleaned_nick:
            cleaned_nick = cleaned_nick.split("@")[0]

        pref = self.repo.get_leaderboard_pref(profile.id)
        if pref is None:
            pref = LeaderboardPreference(
                student_id=profile.id,
                display_name=cleaned_nick,
                is_visible=payload.is_visible,
            )
            self.db.add(pref)
        else:
            pref.display_name = cleaned_nick
            pref.is_visible = payload.is_visible
        self.db.commit()
        return LeaderboardPreferenceResponse(
            display_name=pref.display_name, is_visible=pref.is_visible
        )

    def get_leaderboard(
        self,
        *,
        profile: StudentProfile,
        period: Literal["weekly", "monthly", "all_time"],
        limit: int = 50,
    ) -> LeaderboardResponse:
        admin_cfg = self.gamification.get_leaderboard_settings()
        pref_resp = self.get_preference(profile)

        period_enabled = admin_cfg.leaderboard_enabled and (
            (period == "weekly" and admin_cfg.weekly_enabled)
            or (period == "monthly" and admin_cfg.monthly_enabled)
            or (period == "all_time" and admin_cfg.all_time_enabled)
        )

        board_name = profile.board.name if profile.board else ""
        class_name = profile.academic_class.name if profile.academic_class else ""
        session_name = profile.academic_session.name if profile.academic_session else None

        if not period_enabled:
            return LeaderboardResponse(
                period=period,
                board_name=board_name,
                class_name=class_name,
                session_name=session_name,
                leaderboard_enabled=False,
                total_participants=0,
                entries=[],
                current_student_entry=None,
                current_student_preference=pref_resp,
                notice="This leaderboard view is currently disabled by platform administrators.",
            )

        # Compute exact period cutoff in student's timezone (default Asia/Karachi)
        tz = self.gamification.get_student_timezone(profile.id)
        today_local = to_local_date(utc_now(), tz)
        since_utc = None
        if period == "weekly":
            week_start = today_local - timedelta(days=today_local.weekday())
            since_utc = local_day_start_utc(week_start, tz)
        elif period == "monthly":
            month_start = today_local.replace(day=1)
            since_utc = local_day_start_utc(month_start, tz)

        # Load students strictly in compatible academic cohort (board + class + session)
        cohort_stmt = (
            select(StudentProfile)
            .options(selectinload(StudentProfile.user))
            .where(
                StudentProfile.board_id == profile.board_id,
                StudentProfile.class_id == profile.class_id,
                StudentProfile.academic_session_id == profile.academic_session_id,
            )
        )
        cohort_profiles = list(self.db.scalars(cohort_stmt).all())
        cohort_ids = [p.id for p in cohort_profiles]
        if not cohort_ids:
            return LeaderboardResponse(
                period=period,
                board_name=board_name,
                class_name=class_name,
                session_name=session_name,
                leaderboard_enabled=True,
                total_participants=0,
                entries=[],
                current_student_entry=None,
                current_student_preference=pref_resp,
                notice="No active students found in this academic group yet.",
            )

        # Real points totals aggregated directly from points_transactions
        pts_stmt = (
            select(
                PointsTransaction.student_id,
                func.coalesce(func.sum(PointsTransaction.points), 0),
            )
            .where(PointsTransaction.student_id.in_(cohort_ids))
            .group_by(PointsTransaction.student_id)
        )
        if since_utc is not None:
            pts_stmt = pts_stmt.where(PointsTransaction.created_at >= since_utc)
        points_map: dict[uuid.UUID, int] = {
            row[0]: max(0, int(row[1])) for row in self.db.execute(pts_stmt).all()
        }

        prefs_map: dict[uuid.UUID, LeaderboardPreference] = {
            p.student_id: p
            for p in self.db.scalars(
                select(LeaderboardPreference).where(
                    LeaderboardPreference.student_id.in_(cohort_ids)
                )
            ).all()
        }
        ach_counts: dict[uuid.UUID, int] = {
            row[0]: int(row[1])
            for row in self.db.execute(
                select(
                    StudentAchievement.student_id,
                    func.count(StudentAchievement.id),
                )
                .where(StudentAchievement.student_id.in_(cohort_ids))
                .group_by(StudentAchievement.student_id)
            ).all()
        }
        streak_map: dict[uuid.UUID, int] = {
            row.student_id: row.current_streak
            for row in self.db.scalars(
                select(StudentStreak).where(StudentStreak.student_id.in_(cohort_ids))
            ).all()
        }

        # Filter strictly to visible participants with > 0 points OR current student if visible
        visible_rows: list[tuple[StudentProfile, int, LeaderboardPreference | None]] = []
        for sp in cohort_profiles:
            pref = prefs_map.get(sp.id)
            is_visible = pref.is_visible if pref is not None else True
            pts = points_map.get(sp.id, 0)
            if not is_visible:
                continue
            if pts > 0 or sp.id == profile.id:
                visible_rows.append((sp, pts, pref))

        # Sort by points desc, then achievements desc, then deterministic student_id
        visible_rows.sort(
            key=lambda r: (-r[1], -ach_counts.get(r[0].id, 0), str(r[0].id))
        )

        # Standard competition ranking for tied scores (1, 1, 3)
        ranked_entries: list[LeaderboardEntryResponse] = []
        current_entry: LeaderboardEntryResponse | None = None
        prev_pts: int | None = None
        current_rank = 0

        for idx, (sp, pts, pref) in enumerate(visible_rows, start=1):
            if prev_pts is None or pts < prev_pts:
                current_rank = idx
                prev_pts = pts
            entry = LeaderboardEntryResponse(
                rank=current_rank,
                student_id=sp.id,
                display_name=_safe_display_name(
                    sp.user.full_name if sp.user else "Student",
                    pref.display_name if pref else None,
                ),
                points=pts,
                achievements_count=ach_counts.get(sp.id, 0),
                current_streak=streak_map.get(sp.id, 0),
                is_current_student=(sp.id == profile.id),
            )
            ranked_entries.append(entry)
            if sp.id == profile.id:
                current_entry = entry

        # If current student hid themselves from public rankings, still return their private points summary
        if current_entry is None:
            my_pts = points_map.get(profile.id, 0)
            current_entry = LeaderboardEntryResponse(
                rank=0,
                student_id=profile.id,
                display_name=_safe_display_name(
                    profile.user.full_name if profile.user else "You",
                    pref_resp.display_name,
                ),
                points=my_pts,
                achievements_count=ach_counts.get(profile.id, 0),
                current_streak=streak_map.get(profile.id, 0),
                is_current_student=True,
            )

        total_participants = len(ranked_entries)
        notice: str | None = None
        if total_participants < admin_cfg.min_participants_to_display:
            return LeaderboardResponse(
                period=period,
                board_name=board_name,
                class_name=class_name,
                session_name=session_name,
                leaderboard_enabled=True,
                total_participants=total_participants,
                entries=[],
                current_student_entry=current_entry,
                current_student_preference=pref_resp,
                notice=(
                    f"Waiting for at least {admin_cfg.min_participants_to_display} visible participants "
                    "in your board and class before displaying public rankings."
                ),
            )
        if total_participants <= 2:
            notice = (
                f"Currently showing {total_participants} active student(s) in {board_name} ({class_name}). "
                "Rankings grow automatically as more classmates earn real learning points."
            )
        if not pref_resp.is_visible:
            notice = "Your profile is currently hidden from public rankings. Only you can see your personal score."

        return LeaderboardResponse(
            period=period,
            board_name=board_name,
            class_name=class_name,
            session_name=session_name,
            leaderboard_enabled=True,
            total_participants=total_participants,
            entries=ranked_entries[:limit],
            current_student_entry=current_entry,
            current_student_preference=pref_resp,
            notice=notice,
        )
