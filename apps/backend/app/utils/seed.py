from datetime import date
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models.academic import AcademicClass, AcademicSession, EducationBoard, Subject
from app.models.gamification import (
    Achievement,
    AchievementCategory,
    AchievementCriteriaType,
    GamificationRule,
)
from app.models.user import User, UserRole

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

PUNJAB_BOARDS = [
    ("BISE Lahore", "BISE_LHR", "BISE"),
    ("BISE Gujranwala", "BISE_GRW", "BISE"),
    ("BISE Rawalpindi", "BISE_RWP", "BISE"),
    ("BISE Faisalabad", "BISE_FSD", "BISE"),
    ("BISE Multan", "BISE_MTN", "BISE"),
    ("BISE Sargodha", "BISE_SGD", "BISE"),
    ("BISE Bahawalpur", "BISE_BWP", "BISE"),
    ("BISE Dera Ghazi Khan", "BISE_DGK", "BISE"),
    ("BISE Sahiwal", "BISE_SWL", "BISE"),
]

ACADEMIC_SESSIONS = [
    ("2025-2026", date(2025, 4, 1), date(2026, 3, 31)),
    ("2026-2027", date(2026, 4, 1), date(2027, 3, 31)),
]

CLASSES = [
    ("Class 8", 8),
    ("Class 9", 9),
    ("Class 10", 10),
]

SUBJECTS_BY_GRADE: dict[int, list[tuple[str, str]]] = {
    8: [
        ("English", "ENG-8"),
        ("Urdu", "URD-8"),
        ("Mathematics", "MTH-8"),
        ("General Science", "GSC-8"),
        ("Islamiat", "ISL-8"),
        ("Social Studies", "SST-8"),
        ("Computer Education", "CMP-8"),
        ("Tarjuma-tul-Quran", "TTQ-8"),
    ],
    9: [
        ("English", "ENG-9"),
        ("Urdu", "URD-9"),
        ("Mathematics", "MTH-9"),
        ("Physics", "PHY-9"),
        ("Chemistry", "CHM-9"),
        ("Biology", "BIO-9"),
        ("Computer Science", "CSC-9"),
        ("Islamiat", "ISL-9"),
        ("Pakistan Studies", "PST-9"),
        ("Tarjuma-tul-Quran", "TTQ-9"),
        ("General Mathematics", "GMTH-9"),
        ("General Science", "GSC-9"),
    ],
    10: [
        ("English", "ENG-10"),
        ("Urdu", "URD-10"),
        ("Mathematics", "MTH-10"),
        ("Physics", "PHY-10"),
        ("Chemistry", "CHM-10"),
        ("Biology", "BIO-10"),
        ("Computer Science", "CSC-10"),
        ("Islamiat", "ISL-10"),
        ("Pakistan Studies", "PST-10"),
        ("Tarjuma-tul-Quran", "TTQ-10"),
        ("General Mathematics", "GMTH-10"),
        ("General Science", "GSC-10"),
    ],
}


def seed_academic_data(db: Session) -> dict[str, int]:
    counts = {"boards": 0, "sessions": 0, "classes": 0, "subjects": 0}

    for name, code, authority_type in PUNJAB_BOARDS:
        existing = db.scalar(select(EducationBoard).where(EducationBoard.code == code))
        if existing is None:
            db.add(
                EducationBoard(
                    name=name,
                    code=code,
                    authority_type=authority_type,
                    is_active=True,
                )
            )
            counts["boards"] += 1

    for name, start_date, end_date in ACADEMIC_SESSIONS:
        existing = db.scalar(select(AcademicSession).where(AcademicSession.name == name))
        if existing is None:
            db.add(
                AcademicSession(
                    name=name,
                    start_date=start_date,
                    end_date=end_date,
                    is_active=True,
                )
            )
            counts["sessions"] += 1

    class_map: dict[int, AcademicClass] = {}
    for name, grade_number in CLASSES:
        existing = db.scalar(select(AcademicClass).where(AcademicClass.grade_number == grade_number))
        if existing is None:
            existing = AcademicClass(name=name, grade_number=grade_number, is_active=True)
            db.add(existing)
            db.flush()
            counts["classes"] += 1
        class_map[grade_number] = existing

    db.flush()

    for grade_number, subject_list in SUBJECTS_BY_GRADE.items():
        academic_class = class_map[grade_number]
        for subject_name, subject_code in subject_list:
            existing = db.scalar(
                select(Subject).where(
                    Subject.class_id == academic_class.id,
                    Subject.board_id.is_(None),
                    Subject.name == subject_name,
                )
            )
            if existing is None:
                db.add(
                    Subject(
                        class_id=academic_class.id,
                        board_id=None,
                        name=subject_name,
                        code=subject_code,
                        is_active=True,
                    )
                )
                counts["subjects"] += 1

    db.commit()
    seed_gamification_defaults(db)
    return counts


