from __future__ import annotations

from datetime import datetime
from fractions import Fraction
import json
import math
import random
import re
from typing import Any
import unicodedata
import uuid

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.security import utc_now
from app.models.academic import Subject
from app.models.assessment import (
    Question,
    QuestionLanguage,
    QuestionType,
    StudentTopicPerformance,
    VerificationStatus,
)
from app.models.content import Book, Chapter, ContentAuditLog, ContentStatus
from app.models.funzone import (
    FunZoneActivity,
    FunZoneCategory,
    FunZoneContentPack,
    FunZoneGameSession,
    FunZonePackVerificationStatus,
    FunZoneSessionEvent,
    FunZoneSessionStatus,
)
from app.models.gamification import (
    Flashcard,
    FlashcardDeck,
    FlashcardMasteryStatus,
    FlashcardRating,
    FlashcardStatus,
    FlashcardVisibility,
    StudentFlashcardProgress,
)
from app.models.planner import ChapterProgressStatus, StudentChapterProgress
from app.models.student import PreferredLanguage, StudentProfile, StudyMedium
from app.models.user import User
from app.repositories.assessment_repository import ensure_utc
from app.repositories.gamification_repository import GamificationRepository
from app.schemas.funzone import (
    AdminFunZoneAnalyticsResponse,
    AdminFunZonePackCreateRequest,
    AdminFunZonePackResponse,
    AdminFunZonePackUpdateRequest,
    FunZoneAchievementSummaryItem,
    FunZoneActivityCardResponse,
    FunZoneActivityDetailResponse,
    FunZoneActivityStatItem,
    FunZoneBookOptionResponse,
    FunZoneCompleteRequest,
    FunZoneCompleteResponse,
    FunZoneContinueItemResponse,
    FunZoneDailyFeaturedResponse,
    FunZoneDashboardResponse,
    FunZoneEventRequest,
    FunZoneEventResponse,
    FunZoneHistoryItemResponse,
    FunZoneHistoryPageResponse,
    FunZonePackOptionResponse,
    FunZoneRecommendationItemResponse,
    FunZoneSessionCreateRequest,
    FunZoneSessionStateResponse,
    FunZoneStudentStatsResponse,
)
from app.schemas.gamification import FlashcardFavoriteRequest, FlashcardReviewRequest
from app.services.flashcard_service import FlashcardService
from app.services.funzone_seed import ensure_funzone_seeded
from app.services.gamification_service import GamificationService, to_local_date

URDU_FILLER_LETTERS = list("ابپتثجچحخدذرژسشصضطظعغفقکگلمنوہی")
ENGLISH_FILLER_LETTERS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")


def normalize_urdu_word(word: str) -> str:
    """Unicode NFC normalization removing zero-width joiners/spaces/harakat for reliable Urdu grid matching."""
    nfc = unicodedata.normalize("NFC", word.strip())
    cleaned = []
    for ch in nfc:
        if ch.isspace() or ch in {"\u200c", "\u200d", "\u200e", "\u200f", "\u0640"}:
            continue
        if unicodedata.category(ch) == "Mn":
            continue
        cleaned.append(ch)
    return "".join(cleaned)


def normalize_numeric_or_text(raw: str) -> str:
    txt = unicodedata.normalize("NFC", str(raw or "")).strip()
    txt = re.sub(r"^[a-zA-Z]\s*=\s*", "", txt)
    txt = txt.replace("−", "-").replace("×", "*").replace(",", "").strip()
    return txt


def answers_equivalent(submitted: str, expected: str) -> bool:
    """Checks exact text match OR equivalent numerical value (e.g. 1/2 == 0.5, x=5 == 5, -3.0 == -3)."""
    s_raw = unicodedata.normalize("NFC", str(submitted or "")).strip().lower()
    e_raw = unicodedata.normalize("NFC", str(expected or "")).strip().lower()
    if not s_raw:
        return False
    if s_raw == e_raw:
        return True
    s_norm = normalize_numeric_or_text(s_raw)
    e_norm = normalize_numeric_or_text(e_raw)
    if s_norm == e_norm:
        return True
    try:
        s_val = float(Fraction(s_norm)) if "/" in s_norm else float(s_norm)
        e_val = float(Fraction(e_norm)) if "/" in e_norm else float(e_norm)
        return math.isclose(s_val, e_val, rel_tol=1e-4, abs_tol=1e-4)
    except (ValueError, ZeroDivisionError):
        return False


def generate_word_hunt_grid(
    words_spec: list[dict[str, str]],
    *,
    is_urdu: bool,
    difficulty: str,
) -> dict[str, Any]:
    """Deterministically builds a valid English or Urdu Word Hunt letter grid with guaranteed placements."""
    size = 7 if difficulty == "easy" else (9 if difficulty == "medium" else 11)
    max_words = 4 if difficulty == "easy" else (5 if difficulty == "medium" else 6)
    chosen = words_spec[:max_words]

    # Ensure grid can accommodate the longest word cleanly
    normalized_entries: list[dict[str, Any]] = []
    for idx, entry in enumerate(chosen):
        raw_word = entry["word"].strip()
        letters = (
            list(normalize_urdu_word(raw_word))
            if is_urdu
            else list(re.sub(r"[^A-Z]", "", raw_word.upper()))
        )
        if not letters:
            continue
        size = max(size, len(letters) + 1)
        normalized_entries.append(
            {
                "id": f"w{idx + 1}",
                "word": raw_word,
                "normalized": "".join(letters),
                "letters": letters,
                "clue": entry.get("clue", ""),
            }
        )

    grid: list[list[str | None]] = [[None for _ in range(size)] for _ in range(size)]
    rng = random.Random()

    # Permitted directions:
    # Urdu: horizontal right-to-left (0, -1), horizontal left-to-right (0, 1), vertical down (1, 0)
    # English: horizontal (0, 1), vertical (1, 0), and diagonal (1, 1) on medium/hard
    if is_urdu:
        directions = [(0, -1), (1, 0), (0, 1)]
    elif difficulty == "easy":
        directions = [(0, 1), (1, 0)]
    else:
        directions = [(0, 1), (1, 0), (1, 1)]

    placed_words: list[dict[str, Any]] = []
    for item in normalized_entries:
        letters = item["letters"]
        wlen = len(letters)
        placed = False
        attempts = 0
        while not placed and attempts < 200:
            attempts += 1
            dr, dc = rng.choice(directions)
            r0 = rng.randint(0, size - 1)
            c0 = rng.randint(0, size - 1)
            r_end = r0 + dr * (wlen - 1)
            c_end = c0 + dc * (wlen - 1)
            if not (0 <= r_end < size and 0 <= c_end < size):
                continue
            coords = [(r0 + dr * i, c0 + dc * i) for i in range(wlen)]
            if all(grid[r][c] in (None, letters[i]) for i, (r, c) in enumerate(coords)):
                for i, (r, c) in enumerate(coords):
                    grid[r][c] = letters[i]
                placed_words.append(
                    {
                        "id": item["id"],
                        "word": item["word"],
                        "normalized": item["normalized"],
                        "clue": item["clue"],
                        "coords": [[r, c] for r, c in coords],
                    }
                )
                placed = True

        # Guaranteed deterministic row fallback if random attempts collided
        if not placed:
            for r in range(size):
                if all(grid[r][c] is None for c in range(wlen)):
                    coords = [(r, wlen - 1 - i) if is_urdu else (r, i) for i in range(wlen)]
                    for i, (rr, cc) in enumerate(coords):
                        grid[rr][cc] = letters[i]
                    placed_words.append(
                        {
                            "id": item["id"],
                            "word": item["word"],
                            "normalized": item["normalized"],
                            "clue": item["clue"],
                            "coords": [[rr, cc] for rr, cc in coords],
                        }
                    )
                    break

    fillers = URDU_FILLER_LETTERS if is_urdu else ENGLISH_FILLER_LETTERS
    final_grid = [
        [cell if cell is not None else rng.choice(fillers) for cell in row] for row in grid
    ]
    return {
        "size": size,
        "is_rtl": is_urdu,
        "grid": final_grid,
        "words": placed_words,
    }