DEFAULT_GAMIFICATION_RULES: list[tuple[str, str, str, int, int | None]] = [
    ("daily_challenge_complete", "Daily Learning Challenge", "Reward for completing today's daily challenge", 20, 1),
    ("quiz_complete", "Quiz Completed", "Reward for submitting a practice or chapter quiz", 10, 10),
    ("quiz_correct_answer", "Correct Quiz Answer", "Bonus points for each correct MCQ answer", 2, 100),
    ("study_session_complete", "Study Session Completed", "Reward for completing a verified study timer session", 10, 8),
    ("flashcard_review", "Flashcard Revision", "Reward for reviewing due flashcards", 5, 20),
    ("mock_test_complete", "Mock Examination Completed", "Reward for completing a timed mock exam", 25, 3),
    ("fun_activity_complete", "Fun Learning Activity", "Reward for completing an interactive learning activity", 10, 10),
    ("streak_7_day", "7-Day Learning Streak", "Bonus awarded upon maintaining a 7-day learning streak", 50, 1),
]

DEFAULT_ACHIEVEMENTS: list[
    tuple[str, str, str, str, AchievementCategory, AchievementCriteriaType, str, int]
] = [
    ("first_study_session", "First Study Session", "Complete your first verified study timer session.", "clock", AchievementCategory.STUDY, AchievementCriteriaType.STUDY_SESSIONS_COUNT, '{"threshold": 1}', 15),
    ("study_sessions_5", "Dedicated Learner", "Complete 5 study sessions.", "clock", AchievementCategory.STUDY, AchievementCriteriaType.STUDY_SESSIONS_COUNT, '{"threshold": 5}', 30),
    ("study_sessions_10", "Study Champion", "Complete 10 study sessions.", "clock", AchievementCategory.STUDY, AchievementCriteriaType.STUDY_SESSIONS_COUNT, '{"threshold": 10}', 50),
    ("study_sessions_30", "Marathon Scholar", "Complete 30 study sessions.", "trophy", AchievementCategory.STUDY, AchievementCriteriaType.STUDY_SESSIONS_COUNT, '{"threshold": 30}', 100),
    ("first_quiz", "First Quiz Completed", "Submit your first practice or chapter quiz.", "check-circle", AchievementCategory.QUIZ, AchievementCriteriaType.QUIZZES_COMPLETED, '{"threshold": 1}', 15),
    ("quiz_perfect", "Perfect Score", "Score 100% on a quiz with at least 3 questions.", "star", AchievementCategory.QUIZ, AchievementCriteriaType.QUIZ_PERFECT_SCORE, '{"min_questions": 3}', 40),
    ("quizzes_5", "Quiz Explorer", "Complete 5 quizzes.", "check-circle", AchievementCategory.QUIZ, AchievementCriteriaType.QUIZZES_COMPLETED, '{"threshold": 5}', 30),
    ("quizzes_10", "Quiz Master", "Complete 10 quizzes.", "award", AchievementCategory.QUIZ, AchievementCriteriaType.QUIZZES_COMPLETED, '{"threshold": 10}', 60),
    ("first_flashcard", "First Flashcard Review", "Review your first interactive flashcard.", "layers", AchievementCategory.FLASHCARD, AchievementCriteriaType.FLASHCARDS_REVIEWED, '{"threshold": 1}', 10),
    ("flashcards_50", "Memory Builder", "Review 50 flashcards.", "layers", AchievementCategory.FLASHCARD, AchievementCriteriaType.FLASHCARDS_REVIEWED, '{"threshold": 50}', 40),
    ("flashcards_100", "Revision Master", "Review 100 flashcards.", "sparkles", AchievementCategory.FLASHCARD, AchievementCriteriaType.FLASHCARDS_REVIEWED, '{"threshold": 100}', 80),
    ("streak_3", "3-Day Streak", "Learn actively for 3 consecutive days.", "flame", AchievementCategory.CONSISTENCY, AchievementCriteriaType.STREAK_DAYS, '{"threshold": 3}', 25),
    ("streak_7", "7-Day Streak", "Learn actively for 7 consecutive days.", "flame", AchievementCategory.CONSISTENCY, AchievementCriteriaType.STREAK_DAYS, '{"threshold": 7}', 50),
    ("streak_14", "14-Day Streak", "Learn actively for 14 consecutive days.", "flame", AchievementCategory.CONSISTENCY, AchievementCriteriaType.STREAK_DAYS, '{"threshold": 14}', 100),
    ("streak_30", "30-Day Streak", "Learn actively for 30 consecutive days.", "trophy", AchievementCategory.CONSISTENCY, AchievementCriteriaType.STREAK_DAYS, '{"threshold": 30}', 200),
    ("first_daily_challenge", "First Daily Challenge", "Complete your first Daily Learning Challenge.", "zap", AchievementCategory.LEARNING, AchievementCriteriaType.DAILY_CHALLENGES_COMPLETED, '{"threshold": 1}', 20),
    ("daily_challenges_5", "Daily Challenger", "Complete 5 Daily Learning Challenges.", "zap", AchievementCategory.LEARNING, AchievementCriteriaType.DAILY_CHALLENGES_COMPLETED, '{"threshold": 5}', 50),
    ("fun_activities_5", "Active Explorer", "Complete 5 fun learning activities.", "gamepad", AchievementCategory.LEARNING, AchievementCriteriaType.FUN_ACTIVITIES_COMPLETED, '{"threshold": 5}', 30),
]


def seed_gamification_defaults(db: Session) -> dict[str, int]:
    counts = {"rules": 0, "achievements": 0}
    for activity_type, title, desc, pts, daily_limit in DEFAULT_GAMIFICATION_RULES:
        existing = db.scalar(
            select(GamificationRule).where(GamificationRule.activity_type == activity_type)
        )
        if existing is None:
            db.add(
                GamificationRule(
                    activity_type=activity_type,
                    title=title,
                    description=desc,
                    points=pts,
                    daily_limit=daily_limit,
                    is_active=True,
                )
            )
            counts["rules"] += 1

    for code, name, desc, icon, cat, ctype, ccfg, reward in DEFAULT_ACHIEVEMENTS:
        existing = db.scalar(select(Achievement).where(Achievement.code == code))
        if existing is None:
            db.add(
                Achievement(
                    code=code,
                    name=name,
                    description=desc,
                    icon=icon,
                    category=cat,
                    criteria_type=ctype,
                    criteria_config=ccfg,
                    points_reward=reward,
                    is_active=True,
                )
            )
            counts["achievements"] += 1

    db.commit()
    return counts


def seed_dev_admin(db: Session) -> bool:
    settings = get_settings()
    if not settings.is_development:
        logger.info("Skipping development admin seed outside development environment.")
        return False

    if not settings.ADMIN_EMAIL or not settings.ADMIN_PASSWORD:
        logger.info(
            "ADMIN_EMAIL or ADMIN_PASSWORD not set; skipping development admin seed."
        )
        return False

    email = settings.ADMIN_EMAIL.strip().lower()
    existing = db.scalar(select(User).where(User.email == email))
    if existing is not None:
        logger.info("Admin account already exists for %s.", email)
        return False

    admin_user = User(
        full_name=settings.ADMIN_FULL_NAME,
        email=email,
        password_hash=hash_password(settings.ADMIN_PASSWORD),
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True,
    )
    db.add(admin_user)
    db.commit()
    logger.info("Created development admin account for %s.", email)
    return True


def run_seed() -> None:
    db = SessionLocal()
    try:
        counts = seed_academic_data(db)
        admin_created = seed_dev_admin(db)
        logger.info(
            "Seed complete: +%d boards, +%d sessions, +%d classes, +%d subjects, admin_created=%s",
            counts["boards"],
            counts["sessions"],
            counts["classes"],
            counts["subjects"],
            admin_created,
        )
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