def evaluate_science_simulation(experiment_key: str, controls: dict[str, Any]) -> dict[str, Any]:
    """Deterministic, scientifically accurate digital simulation rules for Virtual Science Lab."""
    if experiment_key == "circuit_builder":
        voltage = max(0.0, min(24.0, float(controls.get("voltage", 6))))
        resistance = max(1.0, min(20.0, float(controls.get("resistance", 3))))
        switch_closed = bool(controls.get("switch_closed", False))
        current = round(voltage / resistance, 2) if switch_closed else 0.0
        power = round(voltage * current, 2)
        brightness = min(100, int((current / 4.0) * 100)) if switch_closed else 0
        return {
            "switch_closed": switch_closed,
            "voltage_v": voltage,
            "resistance_ohm": resistance,
            "current_a": current,
            "power_w": power,
            "bulb_brightness_pct": brightness,
            "observation_en": (
                f"Circuit CLOSED: Current I = {voltage}V / {resistance}Ω = {current} A (Bulb {brightness}% bright)."
                if switch_closed
                else "Circuit OPEN: No complete path, so Current I = 0 A and bulb stays OFF."
            ),
            "observation_ur": (
                f"سرکٹ بند (ON) ہے: کرنٹ I = {voltage}V / {resistance}Ω = {current} A (بلب کی روشنی {brightness}%)۔"
                if switch_closed
                else "سرکٹ کھلا (OFF) ہے: راستہ مکمل نہ ہونے کی وجہ سے کرنٹ 0 A ہے اور بلب بند ہے۔"
            ),
        }

    if experiment_key == "magnet_explorer":
        left_pole = str(controls.get("left_pole", "N")).upper()
        right_pole = str(controls.get("right_pole", "S")).upper()
        distance_cm = max(1.0, min(10.0, float(controls.get("distance_cm", 3))))
        material = str(controls.get("material", "iron")).lower()
        magnetic_materials = {"iron", "steel", "nickel", "cobalt"}
        is_magnetic_material = material in magnetic_materials
        interaction = "attract" if left_pole != right_pole else "repel"
        force_units = round(100.0 / (distance_cm * distance_cm), 1)
        return {
            "left_pole": left_pole,
            "right_pole": right_pole,
            "distance_cm": distance_cm,
            "interaction": interaction,
            "force_units": force_units,
            "material": material,
            "material_attracted": is_magnetic_material,
            "observation_en": (
                f"Poles {left_pole}–{right_pole} {interaction.upper()} (relative force {force_units}). "
                f"{material.title()} is {'strongly ATTRACTED (magnetic)' if is_magnetic_material else 'NOT attracted (non-magnetic)'}."
            ),
            "observation_ur": (
                f"قطبین {left_pole}–{right_pole} ایک دوسرے کو {'کشش (Attract)' if interaction == 'attract' else 'دفع (Repel)'} کرتے ہیں (قوت: {force_units})۔ "
                f"مواد ({material}) {'مقناطیسی ہے اور کشش ہوتا ہے' if is_magnetic_material else 'غیر مقناطیسی ہے'}۔"
            ),
        }

    if experiment_key == "plant_growth":
        sunlight = max(0, min(100, int(controls.get("sunlight", 70))))
        water = max(0, min(100, int(controls.get("water", 65))))
        co2 = max(0, min(100, int(controls.get("co2", 65))))
        # Limiting factor model with realistic waterlogging penalty above 90%
        effective_water = water if water <= 85 else max(25, 170 - water)
        photo_rate = int(min(sunlight, effective_water, co2))
        height_cm = round(4.0 + (photo_rate / 100.0) * 26.0, 1)
        oxygen_bubbles = int(photo_rate / 10)
        health = "thriving" if photo_rate >= 65 else ("moderate" if photo_rate >= 30 else "wilting")
        return {
            "sunlight": sunlight,
            "water": water,
            "co2": co2,
            "photosynthesis_rate_pct": photo_rate,
            "oxygen_bubbles_per_min": oxygen_bubbles,
            "plant_height_cm": height_cm,
            "health": health,
            "observation_en": f"Photosynthesis rate: {photo_rate}% | O₂ bubbles: {oxygen_bubbles}/min | Height: {height_cm} cm ({health}).",
            "observation_ur": f"ضیائی تالیف کی شرح: {photo_rate}% | آکسیجن بلبلے: {oxygen_bubbles}/منٹ | قد: {height_cm} سینٹی میٹر۔",
        }

    if experiment_key == "states_of_matter":
        temp_c = max(-30, min(140, int(controls.get("temperature_c", 25))))
        if temp_c < 0:
            state_en, state_ur, motion_speed = "Solid (Ice)", "ٹھوس (برف)", 1
        elif temp_c < 100:
            state_en, state_ur, motion_speed = "Liquid (Water)", "مائع (پانی)", 3
        else:
            state_en, state_ur, motion_speed = "Gas (Steam)", "گیس (بھاپ)", 6
        return {
            "temperature_c": temp_c,
            "state": state_en.split()[0].lower(),
            "state_en": state_en,
            "state_ur": state_ur,
            "particle_speed": motion_speed,
            "observation_en": f"At {temp_c}°C, water is {state_en} (melting point 0°C, boiling point 100°C).",
            "observation_ur": f"{temp_c}°C پر پانی کی حالت {state_ur} ہے (نقطہ پگھلاؤ 0°C، نقطہ ابال 100°C)۔",
        }

    if experiment_key == "microscope_explorer":
        objective = int(controls.get("objective", 10))
        if objective not in (4, 10, 40):
            objective = 10
        focus = max(0, min(100, int(controls.get("focus", 50))))
        specimen = str(controls.get("specimen", "onion_cell"))
        target_focus = 50 if objective == 4 else (65 if objective == 10 else 80)
        blur_px = round(abs(focus - target_focus) * 0.14, 1)
        is_sharp = blur_px <= 1.2
        total_mag = 10 * objective
        return {
            "objective": objective,
            "total_magnification": total_mag,
            "focus": focus,
            "target_focus": target_focus,
            "blur_px": blur_px,
            "is_sharp": is_sharp,
            "specimen": specimen,
            "observation_en": (
                f"In sharp focus at {total_mag}× magnification! Organelles clearly visible."
                if is_sharp
                else f"Magnification {total_mag}× (blur {blur_px}px) — adjust focus wheel toward sharp clarity."
            ),
            "observation_ur": (
                f"{total_mag}× میگنیفیکیشن پر تصویر بالکل صاف ہے! خلیے کے حصے واضح نظر آ رہے ہیں۔"
                if is_sharp
                else f"میگنیفیکیشن {total_mag}× — تصویر صاف کرنے کے لیے فوکس وہیل گھمائیں۔"
            ),
        }

    # Safe Acid-Base Indicator Lab
    acid_drops = max(0, min(10, int(controls.get("acid_drops", 0))))
    base_drops = max(0, min(10, int(controls.get("base_drops", 0))))
    ph_val = max(1.0, min(13.0, round(7.0 + (base_drops - acid_drops) * 0.6, 1)))
    if ph_val < 6.5:
        nature_en, nature_ur, color_hex = "Acidic", "تیزابی (Acidic)", "#E65B45"
    elif ph_val > 7.5:
        nature_en, nature_ur, color_hex = "Basic / Alkaline", "اساسی (Basic)", "#5B44C6"
    else:
        nature_en, nature_ur, color_hex = "Neutral", "نیوٹرل (Neutral)", "#52C072"
    return {
        "acid_drops": acid_drops,
        "base_drops": base_drops,
        "ph": ph_val,
        "nature": nature_en.split()[0].lower(),
        "nature_en": nature_en,
        "nature_ur": nature_ur,
        "indicator_color": color_hex,
        "observation_en": f"Simulated solution pH = {ph_val} ({nature_en}). Balance acid and base drops for pH 7 neutralization.",
        "observation_ur": f"محلول کی pH قدر {ph_val} ({nature_ur}) ہے۔ نیوٹرل pH 7 کے لیے تیزاب اور اساس برابر کریں۔",
    }


class FunZoneEngineService:
    """Authoritative backend engine for SmartStudy AI FunZone across all 8 interactive activities."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.gam_repo = GamificationRepository(db)
        self.gamification = GamificationService(db)
        self.flashcards = FlashcardService(db)
        ensure_funzone_seeded(db)

    # ------------------------------------------------------------------
    # Language Resolution (Strictly separates Student Medium vs Interface)
    # ------------------------------------------------------------------

    @staticmethod
    def resolve_languages(
        profile: StudentProfile,
        *,
        requested_interface: str | None = None,
        requested_content: str | None = None,
        subject_name: str | None = None,
    ) -> tuple[str, str, str]:
        """Returns (student_medium, interface_language, content_language)."""
        student_medium = profile.medium.value if profile.medium else "english"
        interface_lang = requested_interface or (
            profile.preferred_language.value if profile.preferred_language else "english"
        )
        # Academic content defaults to the student's selected medium, or explicit English/Urdu toggle;
        # English subject ALWAYS stays in English.
        if subject_name and "english" in subject_name.lower():
            content_lang = "english"
        elif requested_content in ("english", "urdu"):
            content_lang = requested_content
        else:
            content_lang = "urdu" if student_medium == StudyMedium.URDU.value else "english"
        return student_medium, interface_lang, content_lang

    # ------------------------------------------------------------------
    # Dashboard & Catalogue
    # ------------------------------------------------------------------

    def get_dashboard(
        self, profile: StudentProfile, *, interface_language: str | None = None
    ) -> FunZoneDashboardResponse:
        student_medium, ui_lang, content_lang = self.resolve_languages(
            profile, requested_interface=interface_language
        )
        activities = list(
            self.db.scalars(
                select(FunZoneActivity)
                .where(FunZoneActivity.is_published.is_(True))
                .order_by(FunZoneActivity.display_order.asc())
            ).all()
        )
        sessions = list(
            self.db.scalars(
                select(FunZoneGameSession)
                .where(FunZoneGameSession.student_id == profile.id)
                .order_by(FunZoneGameSession.started_at.desc())
                .limit(200)
            ).all()
        )

        # Real gamification stats from shared GamificationService
        summary = self.gamification.get_summary(profile)
        completed_sessions = [s for s in sessions if s.status == FunZoneSessionStatus.COMPLETED]
        total_stars = sum(s.stars_earned for s in completed_sessions)
        avg_accuracy = (
            round(
                sum(s.accuracy for s in completed_sessions) / len(completed_sessions),
                1,
            )
            if completed_sessions
            else 0.0
        )

        cards: list[FunZoneActivityCardResponse] = []
        for act in activities:
            act_sessions = [s for s in sessions if s.activity_slug == act.slug]
            act_completed = [s for s in act_sessions if s.status == FunZoneSessionStatus.COMPLETED]
            active_sess = next(
                (
                    s
                    for s in act_sessions
                    if s.status in (FunZoneSessionStatus.IN_PROGRESS, FunZoneSessionStatus.PAUSED)
                ),
                None,
            )
            cards.append(
                FunZoneActivityCardResponse(
                    id=act.id,
                    slug=act.slug,
                    category=act.category,
                    title_en=act.title_en,
                    title_ur=act.title_ur,
                    description_en=act.description_en,
                    description_ur=act.description_ur,
                    instructions_en=act.instructions_en,
                    instructions_ur=act.instructions_ur,
                    icon=act.icon,
                    accent_color=act.accent_color,
                    default_difficulty=act.default_difficulty,
                    estimated_minutes=act.estimated_minutes,
                    supports_timer=act.supports_timer,
                    supports_textbook_scope=act.supports_textbook_scope,
                    supported_languages=json.loads(act.supported_languages_json or '["english","urdu"]'),
                    completed_count=len(act_completed),
                    best_accuracy=(
                        max(s.accuracy for s in act_completed) if act_completed else None
                    ),
                    best_stars=max((s.stars_earned for s in act_completed), default=0),
                    in_progress_session_id=active_sess.id if active_sess else None,
                )
            )

        continue_items = [
            FunZoneContinueItemResponse(
                session_id=s.id,
                activity_slug=s.activity_slug,
                title=s.title,
                status=s.status,
                current_stage=s.current_stage,
                total_stages=s.total_stages,
                score=s.score,
                max_score=s.max_score,
                content_language=s.content_language,
                started_at=s.started_at,
            )
            for s in sessions
            if s.status in (FunZoneSessionStatus.IN_PROGRESS, FunZoneSessionStatus.PAUSED)
        ][:4]

        # Deterministic Daily Featured Challenge rotates by local day over published activities
        tz = self.gamification.get_student_timezone(profile.id)
        today_local = to_local_date(utc_now(), tz)
        featured_act = activities[today_local.toordinal() % len(activities)] if activities else None
        featured_pack = (
            self.db.scalar(
                select(FunZoneContentPack)
                .where(
                    FunZoneContentPack.activity_slug == featured_act.slug,
                    FunZoneContentPack.is_published.is_(True),
                    FunZoneContentPack.verification_status
                    == FunZonePackVerificationStatus.VERIFIED,
                )
                .limit(1)
            )
            if featured_act
            else None
        )
        completed_featured_today = any(
            s.activity_slug == (featured_act.slug if featured_act else "")
            and s.status == FunZoneSessionStatus.COMPLETED
            and s.ended_at is not None
            and to_local_date(s.ended_at, tz) == today_local
            for s in completed_sessions
        )
        daily_featured = FunZoneDailyFeaturedResponse(
            activity_slug=featured_act.slug if featured_act else "memory_match",
            title_en=featured_act.title_en if featured_act else "Memory Match",
            title_ur=featured_act.title_ur if featured_act else "میموری میچ",
            description_en=featured_act.description_en if featured_act else "",
            description_ur=featured_act.description_ur if featured_act else "",
            content_pack_id=featured_pack.id if featured_pack else None,
            bonus_points=25,
            completed_today=completed_featured_today,
        )

        # Recent unlocked achievements
        unlocked_rows = self.gam_repo.list_student_achievements(profile.id)
        recent_ach = [
            FunZoneAchievementSummaryItem(
                code=sa.achievement.code,
                name=sa.achievement.name,
                description=sa.achievement.description,
                icon=sa.achievement.icon,
                unlocked_at=sa.unlocked_at,
                points_awarded=sa.points_awarded,
            )
            for sa in unlocked_rows[:4]
            if sa.achievement is not None
        ]

        student_name = profile.user.full_name if profile.user else "Student"
        return FunZoneDashboardResponse(
            student_name=student_name,
            student_medium=student_medium,
            interface_language=ui_lang,
            content_language=content_lang,
            total_points=summary.total_points,
            total_stars=total_stars,
            current_streak=summary.streak.current_streak,
            longest_streak=summary.streak.longest_streak,
            activities_completed=len(completed_sessions),
            average_accuracy=avg_accuracy,
            activities=cards,
            continue_playing=continue_items,
            recommended=self.get_zuno_recommendations(profile),
            daily_featured=daily_featured,
            recent_achievements=recent_ach,
        )

    def list_activities(
        self, profile: StudentProfile, *, category: FunZoneCategory | None = None
    ) -> list[FunZoneActivityCardResponse]:
        dash = self.get_dashboard(profile)
        if category is None:
            return dash.activities
        return [a for a in dash.activities if a.category == category]

    def get_activity_detail(
        self,
        profile: StudentProfile,
        slug: str,
        *,
        interface_language: str | None = None,
    ) -> FunZoneActivityDetailResponse:
        act = self.db.scalar(
            select(FunZoneActivity).where(
                FunZoneActivity.slug == slug, FunZoneActivity.is_published.is_(True)
            )
        )
        if act is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="FunZone activity not found."
            )

        dash = self.get_dashboard(profile, interface_language=interface_language)
        card = next(a for a in dash.activities if a.slug == slug)

        packs = list(
            self.db.scalars(
                select(FunZoneContentPack)
                .where(
                    FunZoneContentPack.activity_slug == slug,
                    FunZoneContentPack.is_published.is_(True),
                    FunZoneContentPack.verification_status
                    == FunZonePackVerificationStatus.VERIFIED,
                )
                .order_by(FunZoneContentPack.created_at.asc())
            ).all()
        )
        pack_options = [
            FunZonePackOptionResponse(
                id=p.id,
                code=p.code,
                title_en=p.title_en,
                title_ur=p.title_ur,
                description_en=p.description_en,
                description_ur=p.description_ur,
                difficulty=p.difficulty,
                is_general_brain_game=p.is_general_brain_game,
                subject_id=p.subject_id,
                book_id=p.book_id,
                chapter_id=p.chapter_id,
                source_reference=p.source_reference,
                source_page=p.source_page,
            )
            for p in packs
        ]

        # Student's approved books & chapters (for Math Sprint, Flashcard Arena, etc.)
        enrolled_subject_ids = [ss.subject_id for ss in profile.student_subjects]
        books_stmt = (
            select(Book)
            .options(selectinload(Book.chapters))
            .where(Book.status == ContentStatus.PUBLISHED, Book.class_id == profile.class_id)
        )
        if enrolled_subject_ids:
            books_stmt = books_stmt.where(Book.subject_id.in_(enrolled_subject_ids))
        books = list(self.db.scalars(books_stmt).all())
        if slug == "math_sprint":
            math_sub_ids = {
                s.id
                for s in self.db.scalars(select(Subject).where(Subject.class_id == profile.class_id)).all()
                if "math" in s.name.lower()
            }
            books = [b for b in books if b.subject_id in math_sub_ids] or books

        book_options = [
            FunZoneBookOptionResponse(
                id=b.id,
                title=b.title,
                subject_id=b.subject_id,
                chapters=[
                    {
                        "id": str(ch.id),
                        "chapter_number": ch.chapter_number,
                        "title": ch.title,
                    }
                    for ch in sorted(b.chapters, key=lambda x: x.chapter_number)
                ],
            )
            for b in books
        ]

        decks_out: list[dict[str, Any]] = []
        if slug == "flashcard_arena":
            decks = self.flashcards.list_decks_student(profile=profile)
            decks_out = [
                {
                    "id": str(d.id),
                    "title": d.title,
                    "subject_id": str(d.subject_id),
                    "subject_name": d.subject_name,
                    "total_cards": d.total_cards,
                    "due_cards": d.due_cards,
                    "mastered_cards": d.mastered_cards,
                }
                for d in decks
            ]

        return FunZoneActivityDetailResponse(
            activity=card,
            student_medium=dash.student_medium,
            interface_language=dash.interface_language,
            content_language=dash.content_language,
            packs=pack_options,
            books=book_options,
            flashcard_decks=decks_out,
            active_session_id=card.in_progress_session_id,
        )

    # ------------------------------------------------------------------
    # Zuno Real-Data Recommendations (Never invents fake weak topics!)
    # ------------------------------------------------------------------

    def get_zuno_recommendations(
        self, profile: StudentProfile
    ) -> list[FunZoneRecommendationItemResponse]:
        recs: list[FunZoneRecommendationItemResponse] = []

        # 1. Unfinished adventure / game session to resume
        unfinished = self.db.scalar(
            select(FunZoneGameSession)
            .where(
                FunZoneGameSession.student_id == profile.id,
                FunZoneGameSession.status.in_(
                    [FunZoneSessionStatus.IN_PROGRESS, FunZoneSessionStatus.PAUSED]
                ),
            )
            .order_by(FunZoneGameSession.started_at.desc())
            .limit(1)
        )
        if unfinished is not None:
            recs.append(
                FunZoneRecommendationItemResponse(
                    id=f"resume-{unfinished.id}",
                    activity_slug=unfinished.activity_slug,
                    title_en=f"Continue: {unfinished.title}",
                    title_ur=f"جاری رکھیں: {unfinished.title}",
                    reason_en=f"You have saved progress ({unfinished.current_stage}/{unfinished.total_stages} stages). Resume right where you left off!",
                    reason_ur=f"آپ کی پیش رفت محفوظ ہے ({unfinished.current_stage}/{unfinished.total_stages})۔ وہیں سے دوبارہ شروع کریں!",
                    cta_en="Resume Session",
                    cta_ur="دوبارہ شروع کریں",
                    priority="high",
                    resume_session_id=unfinished.id,
                )
            )

        # 2. Real weak topic from verified quiz performance (only when >= 2 questions attempted and < 65% accuracy)
        weak_tp = self.db.scalar(
            select(StudentTopicPerformance)
            .where(
                StudentTopicPerformance.student_id == profile.id,
                StudentTopicPerformance.total_attempted >= 2,
                StudentTopicPerformance.accuracy_percentage < 65.0,
            )
            .order_by(StudentTopicPerformance.accuracy_percentage.asc())
            .limit(1)
        )
        if weak_tp is not None:
            subj = self.db.get(Subject, weak_tp.subject_id)
            subj_name = subj.name if subj else "your syllabus"
            target_slug = (
                "math_sprint" if subj and "math" in subj.name.lower() else "memory_match"
            )
            recs.append(
                FunZoneRecommendationItemResponse(
                    id=f"weak-{weak_tp.id}",
                    activity_slug=target_slug,
                    title_en=f"Strengthen {subj_name} ({round(weak_tp.accuracy_percentage)}% accuracy)",
                    title_ur=f"{subj_name} کی مشق بہتر بنائیں ({round(weak_tp.accuracy_percentage)}%)",
                    reason_en="Based on your recent quiz results, a short interactive drill will boost mastery here.",
                    reason_ur="آپ کے حالیہ کوئز نتائج کی بنیاد پر یہ مختصر گیم آپ کی تیاری مضبوط کرے گی۔",
                    cta_en="Practice Now",
                    cta_ur="مشق شروع کریں",
                    priority="high",
                    subject_id=weak_tp.subject_id,
                )
            )

        # 3. Difficult flashcards due for review
        difficult_fc_count = self.db.scalar(
            select(func.count())
            .select_from(StudentFlashcardProgress)
            .where(
                StudentFlashcardProgress.student_id == profile.id,
                StudentFlashcardProgress.difficulty_rating.in_(
                    [FlashcardRating.AGAIN, FlashcardRating.DIFFICULT]
                ),
            )
        ) or 0
        if difficult_fc_count > 0:
            recs.append(
                FunZoneRecommendationItemResponse(
                    id="fc-difficult",
                    activity_slug="flashcard_arena",
                    title_en=f"Review {difficult_fc_count} Tough Flashcards",
                    title_ur=f"{difficult_fc_count} مشکل فلیش کارڈز دہرائیں",
                    reason_en="Zuno prioritized the cards you rated difficult so they stick before exams.",
                    reason_ur="زونو نے آپ کے مشکل فلیش کارڈز دوبارہ مشق کے لیے تیار رکھے ہیں۔",
                    cta_en="Open Flashcard Arena",
                    cta_ur="فلیش کارڈز کھولیں",
                    priority="medium",
                )
            )

        # 4. Suggest an unexplored FunZone activity (honest, non-fabricated onboarding guidance)
        played_slugs = {
            row[0]
            for row in self.db.execute(
                select(FunZoneGameSession.activity_slug).where(
                    FunZoneGameSession.student_id == profile.id
                )
            ).all()
        }
        for fallback_slug, t_en, t_ur, r_en, r_ur in [
            (
                "science_lab",
                "Try Virtual Science Lab",
                "ورچوئل سائنس لیب آزمائیں",
                "Experiment safely with Ohm's Law circuits, magnets, and states of matter.",
                "اوہم کے قانون، مقناطیس اور مادے کی حالتوں کے محفوظ تجربات کریں۔",
            ),
            (
                "label_diagram",
                "Master a Verified Diagram",
                "تصدیق شدہ ڈایاگرام پر نام لگائیں",
                "Label Plant Cell, Electric Circuit, or Atomic Structure to lock in visual concepts.",
                "پودے کے خلیے، برقی سرکٹ یا ایٹمی ماڈل کے حصوں کی شناخت کریں۔",
            ),
            (
                "treasure_hunt",
                "Start The Lost Science Treasure",
                "گمشدہ سائنسی خزانے کا سفر شروع کریں",
                "Solve 5 connected syllabus checkpoints to unlock the final treasure vault.",
                "5 دلچسپ نصابی مراحل مکمل کر کے سائنسی خزانہ کھولیں۔",
            ),
        ]:
            if len(recs) >= 3:
                break
            if fallback_slug not in played_slugs:
                recs.append(
                    FunZoneRecommendationItemResponse(
                        id=f"explore-{fallback_slug}",
                        activity_slug=fallback_slug,
                        title_en=t_en,
                        title_ur=t_ur,
                        reason_en=r_en,
                        reason_ur=r_ur,
                        cta_en="Play Now",
                        cta_ur="کھیلیں",
                        priority="low",
                    )
                )

        return recs[:4]

    # ------------------------------------------------------------------
    # Shared Session Creation (All 8 Activities)
    # ------------------------------------------------------------------

    def create_session(
        self, profile: StudentProfile, payload: FunZoneSessionCreateRequest
    ) -> FunZoneSessionStateResponse:
        act = self.db.scalar(
            select(FunZoneActivity).where(
                FunZoneActivity.slug == payload.activity_slug,
                FunZoneActivity.is_published.is_(True),
            )
        )
        if act is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="FunZone activity not found."
            )

        subject = self.db.get(Subject, payload.subject_id) if payload.subject_id else None
        student_medium, ui_lang, content_lang = self.resolve_languages(
            profile,
            requested_interface=payload.interface_language,
            requested_content=payload.content_language,
            subject_name=subject.name if subject else None,
        )
        is_urdu = content_lang == "urdu"

        # Build server-authoritative game state per activity
        pack: FunZoneContentPack | None = None
        if payload.content_pack_id is not None:
            pack = self.db.scalar(
                select(FunZoneContentPack).where(
                    FunZoneContentPack.id == payload.content_pack_id,
                    FunZoneContentPack.activity_slug == payload.activity_slug,
                    FunZoneContentPack.is_published.is_(True),
                    FunZoneContentPack.verification_status
                    == FunZonePackVerificationStatus.VERIFIED,
                )
            )
            if pack is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Selected verified FunZone content pack was not found.",
                )

        if pack is None and payload.activity_slug in {
            "memory_match",
            "puzzle_master",
            "word_hunt",
            "label_diagram",
            "treasure_hunt",
            "science_lab",
        }:
            pack = self._select_default_pack(
                activity_slug=payload.activity_slug,
                difficulty=payload.difficulty,
                subject_id=payload.subject_id,
            )
            if pack is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No verified content pack is published for this activity yet. Please contact your administrator.",
                )

        server_payload: dict[str, Any] = {}
        progress_state: dict[str, Any] = {}
        total_stages = 1
        max_score = 100
        title = act.title_ur if is_urdu else act.title_en
        resolved_book_id = payload.book_id or (pack.book_id if pack else None)
        resolved_chapter_id = payload.chapter_id or (pack.chapter_id if pack else None)
        resolved_subject_id = payload.subject_id or (pack.subject_id if pack else None)

        if payload.activity_slug == "memory_match":
            assert pack is not None
            raw = json.loads(pack.content_json or "{}")
            pairs = list(raw.get("pairs", []))
            pair_limit = 4 if payload.difficulty == "easy" else (5 if payload.difficulty == "medium" else 6)
            selected_pairs = pairs[: min(len(pairs), pair_limit)]
            cards: list[dict[str, Any]] = []
            for pair in selected_pairs:
                cards.append(
                    {
                        "card_id": f"{pair['id']}_L",
                        "pair_id": pair["id"],
                        "side": "left",
                        "text": pair["left_ur"] if is_urdu else pair["left_en"],
                    }
                )
                cards.append(
                    {
                        "card_id": f"{pair['id']}_R",
                        "pair_id": pair["id"],
                        "side": "right",
                        "text": pair["right_ur"] if is_urdu else pair["right_en"],
                    }
                )
            random.shuffle(cards)
            title = pack.title_ur if is_urdu else pack.title_en
            total_stages = len(selected_pairs)
            max_score = len(selected_pairs) * 20
            server_payload = {
                "cards": cards,
                "pairs": selected_pairs,
                "match_type": raw.get("match_type", "term_and_definition"),
                "is_general_brain_game": pack.is_general_brain_game,
                "source_reference": pack.source_reference,
                "source_page": pack.source_page,
            }
            progress_state = {
                "matched_pair_ids": [],
                "matched_card_ids": [],
                "attempts": 0,
                "correct_matches": 0,
            }

        elif payload.activity_slug == "puzzle_master":
            assert pack is not None
            raw = json.loads(pack.content_json or "{}")
            puzzles = list(raw.get("puzzles", []))
            title = pack.title_ur if is_urdu else pack.title_en
            total_stages = len(puzzles)
            max_score = total_stages * 20
            server_payload = {
                "puzzles": puzzles,
                "is_general_brain_game": pack.is_general_brain_game,
                "source_reference": pack.source_reference,
            }
            progress_state = {
                "answered_ids": [],
                "results": {},
                "correct_count": 0,
            }

        elif payload.activity_slug == "word_hunt":
            assert pack is not None
            raw = json.loads(pack.content_json or "{}")
            word_list = raw.get("words_ur", []) if is_urdu else raw.get("words_en", [])
            grid_data = generate_word_hunt_grid(
                word_list, is_urdu=is_urdu, difficulty=payload.difficulty
            )
            title = pack.title_ur if is_urdu else pack.title_en
            total_stages = len(grid_data["words"])
            max_score = total_stages * 20
            server_payload = {
                **grid_data,
                "is_general_brain_game": pack.is_general_brain_game,
                "source_reference": pack.source_reference,
            }
            progress_state = {
                "found_word_ids": [],
                "found_cells": {},
                "attempts": 0,
            }

        elif payload.activity_slug == "math_sprint":
            # STRICT TEXTBOOK / VERIFIED QUESTION BANK ONLY (No unrestricted LLM fallback!)
            math_sub = self._resolve_math_subject(profile, payload.subject_id)
            if math_sub is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No Mathematics subject is available for your class yet.",
                )
            resolved_subject_id = math_sub.id
            questions_pool = self._load_verified_math_questions(
                profile=profile,
                subject_id=math_sub.id,
                chapter_id=payload.chapter_id,
                difficulty=payload.difficulty,
                content_lang=content_lang,
            )
            if not questions_pool:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=(
                        "اس باب کے لیے ابھی کوئی تصدیق شدہ ریاضی کے نصابی سوالات دستیاب نہیں ہیں۔ براہ کرم دوسرا باب منتخب کریں یا ایڈمن سے رابطہ کریں۔"
                        if is_urdu
                        else "No verified mathematics textbook questions are available for this chapter yet. Please try another chapter or contact your administrator."
                    ),
                )
            random.shuffle(questions_pool)
            chosen_qs = questions_pool[: min(len(questions_pool), payload.question_count)]
            q_records: list[dict[str, Any]] = []
            for q in chosen_qs:
                opts = [
                    {"key": o.option_label, "text": o.option_text, "is_correct": o.is_correct}
                    for o in sorted(q.options, key=lambda x: x.display_order)
                ]
                correct_opt = next((o for o in opts if o["is_correct"]), None)
                correct_ans = (
                    correct_opt["text"]
                    if correct_opt is not None
                    else (q.correct_answer or "")
                )
                q_records.append(
                    {
                        "id": str(q.id),
                        "question_type": q.question_type.value,
                        "prompt": q.question_text,
                        "options": [{"key": o["key"], "text": o["text"]} for o in opts],
                        "correct_option_key": correct_opt["key"] if correct_opt else None,
                        "correct_answer": correct_ans,
                        "explanation": q.explanation or "",
                        "book_id": str(q.source_book_id) if q.source_book_id else (str(resolved_book_id) if resolved_book_id else None),
                        "chapter_id": str(q.chapter_id) if q.chapter_id else None,
                        "source_page": q.source_page,
                        "verification_status": q.verification_status.value,
                    }
                )
            title = (
                f"میتھ سپرنٹ — {math_sub.name}" if is_urdu else f"Math Sprint — {math_sub.name}"
            )
            total_stages = len(q_records)
            max_score = total_stages * 20
            server_payload = {
                "questions": q_records,
                "is_general_brain_game": False,
                "source_reference": f"Verified Punjab Board Mathematics Question Bank ({math_sub.name})",
            }
            progress_state = {
                "answered_ids": [],
                "results": {},
                "correct_count": 0,
            }

        elif payload.activity_slug == "label_diagram":
            assert pack is not None
            raw = json.loads(pack.content_json or "{}")
            markers = list(raw.get("markers", []))
            shuffled_labels = [
                {
                    "label_id": m["id"],
                    "text": m["label_ur"] if is_urdu else m["label_en"],
                }
                for m in markers
            ]
            random.shuffle(shuffled_labels)
            title = pack.title_ur if is_urdu else pack.title_en
            total_stages = len(markers)
            max_score = total_stages * 20
            server_payload = {
                "diagram_key": raw.get("diagram_key", "plant_cell"),
                "asset_url": pack.asset_url,
                "markers": markers,
                "label_tray": shuffled_labels,
                "is_general_brain_game": pack.is_general_brain_game,
                "source_reference": pack.source_reference,
                "source_page": pack.source_page,
            }
            progress_state = {
                "placements": {},  # marker_id -> label_id
                "verified_markers": {},
                "checked": False,
            }

        elif payload.activity_slug == "flashcard_arena":
            decks = self.flashcards.list_decks_student(
                profile=profile,
                subject_id=None if payload.deck_id else payload.subject_id,
            )
            if not decks and payload.subject_id is not None:
                decks = self.flashcards.list_decks_student(profile=profile)
            chosen_deck_summary = (
                next((d for d in decks if d.id == payload.deck_id), None)
                if payload.deck_id
                else (decks[0] if decks else None)
            )
            if chosen_deck_summary is None and decks:
                chosen_deck_summary = decks[0]
            if chosen_deck_summary is None:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="No approved flashcard decks are available for your selected subject yet.",
                )
            deck_detail = self.flashcards.get_deck_student(
                profile=profile, deck_id=chosen_deck_summary.id
            )
            cards_list = list(deck_detail.cards)
            if payload.review_difficult_only:
                diff_cards = [
                    c
                    for c in cards_list
                    if c.difficulty_rating in (FlashcardRating.AGAIN, FlashcardRating.DIFFICULT)
                    or c.mastery_status in (FlashcardMasteryStatus.NEW, FlashcardMasteryStatus.LEARNING)
                ]
                if diff_cards:
                    cards_list = diff_cards
            if not cards_list:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="This flashcard deck has no published cards yet.",
                )
            title = deck_detail.title
            resolved_subject_id = deck_detail.subject_id
            total_stages = len(cards_list)
            max_score = total_stages * 20
            server_payload = {
                "deck_id": str(deck_detail.id),
                "deck_title": deck_detail.title,
                "cards": [
                    {
                        "id": str(c.id),
                        "question": c.question,
                        "answer": c.answer,
                        "explanation": c.explanation,
                        "source_reference": c.source_reference,
                        "source_page": c.source_page,
                        "is_favorite": c.is_favorite,
                        "mastery_status": c.mastery_status.value,
                    }
                    for c in cards_list
                ],
                "is_general_brain_game": False,
                "source_reference": f"Verified Flashcard Deck: {deck_detail.title}",
            }
            progress_state = {
                "reviewed_ids": [],
                "ratings": {},
                "favorites": [str(c.id) for c in cards_list if c.is_favorite],
                "known_count": 0,
            }

        elif payload.activity_slug == "treasure_hunt":
            assert pack is not None
            raw = json.loads(pack.content_json or "{}")
            stages = list(raw.get("stages", []))
            title = pack.title_ur if is_urdu else pack.title_en
            total_stages = len(stages)
            max_score = total_stages * 25
            server_payload = {
                "mission_theme": raw.get("mission_theme", "island_expedition"),
                "treasure_title": (
                    raw.get("treasure_title_ur") if is_urdu else raw.get("treasure_title_en")
                ),
                "stages": stages,
                "is_general_brain_game": pack.is_general_brain_game,
                "source_reference": pack.source_reference,
            }
            progress_state = {
                "unlocked_stage": 1,
                "cleared_stages": [],
                "stage_attempts": {},
                "treasure_unlocked": False,
            }

        elif payload.activity_slug == "science_lab":
            assert pack is not None
            raw = json.loads(pack.content_json or "{}")
            exp_key = raw.get("experiment_key", "circuit_builder")
            initial_controls = self._default_lab_controls(exp_key)
            initial_sim = evaluate_science_simulation(exp_key, initial_controls)
            title = pack.title_ur if is_urdu else pack.title_en
            total_stages = 2  # Stage 1: Interactive simulation exploration, Stage 2: Assessment check
            max_score = 100
            server_payload = {
                "experiment_key": exp_key,
                "objectives": raw.get("objectives_ur", []) if is_urdu else raw.get("objectives_en", []),
                "assessment": raw.get("assessment", {}),
                "is_general_brain_game": pack.is_general_brain_game,
                "source_reference": pack.source_reference,
            }
            progress_state = {
                "controls": initial_controls,
                "simulation": initial_sim,
                "experiments_run": 0,
                "assessment_answered": False,
                "assessment_correct": False,
            }

        time_limit = (
            payload.time_limit_seconds
            if payload.is_timed and payload.time_limit_seconds
            else (act.estimated_minutes * 60 if payload.is_timed else None)
        )

        session = FunZoneGameSession(
            student_id=profile.id,
            activity_id=act.id,
            activity_slug=act.slug,
            content_pack_id=pack.id if pack else None,
            board_id=profile.board_id,
            class_id=profile.class_id,
            subject_id=resolved_subject_id,
            book_id=resolved_book_id,
            chapter_id=resolved_chapter_id,
            student_medium=student_medium,
            interface_language=ui_lang,
            content_language=content_lang,
            difficulty=payload.difficulty,
            is_timed=payload.is_timed,
            time_limit_seconds=time_limit,
            status=FunZoneSessionStatus.IN_PROGRESS,
            score=0,
            max_score=max_score,
            accuracy=0.0,
            stars_earned=0,
            points_awarded=0,
            hints_used=0,
            max_hints=3,
            current_stage=0,
            total_stages=total_stages,
            title=title,
            payload_json=json.dumps(server_payload, ensure_ascii=False),
            progress_state_json=json.dumps(progress_state, ensure_ascii=False),
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return self._serialize_session(session)

    # ------------------------------------------------------------------
    # Session Retrieval & Ownership Enforcement
    # ------------------------------------------------------------------

    def get_session(
        self, profile: StudentProfile, session_id: uuid.UUID
    ) -> FunZoneSessionStateResponse:
        session = self._load_owned_session(profile, session_id)
        return self._serialize_session(session)

    # ------------------------------------------------------------------
    # Authoritative Server-Side Event Submission (Idempotent!)
    # ------------------------------------------------------------------

    def submit_event(
        self,
        profile: StudentProfile,
        session_id: uuid.UUID,
        req: FunZoneEventRequest,
    ) -> FunZoneEventResponse:
        session = self._load_owned_session(profile, session_id)

        # Idempotent duplicate event guard
        existing_evt = self.db.scalar(
            select(FunZoneSessionEvent).where(
                FunZoneSessionEvent.session_id == session.id,
                FunZoneSessionEvent.event_key == req.event_key,
            )
        )
        if existing_evt is not None:
            return FunZoneEventResponse(
                session_id=session.id,
                event_key=req.event_key,
                duplicate=True,
                is_correct=existing_evt.is_correct,
                points_delta=existing_evt.points_delta,
                feedback=json.loads(existing_evt.feedback_json or "{}"),
                session=self._serialize_session(session),
            )

        if session.status == FunZoneSessionStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="This game session is already completed.",
            )

        # Enforce server-side timer expiration when timed
        if session.is_timed and session.time_limit_seconds is not None:
            elapsed = int((utc_now() - ensure_utc(session.started_at)).total_seconds())
            if elapsed > session.time_limit_seconds + 5 and req.event_type not in {"pause", "resume"}:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Timer expired for this timed session. Please finalize to view your results.",
                )

        srv = json.loads(session.payload_json or "{}")
        prog = json.loads(session.progress_state_json or "{}")
        is_urdu = session.content_language == "urdu"
        is_correct: bool | None = None
        points_delta = 0
        feedback: dict[str, Any] = {}

        # Pause / Resume
        if req.event_type == "pause":
            session.status = FunZoneSessionStatus.PAUSED
            feedback = {"message": "Session paused" if not is_urdu else "سیشن روک دیا گیا ہے"}
        elif req.event_type == "resume":
            session.status = FunZoneSessionStatus.IN_PROGRESS
            feedback = {"message": "Session resumed" if not is_urdu else "سیشن دوبارہ شروع ہو گیا ہے"}
        elif req.event_type == "hint":
            if session.hints_used >= session.max_hints:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No Zuno hints remaining for this session.",
                )
            session.hints_used += 1
            feedback = self._generate_hint(session.activity_slug, srv, prog, req.payload, is_urdu)
        else:
            is_correct, points_delta, feedback = self._evaluate_activity_event(
                profile=profile,
                session=session,
                event_type=req.event_type,
                ev_payload=req.payload,
                srv=srv,
                prog=prog,
                is_urdu=is_urdu,
            )

        session.score = max(0, min(session.max_score, session.score + points_delta))
        session.progress_state_json = json.dumps(prog, ensure_ascii=False)
        session.time_taken_seconds = max(
            session.time_taken_seconds,
            int((utc_now() - ensure_utc(session.started_at)).total_seconds()),
        )

        evt = FunZoneSessionEvent(
            session_id=session.id,
            event_key=req.event_key,
            event_type=req.event_type,
            payload_json=json.dumps(req.payload, ensure_ascii=False),
            is_correct=is_correct,
            points_delta=points_delta,
            feedback_json=json.dumps(feedback, ensure_ascii=False),
        )
        self.db.add(evt)
        self.db.commit()
        self.db.refresh(session)

        return FunZoneEventResponse(
            session_id=session.id,
            event_key=req.event_key,
            duplicate=False,
            is_correct=is_correct,
            points_delta=points_delta,
            feedback=feedback,
            session=self._serialize_session(session),
        )

    # ------------------------------------------------------------------
    # Authoritative Server-Side Session Completion & Idempotent Rewards
    # ------------------------------------------------------------------

    def complete_session(
        self,
        profile: StudentProfile,
        session_id: uuid.UUID,
        req: FunZoneCompleteRequest | None = None,
    ) -> FunZoneCompleteResponse:
        session = self._load_owned_session(profile, session_id)
        if session.status == FunZoneSessionStatus.COMPLETED and session.reward_claimed:
            gam_summary = self.gamification.get_summary(profile)
            return FunZoneCompleteResponse(
                session=self._serialize_session(session),
                already_completed=True,
                newly_unlocked_achievements=[],
                total_student_points=gam_summary.total_points,
                current_streak=gam_summary.streak.current_streak,
            )

        now = utc_now()
        elapsed = int((now - ensure_utc(session.started_at)).total_seconds())
        if req and req.time_taken_seconds is not None:
            session.time_taken_seconds = min(elapsed + 5, max(1, req.time_taken_seconds))
        else:
            session.time_taken_seconds = max(1, elapsed)

        # Compute authoritative accuracy & stars
        accuracy = round(
            (session.score / session.max_score) * 100.0 if session.max_score > 0 else 0.0,
            1,
        )
        accuracy = max(0.0, min(100.0, accuracy))
        stars = 3 if accuracy >= 85 else (2 if accuracy >= 55 else (1 if accuracy >= 25 else 0))

        # Award authoritative points via shared GamificationService (idempotent!)
        base_pts = 20
        rule = self.gam_repo.get_rule_by_activity_type("funzone_session_complete")
        if rule and rule.is_active:
            base_pts = rule.points
        earned_pts = max(5, round(base_pts * (0.4 + 0.6 * (accuracy / 100.0)))) if accuracy > 0 else 5

        awarded = self.gamification.award_points(
            student_id=profile.id,
            rule_activity_type="funzone_session_complete",
            source_type=f"funzone_{session.activity_slug}",
            source_id=str(session.id),
            idempotency_key=f"funzone:complete:{session.id}",
            description=f"Completed FunZone {session.title} ({accuracy}% accuracy)",
            override_points=earned_pts,
        )
        self.gamification.record_learning_event(
            student_id=profile.id,
            activity_type=f"funzone_{session.activity_slug}",
            source_id=str(session.id),
            metadata={"accuracy": accuracy, "stars": stars, "slug": session.activity_slug},
        )

        session.accuracy = accuracy
        session.stars_earned = stars
        session.points_awarded = awarded
        session.status = FunZoneSessionStatus.COMPLETED
        session.ended_at = now
        session.reward_claimed = True
        session.summary_json = json.dumps(
            {
                "score": session.score,
                "max_score": session.max_score,
                "accuracy": accuracy,
                "stars_earned": stars,
                "points_awarded": awarded,
                "hints_used": session.hints_used,
                "time_taken_seconds": session.time_taken_seconds,
            }
        )
        self.db.commit()

        unlocked = self.gamification.evaluate_achievements(profile.id, commit=True)
        self.db.refresh(session)
        gam_summary = self.gamification.get_summary(profile)

        return FunZoneCompleteResponse(
            session=self._serialize_session(session),
            already_completed=False,
            newly_unlocked_achievements=[a.name for a in unlocked],
            total_student_points=gam_summary.total_points,
            current_streak=gam_summary.streak.current_streak,
        )

    # ------------------------------------------------------------------
    # History & Stats
    # ------------------------------------------------------------------

    def get_history(
        self,
        profile: StudentProfile,
        *,
        activity_slug: str | None = None,
        page: int = 1,
        page_size: int = 12,
    ) -> FunZoneHistoryPageResponse:
        stmt = select(FunZoneGameSession).where(FunZoneGameSession.student_id == profile.id)
        count_stmt = (
            select(func.count())
            .select_from(FunZoneGameSession)
            .where(FunZoneGameSession.student_id == profile.id)
        )
        if activity_slug:
            stmt = stmt.where(FunZoneGameSession.activity_slug == activity_slug)
            count_stmt = count_stmt.where(FunZoneGameSession.activity_slug == activity_slug)

        total = int(self.db.scalar(count_stmt) or 0)
        offset = (page - 1) * page_size
        rows = list(
            self.db.scalars(
                stmt.order_by(FunZoneGameSession.started_at.desc()).offset(offset).limit(page_size)
            ).all()
        )
        return FunZoneHistoryPageResponse(
            items=[
                FunZoneHistoryItemResponse(
                    session_id=r.id,
                    activity_slug=r.activity_slug,
                    title=r.title,
                    status=r.status,
                    difficulty=r.difficulty,
                    content_language=r.content_language,
                    score=r.score,
                    max_score=r.max_score,
                    accuracy=r.accuracy,
                    stars_earned=r.stars_earned,
                    points_awarded=r.points_awarded,
                    time_taken_seconds=r.time_taken_seconds,
                    started_at=r.started_at,
                    ended_at=r.ended_at,
                )
                for r in rows
            ],
            total=total,
            page=page,
            page_size=page_size,
            has_more=(offset + len(rows)) < total,
        )

    def get_student_stats(self, profile: StudentProfile) -> FunZoneStudentStatsResponse:
        activities = list(
            self.db.scalars(
                select(FunZoneActivity).order_by(FunZoneActivity.display_order.asc())
            ).all()
        )
        sessions = list(
            self.db.scalars(
                select(FunZoneGameSession).where(FunZoneGameSession.student_id == profile.id)
            ).all()
        )
        completed = [s for s in sessions if s.status == FunZoneSessionStatus.COMPLETED]
        by_act: list[FunZoneActivityStatItem] = []
        for act in activities:
            act_all = [s for s in sessions if s.activity_slug == act.slug]
            act_done = [s for s in act_all if s.status == FunZoneSessionStatus.COMPLETED]
            by_act.append(
                FunZoneActivityStatItem(
                    activity_slug=act.slug,
                    title_en=act.title_en,
                    title_ur=act.title_ur,
                    sessions_played=len(act_all),
                    sessions_completed=len(act_done),
                    best_accuracy=max((s.accuracy for s in act_done), default=0.0),
                    total_stars=sum(s.stars_earned for s in act_done),
                    total_points=sum(s.points_awarded for s in act_done),
                )
            )
        return FunZoneStudentStatsResponse(
            total_sessions=len(sessions),
            completed_sessions=len(completed),
            total_stars=sum(s.stars_earned for s in completed),
            total_funzone_points=sum(s.points_awarded for s in completed),
            average_accuracy=(
                round(sum(s.accuracy for s in completed) / len(completed), 1)
                if completed
                else 0.0
            ),
            by_activity=by_act,
        )

    # ------------------------------------------------------------------
    # Admin Content Pack Management & Analytics
    # ------------------------------------------------------------------

    def list_admin_packs(
        self,
        *,
        activity_slug: str | None = None,
        verification_status: FunZonePackVerificationStatus | None = None,
    ) -> list[AdminFunZonePackResponse]:
        stmt = select(FunZoneContentPack).order_by(FunZoneContentPack.updated_at.desc())
        if activity_slug:
            stmt = stmt.where(FunZoneContentPack.activity_slug == activity_slug)
        if verification_status:
            stmt = stmt.where(FunZoneContentPack.verification_status == verification_status)
        rows = list(self.db.scalars(stmt).all())
        return [self._serialize_admin_pack(r) for r in rows]

    def create_admin_pack(
        self, payload: AdminFunZonePackCreateRequest, actor: User
    ) -> AdminFunZonePackResponse:
        if payload.is_published and payload.verification_status != FunZonePackVerificationStatus.VERIFIED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only verified FunZone content packs can be published to students.",
            )
        existing = self.db.scalar(
            select(FunZoneContentPack).where(FunZoneContentPack.code == payload.code.strip())
        )
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A FunZone content pack with this code already exists.",
            )
        now = utc_now()
        pack = FunZoneContentPack(
            activity_slug=payload.activity_slug,
            code=payload.code.strip(),
            title_en=payload.title_en.strip(),
            title_ur=payload.title_ur.strip(),
            description_en=payload.description_en,
            description_ur=payload.description_ur,
            difficulty=payload.difficulty,
            is_general_brain_game=payload.is_general_brain_game,
            board_id=payload.board_id,
            class_id=payload.class_id,
            subject_id=payload.subject_id,
            book_id=payload.book_id,
            chapter_id=payload.chapter_id,
            source_reference=payload.source_reference,
            source_page=payload.source_page,
            asset_url=payload.asset_url,
            content_json=json.dumps(payload.content, ensure_ascii=False),
            verification_status=payload.verification_status,
            is_published=payload.is_published,
            created_by=actor.id,
            verified_by=(
                actor.id
                if payload.verification_status == FunZonePackVerificationStatus.VERIFIED
                else None
            ),
            verified_at=(
                now if payload.verification_status == FunZonePackVerificationStatus.VERIFIED else None
            ),
        )
        self.db.add(pack)
        self.db.flush()
        self.db.add(
            ContentAuditLog(
                resource_type="funzone_pack",
                resource_id=pack.id,
                action="funzone_pack_created",
                actor_id=actor.id,
                details=f"Created {pack.activity_slug} pack '{pack.title_en}' ({pack.verification_status.value})",
            )
        )
        self.db.commit()
        self.db.refresh(pack)
        return self._serialize_admin_pack(pack)

    def update_admin_pack(
        self, pack_id: uuid.UUID, payload: AdminFunZonePackUpdateRequest, actor: User
    ) -> AdminFunZonePackResponse:
        pack = self.db.get(FunZoneContentPack, pack_id)
        if pack is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="FunZone content pack not found."
            )
        if payload.title_en is not None:
            pack.title_en = payload.title_en.strip()
        if payload.title_ur is not None:
            pack.title_ur = payload.title_ur.strip()
        if payload.description_en is not None:
            pack.description_en = payload.description_en
        if payload.description_ur is not None:
            pack.description_ur = payload.description_ur
        if payload.difficulty is not None:
            pack.difficulty = payload.difficulty
        if payload.is_general_brain_game is not None:
            pack.is_general_brain_game = payload.is_general_brain_game
        if payload.subject_id is not None:
            pack.subject_id = payload.subject_id
        if payload.book_id is not None:
            pack.book_id = payload.book_id
        if payload.chapter_id is not None:
            pack.chapter_id = payload.chapter_id
        if payload.source_reference is not None:
            pack.source_reference = payload.source_reference
        if payload.source_page is not None:
            pack.source_page = payload.source_page
        if payload.asset_url is not None:
            pack.asset_url = payload.asset_url
        if payload.content is not None:
            pack.content_json = json.dumps(payload.content, ensure_ascii=False)
        if payload.verification_status is not None:
            pack.verification_status = payload.verification_status
            if payload.verification_status == FunZonePackVerificationStatus.VERIFIED:
                pack.verified_by = actor.id
                pack.verified_at = utc_now()
        if payload.is_published is not None:
            if payload.is_published and pack.verification_status != FunZonePackVerificationStatus.VERIFIED:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Verify this FunZone content pack before publishing it to students.",
                )
            pack.is_published = payload.is_published
        self.db.add(
            ContentAuditLog(
                resource_type="funzone_pack",
                resource_id=pack.id,
                action="funzone_pack_updated",
                actor_id=actor.id,
                details=f"Updated '{pack.title_en}' (verified={pack.verification_status.value}, published={pack.is_published})",
            )
        )
        self.db.commit()
        self.db.refresh(pack)
        return self._serialize_admin_pack(pack)

    def delete_admin_pack(self, pack_id: uuid.UUID, actor: User) -> None:
        pack = self.db.get(FunZoneContentPack, pack_id)
        if pack is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="FunZone content pack not found."
            )
        self.db.add(
            ContentAuditLog(
                resource_type="funzone_pack",
                resource_id=pack.id,
                action="funzone_pack_deleted",
                actor_id=actor.id,
                details=f"Deleted FunZone pack '{pack.title_en}'",
            )
        )
        self.db.delete(pack)
        self.db.commit()

    def get_admin_analytics(self) -> AdminFunZoneAnalyticsResponse:
        total_packs = int(
            self.db.scalar(select(func.count()).select_from(FunZoneContentPack)) or 0
        )
        verified_pub = int(
            self.db.scalar(
                select(func.count())
                .select_from(FunZoneContentPack)
                .where(
                    FunZoneContentPack.is_published.is_(True),
                    FunZoneContentPack.verification_status
                    == FunZonePackVerificationStatus.VERIFIED,
                )
            )
            or 0
        )
        sessions = list(self.db.scalars(select(FunZoneGameSession)).all())
        completed = [s for s in sessions if s.status == FunZoneSessionStatus.COMPLETED]
        avg_acc = (
            round(sum(s.accuracy for s in completed) / len(completed), 1) if completed else 0.0
        )
        acts = list(
            self.db.scalars(
                select(FunZoneActivity).order_by(FunZoneActivity.display_order.asc())
            ).all()
        )
        breakdown = []
        for a in acts:
            a_sess = [s for s in sessions if s.activity_slug == a.slug]
            a_done = [s for s in a_sess if s.status == FunZoneSessionStatus.COMPLETED]
            breakdown.append(
                {
                    "slug": a.slug,
                    "title_en": a.title_en,
                    "sessions": len(a_sess),
                    "completed": len(a_done),
                    "avg_accuracy": (
                        round(sum(s.accuracy for s in a_done) / len(a_done), 1)
                        if a_done
                        else 0.0
                    ),
                }
            )
        return AdminFunZoneAnalyticsResponse(
            total_packs=total_packs,
            verified_published_packs=verified_pub,
            total_sessions=len(sessions),
            completed_sessions=len(completed),
            average_accuracy=avg_acc,
            activity_breakdown=breakdown,
        )

    # ------------------------------------------------------------------
    # Internal Activity Evaluators & Serializers
    # ------------------------------------------------------------------

    def _load_owned_session(
        self, profile: StudentProfile, session_id: uuid.UUID
    ) -> FunZoneGameSession:
        session = self.db.get(FunZoneGameSession, session_id)
        if session is None or session.student_id != profile.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="FunZone session not found."
            )
        return session

    def _select_default_pack(
        self,
        *,
        activity_slug: str,
        difficulty: str,
        subject_id: uuid.UUID | None,
    ) -> FunZoneContentPack | None:
        base = select(FunZoneContentPack).where(
            FunZoneContentPack.activity_slug == activity_slug,
            FunZoneContentPack.is_published.is_(True),
            FunZoneContentPack.verification_status == FunZonePackVerificationStatus.VERIFIED,
        )
        if subject_id is not None:
            matched = self.db.scalar(base.where(FunZoneContentPack.subject_id == subject_id).limit(1))
            if matched is not None:
                return matched
        diff_matched = self.db.scalar(base.where(FunZoneContentPack.difficulty == difficulty).limit(1))
        if diff_matched is not None:
            return diff_matched
        return self.db.scalar(base.order_by(FunZoneContentPack.created_at.asc()).limit(1))

    def _resolve_math_subject(
        self, profile: StudentProfile, requested_subject_id: uuid.UUID | None
    ) -> Subject | None:
        if requested_subject_id:
            subj = self.db.get(Subject, requested_subject_id)
            if subj is not None:
                return subj
        enrolled = [ss.subject for ss in profile.student_subjects if ss.subject is not None]
        math_sub = next((s for s in enrolled if "math" in s.name.lower()), None)
        if math_sub is not None:
            return math_sub
        return self.db.scalar(
            select(Subject)
            .where(Subject.class_id == profile.class_id, Subject.name.ilike("%math%"))
            .limit(1)
        )

    def _load_verified_math_questions(
        self,
        *,
        profile: StudentProfile,
        subject_id: uuid.UUID,
        chapter_id: uuid.UUID | None,
        difficulty: str,
        content_lang: str,
    ) -> list[Question]:
        desired_lang = (
            QuestionLanguage.URDU if content_lang == "urdu" else QuestionLanguage.ENGLISH
        )
        stmt = (
            select(Question)
            .options(selectinload(Question.options))
            .where(
                Question.board_id == profile.board_id,
                Question.class_id == profile.class_id,
                Question.subject_id == subject_id,
                Question.verification_status == VerificationStatus.VERIFIED,
                Question.is_active.is_(True),
                Question.question_type.in_(
                    [QuestionType.MCQ, QuestionType.NUMERICAL, QuestionType.SHORT_ANSWER]
                ),
                Question.language == desired_lang,
            )
        )
        if chapter_id is not None:
            stmt = stmt.where(Question.chapter_id == chapter_id)
        rows = list(self.db.scalars(stmt).all())
        if not rows and chapter_id is None:
            # Try across board_id in case math questions were seeded on another Punjab board of same class/subject
            alt_stmt = (
                select(Question)
                .options(selectinload(Question.options))
                .where(
                    Question.class_id == profile.class_id,
                    Question.subject_id == subject_id,
                    Question.verification_status == VerificationStatus.VERIFIED,
                    Question.is_active.is_(True),
                    Question.question_type.in_([QuestionType.MCQ, QuestionType.NUMERICAL]),
                    Question.language == desired_lang,
                )
            )
            rows = list(self.db.scalars(alt_stmt).all())
        return rows

    @staticmethod
    def _default_lab_controls(experiment_key: str) -> dict[str, Any]:
        defaults = {
            "circuit_builder": {"voltage": 6, "resistance": 3, "switch_closed": False},
            "magnet_explorer": {"left_pole": "N", "right_pole": "S", "distance_cm": 4, "material": "iron"},
            "plant_growth": {"sunlight": 70, "water": 65, "co2": 65},
            "states_of_matter": {"temperature_c": 25},
            "microscope_explorer": {"objective": 10, "focus": 40, "specimen": "onion_cell"},
            "acid_base_lab": {"acid_drops": 0, "base_drops": 0},
        }
        return dict(defaults.get(experiment_key, {}))

    def _evaluate_activity_event(
        self,
        *,
        profile: StudentProfile,
        session: FunZoneGameSession,
        event_type: str,
        ev_payload: dict[str, Any],
        srv: dict[str, Any],
        prog: dict[str, Any],
        is_urdu: bool,
    ) -> tuple[bool | None, int, dict[str, Any]]:
        slug = session.activity_slug

        # 1. MEMORY MATCH
        if slug == "memory_match" and event_type == "card_match":
            c1_id = str(ev_payload.get("card_one_id", ""))
            c2_id = str(ev_payload.get("card_two_id", ""))
            cards_by_id = {c["card_id"]: c for c in srv.get("cards", [])}
            c1, c2 = cards_by_id.get(c1_id), cards_by_id.get(c2_id)
            if not c1 or not c2 or c1_id == c2_id:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail="Select two distinct cards."
                )
            prog["attempts"] = int(prog.get("attempts", 0)) + 1
            matched_pairs = list(prog.get("matched_pair_ids", []))
            if c1["pair_id"] == c2["pair_id"] and c1["pair_id"] not in matched_pairs:
                matched_pairs.append(c1["pair_id"])
                prog["matched_pair_ids"] = matched_pairs
                matched_cards = list(prog.get("matched_card_ids", []))
                matched_cards.extend([c1_id, c2_id])
                prog["matched_card_ids"] = matched_cards
                prog["correct_matches"] = len(matched_pairs)
                session.current_stage = len(matched_pairs)
                pair_obj = next((p for p in srv.get("pairs", []) if p["id"] == c1["pair_id"]), {})
                exp = pair_obj.get("explanation_ur" if is_urdu else "explanation_en", "")
                return True, 20, {
                    "matched": True,
                    "pair_id": c1["pair_id"],
                    "explanation": exp,
                    "all_matched": len(matched_pairs) >= session.total_stages,
                }
            return False, 0, {
                "matched": False,
                "message": "دوبارہ کوشش کریں!" if is_urdu else "Not a match — remember their positions!",
            }

        # 2. PUZZLE MASTER
        if slug == "puzzle_master" and event_type == "answer":
            pz_id = str(ev_payload.get("puzzle_id", ""))
            pz = next((p for p in srv.get("puzzles", []) if p["id"] == pz_id), None)
            if pz is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Puzzle not found.")
            answered = list(prog.get("answered_ids", []))
            if pz_id in answered:
                return None, 0, {"message": "Already answered."}
            if pz.get("input_mode") == "order":
                submitted_order = ev_payload.get("order_indices", [])
                is_ok = list(submitted_order) == list(pz.get("correct_order_indices", []))
                expected_disp = " → ".join(pz["items_ur" if is_urdu else "items_en"])
            else:
                ans = str(ev_payload.get("answer", ""))
                expected_en = str(pz.get("correct_answer", ""))
                expected_ur = str(pz.get("correct_answer_ur", expected_en))
                is_ok = answers_equivalent(ans, expected_en) or answers_equivalent(ans, expected_ur)
                expected_disp = expected_ur if is_urdu else expected_en

            answered.append(pz_id)
            prog["answered_ids"] = answered
            prog.setdefault("results", {})[pz_id] = is_ok
            if is_ok:
                prog["correct_count"] = int(prog.get("correct_count", 0)) + 1
            session.current_stage = len(answered)
            exp = pz.get("explanation_ur" if is_urdu else "explanation_en", "")
            return is_ok, (20 if is_ok else 0), {
                "correct": is_ok,
                "correct_answer": expected_disp,
                "explanation": exp,
            }

        # 3. WORD HUNT
        if slug == "word_hunt" and event_type == "word_found":
            coords = ev_payload.get("coords", [])
            submitted_word = str(ev_payload.get("word", ""))
            grid = srv.get("grid", [])
            prog["attempts"] = int(prog.get("attempts", 0)) + 1
            found_ids = list(prog.get("found_word_ids", []))

            # Reconstruct letters from submitted coordinates (supports forward or reverse drag/tap)
            derived_forward = ""
            if isinstance(coords, list) and coords:
                letters = []
                for pt in coords:
                    if (
                        isinstance(pt, (list, tuple))
                        and len(pt) == 2
                        and 0 <= int(pt[0]) < len(grid)
                        and 0 <= int(pt[1]) < len(grid[0])
                    ):
                        letters.append(grid[int(pt[0])][int(pt[1])])
                derived_forward = "".join(letters)
            derived_reverse = derived_forward[::-1]
            sub_norm = (
                normalize_urdu_word(submitted_word)
                if is_urdu
                else re.sub(r"[^A-Z]", "", submitted_word.upper())
            )

            matched_word = None
            for w in srv.get("words", []):
                if w["id"] in found_ids:
                    continue
                target = w["normalized"]
                if (
                    derived_forward == target
                    or derived_reverse == target
                    or (sub_norm and sub_norm == target)
                ):
                    matched_word = w
                    break

            if matched_word is not None:
                found_ids.append(matched_word["id"])
                prog["found_word_ids"] = found_ids
                prog.setdefault("found_cells", {})[matched_word["id"]] = matched_word["coords"]
                session.current_stage = len(found_ids)
                return True, 20, {
                    "found": True,
                    "word_id": matched_word["id"],
                    "word": matched_word["word"],
                    "coords": matched_word["coords"],
                    "clue": matched_word["clue"],
                    "all_found": len(found_ids) >= session.total_stages,
                }
            return False, 0, {
                "found": False,
                "message": "یہ منتخب حروف مطلوبہ لفظ سے نہیں ملتے۔"
                if is_urdu
                else "Selected letters do not match a remaining target word.",
            }

        # 4. MATH SPRINT
        if slug == "math_sprint" and event_type == "answer":
            q_id = str(ev_payload.get("question_id", ""))
            q = next((x for x in srv.get("questions", []) if x["id"] == q_id), None)
            if q is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Question not found.")
            answered = list(prog.get("answered_ids", []))
            if q_id in answered:
                return None, 0, {"message": "Already answered."}
            ans = str(ev_payload.get("answer", ""))
            opt_key = str(ev_payload.get("option_key", ""))
            is_ok = False
            if opt_key and q.get("correct_option_key"):
                is_ok = opt_key.strip().upper() == str(q["correct_option_key"]).strip().upper()
            if not is_ok:
                is_ok = answers_equivalent(ans, q.get("correct_answer", ""))
            answered.append(q_id)
            prog["answered_ids"] = answered
            prog.setdefault("results", {})[q_id] = is_ok
            if is_ok:
                prog["correct_count"] = int(prog.get("correct_count", 0)) + 1
            session.current_stage = len(answered)
            return is_ok, (20 if is_ok else 0), {
                "correct": is_ok,
                "correct_answer": q.get("correct_answer"),
                "correct_option_key": q.get("correct_option_key"),
                "explanation": q.get("explanation") or "",
                "source_page": q.get("source_page"),
            }

        # 5. LABEL THE DIAGRAM
        if slug == "label_diagram" and event_type in {"diagram_label", "diagram_check"}:
            markers = srv.get("markers", [])
            markers_by_id = {m["id"]: m for m in markers}
            if event_type == "diagram_label":
                marker_id = str(ev_payload.get("marker_id", ""))
                label_id = str(ev_payload.get("label_id", ""))
                if marker_id not in markers_by_id:
                    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid marker.")
                placements = dict(prog.get("placements", {}))
                if label_id:
                    placements[marker_id] = label_id
                else:
                    placements.pop(marker_id, None)
                prog["placements"] = placements
                session.current_stage = len(placements)
                return None, 0, {"placements": placements}

            # diagram_check: verify all placements server-side!
            placements = dict(ev_payload.get("placements") or prog.get("placements", {}))
            prog["placements"] = placements
            correct_count = 0
            verified_details: list[dict[str, Any]] = []
            for m in markers:
                placed_id = placements.get(m["id"])
                is_m_ok = placed_id == m["id"]
                if is_m_ok:
                    correct_count += 1
                verified_details.append(
                    {
                        "marker_id": m["id"],
                        "number": m["number"],
                        "correct": is_m_ok,
                        "expected_label": m["label_ur"] if is_urdu else m["label_en"],
                        "explanation": m["explanation_ur"] if is_urdu else m["explanation_en"],
                    }
                )
            prog["checked"] = True
            prog["verified_markers"] = {d["marker_id"]: d["correct"] for d in verified_details}
            session.current_stage = len(markers)
            # Replace score cleanly based on verified correct markers
            target_score = correct_count * 20
            delta = target_score - session.score
            return (correct_count == len(markers)), delta, {
                "correct_count": correct_count,
                "total_markers": len(markers),
                "details": verified_details,
            }

        # 6. FLASHCARD ARENA (Integrated with real FlashcardService spaced repetition!)
        if slug == "flashcard_arena" and event_type in {"flashcard_review", "flashcard_favorite"}:
            card_id_str = str(ev_payload.get("card_id", ""))
            card_uuid = uuid.UUID(card_id_str)
            if event_type == "flashcard_favorite":
                is_fav = bool(ev_payload.get("is_favorite", True))
                self.flashcards.toggle_favorite(
                    profile=profile,
                    flashcard_id=card_uuid,
                    is_favorite=is_fav,
                )
                favs = set(prog.get("favorites", []))
                if is_fav:
                    favs.add(card_id_str)
                else:
                    favs.discard(card_id_str)
                prog["favorites"] = list(favs)
                return True, 0, {"is_favorite": is_fav}

            rating_str = str(ev_payload.get("rating", "good"))
            rating_enum = FlashcardRating(rating_str)
            review_res = self.flashcards.review_flashcard(
                profile=profile,
                flashcard_id=card_uuid,
                payload=FlashcardReviewRequest(rating=rating_enum),
            )
            reviewed = list(prog.get("reviewed_ids", []))
            is_new = card_id_str not in reviewed
            if is_new:
                reviewed.append(card_id_str)
            prog["reviewed_ids"] = reviewed
            prog.setdefault("ratings", {})[card_id_str] = rating_str
            is_known = rating_enum in (FlashcardRating.GOOD, FlashcardRating.EASY)
            if is_new and is_known:
                prog["known_count"] = int(prog.get("known_count", 0)) + 1
            session.current_stage = len(reviewed)
            pts = (20 if is_known else 10) if is_new else 0
            return is_known, pts, {
                "mastery_status": review_res.mastery_status.value,
                "next_review_at": review_res.next_review_at.isoformat() if review_res.next_review_at else None,
            }

        # 7. KNOWLEDGE TREASURE HUNT (Sequential checkpoint locking & persistence!)
        if slug == "treasure_hunt" and event_type == "checkpoint":
            stage_num = int(ev_payload.get("stage_number", 0))
            unlocked = int(prog.get("unlocked_stage", 1))
            if stage_num > unlocked:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Complete the previous checkpoint to unlock this stage!",
                )
            stage = next(
                (st for st in srv.get("stages", []) if st["stage_number"] == stage_num), None
            )
            if stage is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stage not found.")
            cleared = list(prog.get("cleared_stages", []))
            if stage_num in cleared:
                return True, 0, {"already_cleared": True}

            ans = str(ev_payload.get("answer", ""))
            exp_en = str(stage.get("correct_answer", ""))
            exp_ur = str(stage.get("correct_answer_ur", exp_en))
            is_ok = answers_equivalent(ans, exp_en) or answers_equivalent(ans, exp_ur)
            attempts_map = dict(prog.get("stage_attempts", {}))
            attempts_map[str(stage_num)] = int(attempts_map.get(str(stage_num), 0)) + 1
            prog["stage_attempts"] = attempts_map

            if is_ok:
                cleared.append(stage_num)
                prog["cleared_stages"] = cleared
                prog["unlocked_stage"] = min(session.total_stages, stage_num + 1)
                session.current_stage = len(cleared)
                all_done = len(cleared) >= session.total_stages
                prog["treasure_unlocked"] = all_done
                return True, 25, {
                    "cleared": True,
                    "unlocked_stage": prog["unlocked_stage"],
                    "treasure_unlocked": all_done,
                    "treasure_title": srv.get("treasure_title"),
                    "explanation": stage.get("explanation_ur" if is_urdu else "explanation_en", ""),
                }
            return False, 0, {
                "cleared": False,
                "message": "جواب درست نہیں — اشارہ دیکھیں اور دوبارہ کوشش کریں!"
                if is_urdu
                else "Not quite! Try another option or ask Zuno for a hint.",
            }

        # 8. VIRTUAL SCIENCE LAB (Deterministic simulation + assessment)
        if slug == "science_lab" and event_type in {"simulation_step", "answer"}:
            exp_key = srv.get("experiment_key", "circuit_builder")
            if event_type == "simulation_step":
                controls = dict(ev_payload.get("controls") or {})
                sim_out = evaluate_science_simulation(exp_key, controls)
                prog["controls"] = controls
                prog["simulation"] = sim_out
                runs = int(prog.get("experiments_run", 0)) + 1
                prog["experiments_run"] = runs
                # Award exploration points once student actively runs simulation
                pts = 40 if runs == 1 else 0
                session.current_stage = max(session.current_stage, 1)
                return True, pts, {"simulation": sim_out}

            # Lab observation assessment question
            assess = srv.get("assessment") or {}
            if prog.get("assessment_answered"):
                return None, 0, {"message": "Assessment already submitted."}
            ans = str(ev_payload.get("answer", ""))
            exp_en = str(assess.get("correct_answer", ""))
            exp_ur = str(assess.get("correct_answer_ur", exp_en))
            is_ok = answers_equivalent(ans, exp_en) or answers_equivalent(ans, exp_ur)
            prog["assessment_answered"] = True
            prog["assessment_correct"] = is_ok
            session.current_stage = 2
            pts = 60 if is_ok else 15
            return is_ok, pts, {
                "correct": is_ok,
                "correct_answer": exp_ur if is_urdu else exp_en,
                "explanation": assess.get("explanation_ur" if is_urdu else "explanation_en", ""),
            }

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported event '{event_type}' for activity '{slug}'.",
        )

    def _generate_hint(
        self,
        slug: str,
        srv: dict[str, Any],
        prog: dict[str, Any],
        ev_payload: dict[str, Any],
        is_urdu: bool,
    ) -> dict[str, Any]:
        if slug == "memory_match":
            matched = set(prog.get("matched_pair_ids", []))
            unmatched_pair = next((p for p in srv.get("pairs", []) if p["id"] not in matched), None)
            if unmatched_pair:
                pair_cards = [
                    c["card_id"] for c in srv.get("cards", []) if c["pair_id"] == unmatched_pair["id"]
                ]
                return {
                    "hint": unmatched_pair.get("hint_ur" if is_urdu else "hint_en", ""),
                    "highlight_card_ids": pair_cards,
                }
        elif slug == "puzzle_master":
            pz_id = str(ev_payload.get("puzzle_id", ""))
            pz = next((p for p in srv.get("puzzles", []) if p["id"] == pz_id), None)
            if pz:
                return {"hint": pz.get("hint_ur" if is_urdu else "hint_en", "")}
        elif slug == "word_hunt":
            found = set(prog.get("found_word_ids", []))
            target = next((w for w in srv.get("words", []) if w["id"] not in found), None)
            if target:
                start_cell = target["coords"][0] if target.get("coords") else None
                return {
                    "hint": (
                        f"اشارہ: '{target['clue']}' — پہلا حرف قطار {start_cell[0] + 1}، کالم {start_cell[1] + 1} پر ہے!"
                        if is_urdu and start_cell
                        else f"Hint: '{target['clue']}' — starts at row {start_cell[0] + 1}, col {start_cell[1] + 1}!"
                    ),
                    "highlight_cell": start_cell,
                }
        elif slug == "math_sprint":
            q_id = str(ev_payload.get("question_id", ""))
            q = next((x for x in srv.get("questions", []) if x["id"] == q_id), None)
            if q:
                exp = q.get("explanation") or ""
                short_hint = exp[:110] + ("..." if len(exp) > 110 else "")
                return {
                    "hint": short_hint
                    or (
                        "متعلقہ کلیہ لکھیں اور ہر مرحلہ احتیاط سے حل کریں۔"
                        if is_urdu
                        else "Write down the textbook formula first and substitute step by step."
                    )
                }
        elif slug == "label_diagram":
            placements = prog.get("placements", {})
            m = next((x for x in srv.get("markers", []) if placements.get(x["id"]) != x["id"]), None)
            if m:
                return {
                    "hint": (
                        f"نشان #{m['number']}: {m['explanation_ur']}"
                        if is_urdu
                        else f"Marker #{m['number']}: {m['explanation_en']}"
                    ),
                    "marker_id": m["id"],
                }
        elif slug == "treasure_hunt":
            stage_num = int(ev_payload.get("stage_number", prog.get("unlocked_stage", 1)))
            st = next((x for x in srv.get("stages", []) if x["stage_number"] == stage_num), None)
            if st:
                return {"hint": st.get("hint_ur" if is_urdu else "hint_en", "")}
        elif slug == "science_lab":
            assess = srv.get("assessment") or {}
            return {"hint": assess.get("hint_ur" if is_urdu else "hint_en", "")}
        return {
            "hint": "اپنی نصابی کتاب کا بنیادی اصول یاد کریں!"
            if is_urdu
            else "Recall the core textbook definition and try again!"
        }

    def _serialize_session(self, session: FunZoneGameSession) -> FunZoneSessionStateResponse:
        """Builds client-safe game_state WITHOUT leaking answer keys before completion!"""
        srv = json.loads(session.payload_json or "{}")
        prog = json.loads(session.progress_state_json or "{}")
        summary = json.loads(session.summary_json) if session.summary_json else None
        is_urdu = session.content_language == "urdu"
        slug = session.activity_slug

        public_state: dict[str, Any] = {}
        if slug == "memory_match":
            public_state = {
                "match_type": srv.get("match_type"),
                "cards": [
                    {
                        "card_id": c["card_id"],
                        "side": c["side"],
                        "text": c["text"],
                    }
                    for c in srv.get("cards", [])
                ],
                "total_pairs": len(srv.get("pairs", [])),
            }
        elif slug == "puzzle_master":
            public_state = {
                "puzzles": [
                    {
                        "id": p["id"],
                        "puzzle_type": p.get("puzzle_type"),
                        "prompt": p["prompt_ur"] if is_urdu else p["prompt_en"],
                        "visual_tokens": p.get("visual_tokens", []),
                        "input_mode": p.get("input_mode", "mcq"),
                        "options": p.get("options_ur" if is_urdu else "options_en", []),
                        "items": p.get("items_ur" if is_urdu else "items_en", []),
                        "shuffled_order_indices": p.get("shuffled_order_indices", []),
                    }
                    for p in srv.get("puzzles", [])
                ]
            }
        elif slug == "word_hunt":
            found_ids = set(prog.get("found_word_ids", []))
            public_state = {
                "size": srv.get("size", 8),
                "is_rtl": srv.get("is_rtl", is_urdu),
                "grid": srv.get("grid", []),
                "words": [
                    {
                        "id": w["id"],
                        "word": w["word"],
                        "clue": w["clue"],
                        "found": w["id"] in found_ids,
                        "coords": w["coords"] if w["id"] in found_ids else [],
                    }
                    for w in srv.get("words", [])
                ],
            }
        elif slug == "math_sprint":
            public_state = {
                "questions": [
                    {
                        "id": q["id"],
                        "question_type": q["question_type"],
                        "prompt": q["prompt"],
                        "options": q.get("options", []),
                        "book_id": q.get("book_id"),
                        "chapter_id": q.get("chapter_id"),
                        "source_page": q.get("source_page"),
                        "verification_status": q.get("verification_status"),
                    }
                    for q in srv.get("questions", [])
                ]
            }
        elif slug == "label_diagram":
            public_state = {
                "diagram_key": srv.get("diagram_key", "plant_cell"),
                "asset_url": srv.get("asset_url"),
                "markers": [
                    {
                        "id": m["id"],
                        "number": m["number"],
                        "x": m["x"],
                        "y": m["y"],
                        **(
                            {
                                "correct_label": m["label_ur"] if is_urdu else m["label_en"],
                                "explanation": m["explanation_ur"] if is_urdu else m["explanation_en"],
                            }
                            if prog.get("checked")
                            else {}
                        ),
                    }
                    for m in srv.get("markers", [])
                ],
                "label_tray": srv.get("label_tray", []),
            }
        elif slug == "flashcard_arena":
            public_state = {
                "deck_id": srv.get("deck_id"),
                "deck_title": srv.get("deck_title"),
                "cards": srv.get("cards", []),
            }
        elif slug == "treasure_hunt":
            public_state = {
                "mission_theme": srv.get("mission_theme"),
                "treasure_title": srv.get("treasure_title"),
                "stages": [
                    {
                        "stage_number": st["stage_number"],
                        "id": st["id"],
                        "stage_type": st["stage_type"],
                        "location": st["location_ur"] if is_urdu else st["location_en"],
                        "diagram_key": st.get("diagram_key"),
                        "prompt": st["prompt_ur"] if is_urdu else st["prompt_en"],
                        "options": st.get("options_ur" if is_urdu else "options_en", []),
                    }
                    for st in srv.get("stages", [])
                ],
            }
        elif slug == "science_lab":
            assess = srv.get("assessment") or {}
            public_state = {
                "experiment_key": srv.get("experiment_key"),
                "objectives": srv.get("objectives", []),
                "assessment": {
                    "prompt": assess.get("prompt_ur" if is_urdu else "prompt_en", ""),
                    "options": assess.get("options_ur" if is_urdu else "options_en", []),
                },
            }

        remaining_sec: int | None = None
        if session.is_timed and session.time_limit_seconds is not None:
            if session.status == FunZoneSessionStatus.COMPLETED:
                remaining_sec = 0
            else:
                elapsed = int((utc_now() - ensure_utc(session.started_at)).total_seconds())
                remaining_sec = max(0, session.time_limit_seconds - elapsed)

        return FunZoneSessionStateResponse(
            session_id=session.id,
            activity_slug=session.activity_slug,
            title=session.title,
            status=session.status,
            student_medium=session.student_medium,
            interface_language=session.interface_language,
            content_language=session.content_language,
            difficulty=session.difficulty,
            is_timed=session.is_timed,
            time_limit_seconds=session.time_limit_seconds,
            remaining_seconds=remaining_sec,
            time_taken_seconds=session.time_taken_seconds,
            score=session.score,
            max_score=session.max_score,
            accuracy=session.accuracy,
            stars_earned=session.stars_earned,
            points_awarded=session.points_awarded,
            hints_used=session.hints_used,
            max_hints=session.max_hints,
            current_stage=session.current_stage,
            total_stages=session.total_stages,
            is_general_brain_game=bool(srv.get("is_general_brain_game", False)),
            source_reference=srv.get("source_reference"),
            source_book_id=session.book_id,
            source_chapter_id=session.chapter_id,
            source_page=srv.get("source_page"),
            started_at=session.started_at,
            ended_at=session.ended_at,
            game_state=public_state,
            progress_state=prog,
            summary=summary,
        )

    @staticmethod
    def _serialize_admin_pack(pack: FunZoneContentPack) -> AdminFunZonePackResponse:
        return AdminFunZonePackResponse(
            id=pack.id,
            activity_slug=pack.activity_slug,
            code=pack.code,
            title_en=pack.title_en,
            title_ur=pack.title_ur,
            description_en=pack.description_en,
            description_ur=pack.description_ur,
            difficulty=pack.difficulty,
            is_general_brain_game=pack.is_general_brain_game,
            board_id=pack.board_id,
            class_id=pack.class_id,
            subject_id=pack.subject_id,
            book_id=pack.book_id,
            chapter_id=pack.chapter_id,
            source_reference=pack.source_reference,
            source_page=pack.source_page,
            asset_url=pack.asset_url,
            content=json.loads(pack.content_json or "{}"),
            verification_status=pack.verification_status,
            is_published=pack.is_published,
            verified_at=pack.verified_at,
            created_at=pack.created_at,
            updated_at=pack.updated_at,
        )
