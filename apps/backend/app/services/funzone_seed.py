from __future__ import annotations

from datetime import datetime
import json
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utc_now
from app.models.academic import AcademicClass, Subject
from app.models.content import Book, Chapter
from app.models.funzone import (
    FunZoneActivity,
    FunZoneCategory,
    FunZoneContentPack,
    FunZonePackVerificationStatus,
)
from app.models.gamification import (
    Achievement,
    AchievementCategory,
    AchievementCriteriaType,
    Flashcard,
    FlashcardDeck,
    FlashcardSourceType,
    FlashcardStatus,
    FlashcardVisibility,
    GamificationRule,
)
from app.models.user import User, UserRole

FUNZONE_ACTIVITIES_CATALOG: list[dict[str, Any]] = [
    {
        "slug": "memory_match",
        "category": FunZoneCategory.BRAIN_GAMES,
        "title_en": "Memory Match",
        "title_ur": "میموری میچ",
        "description_en": "Flip cards to match formulas, definitions, scientists & discoveries.",
        "description_ur": "کارڈز پلٹیں اور کلیے، تعریفیں، سائنسدان اور ایجادات ملائیں۔",
        "instructions_en": "Flip two cards at a time to find matching syllabus pairs. Fewer attempts earn higher accuracy and stars!",
        "instructions_ur": "ایک وقت میں دو کارڈز پلٹ کر درست جوڑے تلاش کریں۔ کم کوششوں میں زیادہ ستارے حاصل کریں!",
        "icon": "layers",
        "accent_color": "blue",
        "default_difficulty": "easy",
        "estimated_minutes": 4,
        "supports_timer": True,
        "supports_textbook_scope": True,
        "display_order": 1,
    },
    {
        "slug": "puzzle_master",
        "category": FunZoneCategory.BRAIN_GAMES,
        "title_en": "Puzzle Master",
        "title_ur": "پزل ماسٹر",
        "description_en": "Crack number sequences, patterns, logic riddles & shape arrangements.",
        "description_ur": "عددی سلسلے، پیٹرن، منطقی پہیلیاں اور اشکال کی ترتیب حل کریں۔",
        "instructions_en": "Analyze each sequence, pattern, or shape arrangement carefully. Use Zuno's hint if you get stuck.",
        "instructions_ur": "ہر عددی سلسلے، پیٹرن یا شکل کی ترتیب کو غور سے سمجھیں۔ مشکل ہو تو زونو کی مدد لیں۔",
        "icon": "puzzle",
        "accent_color": "coral",
        "default_difficulty": "medium",
        "estimated_minutes": 5,
        "supports_timer": True,
        "supports_textbook_scope": False,
        "display_order": 2,
    },
    {
        "slug": "word_hunt",
        "category": FunZoneCategory.STUDY_GAMES,
        "title_en": "Word Hunt",
        "title_ur": "ورڈ ہنٹ (الفاظ کی تلاش)",
        "description_en": "Find hidden Physics, Chemistry, Biology & Math terms in an interactive grid.",
        "description_ur": "گرڈ میں چھپے ہوئے فزکس، کیمسٹری، بیالوجی اور ریاضی کے الفاظ تلاش کریں۔",
        "instructions_en": "Drag across letters or tap the start and end letter of each hidden vocabulary word to highlight it.",
        "instructions_ur": "چھپے ہوئے لفظ کے پہلے اور آخری حرف پر ٹیپ کریں یا انگلی پھیر کر لفظ منتخب کریں۔",
        "icon": "search",
        "accent_color": "amber",
        "default_difficulty": "medium",
        "estimated_minutes": 5,
        "supports_timer": True,
        "supports_textbook_scope": True,
        "display_order": 3,
    },
    {
        "slug": "math_sprint",
        "category": FunZoneCategory.SUBJECT_CHALLENGES,
        "title_en": "Math Sprint",
        "title_ur": "میتھ سپرنٹ (ریاضی چیلنج)",
        "description_en": "Solve verified textbook algebra, matrices & geometry problems against the clock.",
        "description_ur": "تصدیق شدہ نصابی کتاب سے الجبرا، قالب اور جیومیٹری کے سوالات حل کریں۔",
        "instructions_en": "Select your approved textbook and chapter, pick timed or untimed mode, and submit exact numerical or MCQ answers.",
        "instructions_ur": "اپنی نصابی کتاب اور باب منتخب کریں اور عددی یا کثیر الانتخابی جوابات درج کریں۔",
        "icon": "calculator",
        "accent_color": "blue",
        "default_difficulty": "medium",
        "estimated_minutes": 6,
        "supports_timer": True,
        "supports_textbook_scope": True,
        "display_order": 4,
    },
    {
        "slug": "label_diagram",
        "category": FunZoneCategory.SUBJECT_CHALLENGES,
        "title_en": "Label the Diagram",
        "title_ur": "ڈایاگرام پر نام لگائیں",
        "description_en": "Drag or tap labels onto verified Biology, Physics & Chemistry diagrams.",
        "description_ur": "بیالوجی، فزکس اور کیمسٹری کی ڈایاگرام پر درست حصوں کے نام لگائیں۔",
        "instructions_en": "Drag a label onto its numbered marker — or tap a label and tap a marker on mobile — then verify your diagram.",
        "instructions_ur": "لیبل کو نمبر والے نشان پر رکھیں یا موبائل پر پہلے لیبل اور پھر نشان پر ٹیپ کریں۔",
        "icon": "image",
        "accent_color": "green",
        "default_difficulty": "medium",
        "estimated_minutes": 5,
        "supports_timer": False,
        "supports_textbook_scope": True,
        "display_order": 5,
    },
    {
        "slug": "flashcard_arena",
        "category": FunZoneCategory.STUDY_GAMES,
        "title_en": "Flashcard Arena",
        "title_ur": "فلیش کارڈ ایرینا",
        "description_en": "Flip source-linked flashcards, bookmark key cards & master tough concepts.",
        "description_ur": "تصدیق شدہ فلیش کارڈز پلٹیں، اہم کارڈز محفوظ کریں اور مشکل تصورات دہرائیں۔",
        "instructions_en": "Flip each card to inspect the answer, then rate how well you knew it so Zuno schedules tough cards sooner.",
        "instructions_ur": "جواب دیکھنے کے لیے کارڈ پلٹیں اور اپنی تیاری کا درجہ منتخب کریں تاکہ مشکل کارڈز دوبارہ آئیں۔",
        "icon": "book",
        "accent_color": "green",
        "default_difficulty": "easy",
        "estimated_minutes": 4,
        "supports_timer": False,
        "supports_textbook_scope": True,
        "display_order": 6,
    },
    {
        "slug": "treasure_hunt",
        "category": FunZoneCategory.ADVENTURE_ZONE,
        "title_en": "Knowledge Treasure Hunt",
        "title_ur": "علم کا خزانہ (ایڈونچر)",
        "description_en": "Unlock interactive map checkpoints using clues, logic puzzles & science stages.",
        "description_ur": "نقشے کے مراحل، اشارے، پہیلیاں اور سائنسی سوالات حل کر کے خزانہ کھولیں۔",
        "instructions_en": "Clear each checkpoint on the adventure map in order. Your progress saves automatically after every stage!",
        "instructions_ur": "نقشے کے ہر مرحلے کو ترتیب سے مکمل کریں۔ ہر مرحلے کے بعد آپ کی پیش رفت محفوظ ہو جاتی ہے!",
        "icon": "compass",
        "accent_color": "coral",
        "default_difficulty": "medium",
        "estimated_minutes": 7,
        "supports_timer": False,
        "supports_textbook_scope": True,
        "display_order": 7,
    },
    {
        "slug": "science_lab",
        "category": FunZoneCategory.SCIENCE_ZONE,
        "title_en": "Virtual Science Lab",
        "title_ur": "ورچوئل سائنس لیب",
        "description_en": "Run safe interactive Physics, Biology & Chemistry simulations with live meters.",
        "description_ur": "فزکس، بیالوجی اور کیمسٹری کے محفوظ انٹرایکٹو تجربات آن لائن کریں۔",
        "instructions_en": "Adjust real scientific controls, observe deterministic outcomes, and complete the lab observation checkpoint.",
        "instructions_ur": "سائنسی کنٹرولز تبدیل کریں، نتائج کا مشاہدہ کریں اور آخر میں لیب سوال کا جواب دیں۔",
        "icon": "flask",
        "accent_color": "purple",
        "default_difficulty": "medium",
        "estimated_minutes": 6,
        "supports_timer": False,
        "supports_textbook_scope": True,
        "display_order": 8,
    },
]


def _default_content_packs() -> list[dict[str, Any]]:
    """Curated, scientifically accurate bilingual packs for all FunZone activities."""
    return [
        # ------------------------------------------------------------------
        # 1. MEMORY MATCH PACKS
        # ------------------------------------------------------------------
        {
            "activity_slug": "memory_match",
            "code": "mm_physics_formulas_v1",
            "subject_hint": "physics",
            "is_general_brain_game": False,
            "difficulty": "easy",
            "title_en": "Physics Laws & Core Formulas",
            "title_ur": "فزکس کے قوانین اور بنیادی کلیے",
            "description_en": "Match fundamental Matric Physics quantities with their formulas and SI units.",
            "description_ur": "میٹرک فزکس کے بنیادی قوانین اور کلیوں کو ان کے ناموں سے ملائیں۔",
            "source_reference": "Punjab Textbook Board — Physics (Laws of Motion, Work & Electricity)",
            "content": {
                "match_type": "formula_and_name",
                "pairs": [
                    {
                        "id": "p1",
                        "left_en": "Newton's Second Law",
                        "right_en": "F = ma",
                        "left_ur": "نیوٹن کا دوسرا قانون",
                        "right_ur": "F = ma",
                        "hint_en": "Force equals mass times acceleration.",
                        "hint_ur": "قوت، کمیت اور اسراع کے حاصل ضرب کے برابر ہے۔",
                        "explanation_en": "Newton's 2nd Law states F = m × a (measured in Newtons).",
                        "explanation_ur": "نیوٹن کے دوسرے قانون کے مطابق قوت F = m × a کے برابر ہے۔",
                    },
                    {
                        "id": "p2",
                        "left_en": "Ohm's Law",
                        "right_en": "V = IR",
                        "left_ur": "اوہم کا قانون",
                        "right_ur": "V = IR",
                        "hint_en": "Relates voltage, current, and resistance.",
                        "hint_ur": "وولٹیج، کرنٹ اور مزاحمت کا تعلق بیان کرتا ہے۔",
                        "explanation_en": "Ohm's Law: Potential difference V equals current I times resistance R.",
                        "explanation_ur": "اوہم کا قانون: پوٹینشل ڈفرنس V کرنٹ I اور مزاحمت R کے حاصل ضرب کے برابر ہے۔",
                    },
                    {
                        "id": "p3",
                        "left_en": "Kinetic Energy",
                        "right_en": "K.E. = ½mv²",
                        "left_ur": "حرکی توانائی (Kinetic Energy)",
                        "right_ur": "K.E. = ½mv²",
                        "hint_en": "Energy due to motion depends on velocity squared.",
                        "hint_ur": "حرکت کی وجہ سے پیدا ہونے والی توانائی رفتار کے مربع پر منحصر ہے۔",
                        "explanation_en": "Kinetic energy of a moving body of mass m and speed v is ½mv².",
                        "explanation_ur": "حرکت کرتے جسم کی حرکی توانائی ½mv² ہوتی ہے۔",
                    },
                    {
                        "id": "p4",
                        "left_en": "Wave Speed Equation",
                        "right_en": "v = fλ",
                        "left_ur": "ویو کی رفتار کی مساوات",
                        "right_ur": "v = fλ",
                        "hint_en": "Frequency multiplied by wavelength.",
                        "hint_ur": "فریکوئنسی اور ویو لینتھ کا حاصل ضرب۔",
                        "explanation_en": "Wave speed v equals frequency f times wavelength λ.",
                        "explanation_ur": "موج کی رفتار v فریکوئنسی f اور طولِ موج λ کے حاصل ضرب کے برابر ہے۔",
                    },
                    {
                        "id": "p5",
                        "left_en": "Density",
                        "right_en": "ρ = m / V",
                        "left_ur": "کثافت (Density)",
                        "right_ur": "ρ = m / V",
                        "hint_en": "Mass per unit volume.",
                        "hint_ur": "فی اکائی حجم کمیت۔",
                        "explanation_en": "Density ρ = mass / volume, with SI unit kg/m³.",
                        "explanation_ur": "کثافت کمیت اور حجم کا تناسب ہے (ρ = m / V)۔",
                    },
                    {
                        "id": "p6",
                        "left_en": "Gravitational Potential Energy",
                        "right_en": "P.E. = mgh",
                        "left_ur": "پوٹینشل انرجی (P.E.)",
                        "right_ur": "P.E. = mgh",
                        "hint_en": "Depends on mass, gravity g, and height h.",
                        "hint_ur": "کمیت، کشش ثقل g اور بلندی h پر منحصر ہے۔",
                        "explanation_en": "Gravitational potential energy stored at height h is mgh.",
                        "explanation_ur": "بلندی h پر جسم کی پوٹینشل انرجی mgh کے برابر ہوتی ہے۔",
                    },
                ],
            },
        },
        {
            "activity_slug": "memory_match",
            "code": "mm_chemistry_biology_v1",
            "subject_hint": "chemistry",
            "is_general_brain_game": False,
            "difficulty": "medium",
            "title_en": "Chemistry Formulas & Scientists",
            "title_ur": "کیمیائی فارمولے اور سائنسدان",
            "description_en": "Match compounds, chemical formulas, and foundational scientific discoveries.",
            "description_ur": "اہم کیمیائی مرکبات، فارمولے اور سائنسی دریافتوں کے جوڑے ملائیں۔",
            "source_reference": "Punjab Textbook Board — Chemistry & Biology (Fundamentals & Cell Biology)",
            "content": {
                "match_type": "scientist_and_formula",
                "pairs": [
                    {
                        "id": "c1",
                        "left_en": "Sulfuric Acid",
                        "right_en": "H₂SO₄",
                        "left_ur": "سلفیورک ایسڈ",
                        "right_ur": "H₂SO₄",
                        "hint_en": "Known as the King of Chemicals.",
                        "hint_ur": "اسے کیمیکلز کا بادشاہ کہا جاتا ہے۔",
                        "explanation_en": "H₂SO₄ is Sulfuric Acid, widely used in batteries and industry.",
                        "explanation_ur": "سلفیورک ایسڈ کا کیمیائی فارمولا H₂SO₄ ہے۔",
                    },
                    {
                        "id": "c2",
                        "left_en": "Glucose",
                        "right_en": "C₆H₁₂O₆",
                        "left_ur": "گلوکوز",
                        "right_ur": "C₆H₁₂O₆",
                        "hint_en": "Simple sugar produced during photosynthesis.",
                        "hint_ur": "ضیائی تالیف میں بننے والی سادہ شکر۔",
                        "explanation_en": "Photosynthesis produces Glucose with formula C₆H₁₂O₆.",
                        "explanation_ur": "ضیائی تالیف کے دوران گلوکوز C₆H₁₂O₆ بنتا ہے۔",
                    },
                    {
                        "id": "c3",
                        "left_en": "Robert Hooke",
                        "right_en": "Discovered the Cell",
                        "left_ur": "رابرٹ ہک",
                        "right_ur": "خلیہ (Cell) دریافت کیا",
                        "hint_en": "Observed cork tissue under a microscope in 1665.",
                        "hint_ur": "1665 میں مائیکروسکوپ سے کارک میں خلیات دیکھے۔",
                        "explanation_en": "Robert Hooke coined the term 'cell' in 1665.",
                        "explanation_ur": "رابرٹ ہک نے 1665 میں خلیہ (Cell) دریافت کیا۔",
                    },
                    {
                        "id": "c4",
                        "left_en": "Mitochondria",
                        "right_en": "Powerhouse of the Cell",
                        "left_ur": "مائٹوکونڈریا",
                        "right_ur": "خلیے کا پاور ہاؤس",
                        "hint_en": "Site of aerobic respiration producing ATP.",
                        "hint_ur": "یہاں تنفس کے ذریعے ATP توانائی بنتی ہے۔",
                        "explanation_en": "Mitochondria generate ATP energy through cellular respiration.",
                        "explanation_ur": "مائٹوکونڈریا خلیے کے لیے ATP کی شکل میں توانائی پیدا کرتے ہیں۔",
                    },
                    {
                        "id": "c5",
                        "left_en": "Avogadro's Number",
                        "right_en": "6.02 × 10²³",
                        "left_ur": "ایوگیڈرو نمبر",
                        "right_ur": "6.02 × 10²³",
                        "hint_en": "Number of particles in one mole.",
                        "hint_ur": "ایک مول میں ذرات کی تعداد۔",
                        "explanation_en": "One mole of any substance contains 6.02 × 10²³ particles.",
                        "explanation_ur": "کسی بھی مادے کے ایک مول میں 6.02 × 10²³ ذرات ہوتے ہیں۔",
                    },
                    {
                        "id": "c6",
                        "left_en": "Sodium Chloride",
                        "right_en": "NaCl",
                        "left_ur": "سوڈیم کلورائیڈ (عام نمک)",
                        "right_ur": "NaCl",
                        "hint_en": "Common table salt.",
                        "hint_ur": "کھانے کا عام نمک۔",
                        "explanation_en": "Table salt is Sodium Chloride (NaCl), an ionic compound.",
                        "explanation_ur": "کھانے کا نمک سوڈیم کلورائیڈ (NaCl) ایک آئنی مرکب ہے۔",
                    },
                ],
            },
        },
        # ------------------------------------------------------------------
        # 2. PUZZLE MASTER PACKS (Clearly labeled General Brain Games + Math Logic)
        # ------------------------------------------------------------------
        {
            "activity_slug": "puzzle_master",
            "code": "pm_logic_patterns_v1",
            "subject_hint": "mathematics",
            "is_general_brain_game": True,
            "difficulty": "medium",
            "title_en": "Number Sequences, Logic & Shape Puzzles",
            "title_ur": "عددی سلسلے، منطق اور اشکال کی پہیلیاں",
            "description_en": "General Brain Game — sharpen pattern recognition, sequences, shape ordering & math riddles.",
            "description_ur": "جنرل برین گیم — عددی پیٹرن، منطقی استدلال، اشکال کی ترتیب اور ریاضی کی پہیلیاں۔",
            "source_reference": "General Brain Game — Quantitative & Logical Reasoning Pack",
            "content": {
                "puzzles": [
                    {
                        "id": "pz1",
                        "puzzle_type": "number_sequence",
                        "prompt_en": "Find the next number in the sequence: 2, 6, 12, 20, 30, ?",
                        "prompt_ur": "اس عددی سلسلے کا اگلا عدد معلوم کریں: 2, 6, 12, 20, 30, ?",
                        "visual_tokens": ["2", "6", "12", "20", "30", "?"],
                        "input_mode": "mcq",
                        "options_en": ["40", "42", "44", "38"],
                        "options_ur": ["40", "42", "44", "38"],
                        "correct_answer": "42",
                        "hint_en": "Look at the differences: +4, +6, +8, +10, so next is +12!",
                        "hint_ur": "اعداد کا فرق دیکھیں: +4، +6، +8، +10، اس لیے اگلا فرق +12 ہوگا!",
                        "explanation_en": "Each term is n(n+1): 1×2=2, 2×3=6, 3×4=12, 4×5=20, 5×6=30, 6×7=42.",
                        "explanation_ur": "فرق ہر بار 2 بڑھتا ہے: 30 + 12 = 42۔",
                    },
                    {
                        "id": "pz2",
                        "puzzle_type": "missing_number",
                        "prompt_en": "Find the missing number in the square pattern: 9, 16, 25, ?, 49, 64",
                        "prompt_ur": "مربع اعداد کے پیٹرن میں غائب عدد تلاش کریں: 9, 16, 25, ?, 49, 64",
                        "visual_tokens": ["9", "16", "25", "?", "49", "64"],
                        "input_mode": "mcq",
                        "options_en": ["32", "35", "36", "40"],
                        "options_ur": ["32", "35", "36", "40"],
                        "correct_answer": "36",
                        "hint_en": "These are consecutive perfect squares: 3², 4², 5², ?, 7², 8².",
                        "hint_ur": "یہ مسلسل مکمل مربع اعداد ہیں: 3²، 4²، 5²، ?، 7²، 8²۔",
                        "explanation_en": "6² = 36 completes the sequence of perfect squares.",
                        "explanation_ur": "6 کا مربع 36 ہے جو سلسلے کو مکمل کرتا ہے۔",
                    },
                    {
                        "id": "pz3",
                        "puzzle_type": "shape_arrangement",
                        "prompt_en": "Arrange these polygons in order from FEWEST sides to MOST sides:",
                        "prompt_ur": "ان کثیر الاضلاع اشکال کو کم اضلاع سے زیادہ اضلاع کی ترتیب میں لگائیں:",
                        "input_mode": "order",
                        "items_en": ["Triangle (3)", "Square (4)", "Pentagon (5)", "Hexagon (6)"],
                        "items_ur": ["مثلث (3 اضلاع)", "مربع (4 اضلاع)", "مخمس (5 اضلاع)", "مسدس (6 اضلاع)"],
                        "shuffled_order_indices": [2, 0, 3, 1],
                        "correct_order_indices": [0, 1, 2, 3],
                        "hint_en": "Start with Triangle (3 sides) and end with Hexagon (6 sides).",
                        "hint_ur": "مثلث (3 اضلاع) سے شروع کریں اور مسدس (6 اضلاع) پر ختم کریں۔",
                        "explanation_en": "Triangle (3) → Square (4) → Pentagon (5) → Hexagon (6).",
                        "explanation_ur": "درست ترتیب: مثلث (3) ← مربع (4) ← مخمس (5) ← مسدس (6)۔",
                    },
                    {
                        "id": "pz4",
                        "puzzle_type": "logical_reasoning",
                        "prompt_en": "If Aisha is taller than Bilal, and Bilal is taller than Danish, who is the shortest?",
                        "prompt_ur": "اگر عائشہ بلال سے لمبی ہے، اور بلال دانش سے لمبا ہے، تو سب سے چھوٹا قد کس کا ہے؟",
                        "input_mode": "mcq",
                        "options_en": ["Aisha", "Bilal", "Danish", "Cannot be determined"],
                        "options_ur": ["عائشہ", "بلال", "دانش", "معلوم نہیں کیا جا سکتا"],
                        "correct_answer": "Danish",
                        "correct_answer_ur": "دانش",
                        "hint_en": "Order them from tallest to shortest: Aisha > Bilal > ?",
                        "hint_ur": "لمبائی کی ترتیب بنائیں: عائشہ > بلال > ?",
                        "explanation_en": "By transitive order: Aisha > Bilal > Danish, so Danish is shortest.",
                        "explanation_ur": "ترتیب کے مطابق عائشہ > بلال > دانش، لہٰذا دانش کا قد سب سے چھوٹا ہے۔",
                    },
                    {
                        "id": "pz5",
                        "puzzle_type": "math_riddle",
                        "prompt_en": "I am a two-digit number. My tens digit is 3 more than my ones digit, and the sum of my digits is 9. What number am I?",
                        "prompt_ur": "میں دو ہندسوں کا عدد ہوں۔ میرا دہائی کا ہندسہ اکائی کے ہندسے سے 3 زیادہ ہے، اور دونوں ہندسوں کا مجموعہ 9 ہے۔ میں کون سا عدد ہوں؟",
                        "input_mode": "mcq",
                        "options_en": ["54", "63", "72", "36"],
                        "options_ur": ["54", "63", "72", "36"],
                        "correct_answer": "63",
                        "hint_en": "Let ones digit = x, tens digit = x + 3. Solve x + (x + 3) = 9.",
                        "hint_ur": "فرض کریں اکائی = x اور دہائی = x + 3۔ مساوات حل کریں: x + (x + 3) = 9۔",
                        "explanation_en": "2x + 3 = 9 ⇒ x = 3, tens = 6. The number is 63.",
                        "explanation_ur": "2x + 3 = 9 ⇒ x = 3 اور دہائی 6 ہے۔ لہٰذا مطلوبہ عدد 63 ہے۔",
                    },
                ]
            },
        },
        # ------------------------------------------------------------------
        # 3. WORD HUNT PACKS (English + Native Urdu Grid Support!)
        # ------------------------------------------------------------------
        {
            "activity_slug": "word_hunt",
            "code": "wh_science_vocab_v1",
            "subject_hint": "physics",
            "is_general_brain_game": False,
            "difficulty": "medium",
            "title_en": "Matric Science & Math Vocabulary Hunt",
            "title_ur": "سائنس اور ریاضی کے الفاظ کی تلاش",
            "description_en": "Discover key Physics, Chemistry, Biology & Math vocabulary hidden in the grid.",
            "description_ur": "گرڈ میں چھپے ہوئے فزکس، کیمسٹری، بیالوجی اور ریاضی کے اہم الفاظ تلاش کریں۔",
            "source_reference": "Punjab Textbook Board — Class 9 & 10 Science & Mathematics Glossary",
            "content": {
                "words_en": [
                    {"word": "ATOM", "clue": "Smallest unit of an element preserving chemical properties."},
                    {"word": "FORCE", "clue": "Push or pull that changes an object's motion (F = ma)."},
                    {"word": "CELL", "clue": "Basic structural and functional unit of living organisms."},
                    {"word": "ACID", "clue": "Substance with pH below 7 that turns blue litmus red."},
                    {"word": "WAVE", "clue": "Disturbance transferring energy through a medium or space."},
                    {"word": "ANGLE", "clue": "Figure formed by two rays sharing a common vertex."},
                ],
                "words_ur": [
                    {"word": "قوت", "clue": "وہ اثر جو کسی جسم کی حرکت یا سکون کی حالت بدل دے (Force)۔"},
                    {"word": "خلیہ", "clue": "جانداروں کی بنیادی ساختی اور فعلی اکائی (Cell)۔"},
                    {"word": "ایٹم", "clue": "کسی عنصر کا سب سے چھوٹا ذرہ (Atom)۔"},
                    {"word": "زاویہ", "clue": "دو شعاعوں کے مشترکہ نقطے سے بننے والی شکل (Angle)۔"},
                    {"word": "تیزاب", "clue": "ایسا مادہ جس کا pH سات سے کم ہو (Acid)۔"},
                    {"word": "موج", "clue": "توانائی کی منتقلی کا ذریعہ (Wave)۔"},
                ],
            },
        },
        # ------------------------------------------------------------------
        # 5. LABEL THE DIAGRAM PACKS (Normalized 0..100 coordinates + Responsive SVG)
        # ------------------------------------------------------------------
        {
            "activity_slug": "label_diagram",
            "code": "diag_plant_cell_v1",
            "subject_hint": "biology",
            "is_general_brain_game": False,
            "difficulty": "easy",
            "title_en": "Structure of a Plant Cell",
            "title_ur": "پودے کے خلیے کی ساخت (Plant Cell)",
            "description_en": "Identify the major organelles of a eukaryotic plant cell.",
            "description_ur": "پودے کے خلیے کے اہم حصوں (Organelles) کی شناخت کریں۔",
            "source_reference": "Punjab Textbook Board — Biology Class 9 (Chapter 4: Cells and Tissues)",
            "content": {
                "diagram_key": "plant_cell",
                "markers": [
                    {
                        "id": "m1",
                        "number": 1,
                        "x": 14,
                        "y": 24,
                        "label_en": "Cell Wall",
                        "label_ur": "سیل وال (خلوی دیوار)",
                        "explanation_en": "Rigid outer cellulose layer that gives strength and shape to plant cells.",
                        "explanation_ur": "سیلولوز کی سخت بیرونی تہہ جو پودے کے خلیے کو شکل اور سہارا دیتی ہے۔",
                    },
                    {
                        "id": "m2",
                        "number": 2,
                        "x": 54,
                        "y": 48,
                        "label_en": "Large Central Vacuole",
                        "label_ur": "بڑا مرکزی ویکیول",
                        "explanation_en": "Fluid-filled sac that maintains turgor pressure and stores water.",
                        "explanation_ur": "پانی اور غذائی اجزا ذخیرہ کرنے والا بڑا تھیلا جو خلیے کو تناؤ دیتا ہے۔",
                    },
                    {
                        "id": "m3",
                        "number": 3,
                        "x": 28,
                        "y": 44,
                        "label_en": "Nucleus",
                        "label_ur": "نیوکلیس (مرکزہ)",
                        "explanation_en": "Control center containing DNA that directs all cellular activities.",
                        "explanation_ur": "خلیے کا کنٹرول سینٹر جس میں DNA موجود ہوتا ہے۔",
                    },
                    {
                        "id": "m4",
                        "number": 4,
                        "x": 76,
                        "y": 32,
                        "label_en": "Chloroplast",
                        "label_ur": "کلوروپلاسٹ",
                        "explanation_en": "Green organelle containing chlorophyll where photosynthesis occurs.",
                        "explanation_ur": "سبز حصہ جس میں کلوروفل ہوتا ہے اور ضیائی تالیف کا عمل ہوتا ہے۔",
                    },
                    {
                        "id": "m5",
                        "number": 5,
                        "x": 72,
                        "y": 72,
                        "label_en": "Mitochondrion",
                        "label_ur": "مائٹوکونڈریا",
                        "explanation_en": "Powerhouse of the cell where aerobic respiration produces ATP.",
                        "explanation_ur": "خلیے کا پاور ہاؤس جہاں تنفس کے ذریعے توانائی (ATP) بنتی ہے۔",
                    },
                ],
            },
        },
        {
            "activity_slug": "label_diagram",
            "code": "diag_electric_circuit_v1",
            "subject_hint": "physics",
            "is_general_brain_game": False,
            "difficulty": "medium",
            "title_en": "Simple DC Electric Circuit",
            "title_ur": "سادہ برقی سرکٹ (Electric Circuit)",
            "description_en": "Label the battery, switch, ammeter, resistor & voltmeter in a DC circuit.",
            "description_ur": "سادہ برقی سرکٹ میں بیٹری، سوئچ، ایم میٹر، رزسٹر اور وولٹ میٹر کی شناخت کریں۔",
            "source_reference": "Punjab Textbook Board — Physics Class 10 (Current Electricity)",
            "content": {
                "diagram_key": "electric_circuit",
                "markers": [
                    {
                        "id": "e1",
                        "number": 1,
                        "x": 16,
                        "y": 50,
                        "label_en": "Battery (DC Source)",
                        "label_ur": "بیٹری (برقی ماخذ)",
                        "explanation_en": "Provides electrical potential difference (voltage) to drive current.",
                        "explanation_ur": "سرکٹ میں کرنٹ چلانے کے لیے پوٹینشل ڈفرنس (وولٹیج) فراہم کرتی ہے۔",
                    },
                    {
                        "id": "e2",
                        "number": 2,
                        "x": 45,
                        "y": 19,
                        "label_en": "Ammeter (Series)",
                        "label_ur": "ایم میٹر (سیریز میں)",
                        "explanation_en": "Measures electric current in Amperes and is always connected in series.",
                        "explanation_ur": "برقی کرنٹ (ایمپئیر) کی پیمائش کرتا ہے اور ہمیشہ سیریز میں جوڑا جاتا ہے۔",
                    },
                    {
                        "id": "e3",
                        "number": 3,
                        "x": 76,
                        "y": 24,
                        "label_en": "Resistor (R)",
                        "label_ur": "رزسٹر / مزاحمت (R)",
                        "explanation_en": "Opposes the flow of electric current according to R = V / I.",
                        "explanation_ur": "برقی کرنٹ کے بہاؤ میں رکاوٹ پیدا کرتا ہے (R = V / I)۔",
                    },
                    {
                        "id": "e4",
                        "number": 4,
                        "x": 76,
                        "y": 53,
                        "label_en": "Voltmeter (Parallel)",
                        "label_ur": "وولٹ میٹر (متوازی)",
                        "explanation_en": "Measures potential difference across the resistor and is connected in parallel.",
                        "explanation_ur": "رزسٹر کے آر پار وولٹیج ناپتا ہے اور ہمیشہ متوازی (Parallel) لگتا ہے۔",
                    },
                    {
                        "id": "e5",
                        "number": 5,
                        "x": 48,
                        "y": 82,
                        "label_en": "Switch (Key)",
                        "label_ur": "سوئچ (بٹن)",
                        "explanation_en": "Opens or closes the circuit to control current flow.",
                        "explanation_ur": "سرکٹ کو کھولنے یا بند کر کے کرنٹ کو کنٹرول کرتا ہے۔",
                    },
                ],
            },
        },
        {
            "activity_slug": "label_diagram",
            "code": "diag_atomic_structure_v1",
            "subject_hint": "chemistry",
            "is_general_brain_game": False,
            "difficulty": "easy",
            "title_en": "Bohr's Atomic Structure Model",
            "title_ur": "بوہر کا ایٹمی ماڈل (Atomic Structure)",
            "description_en": "Label protons, neutrons, electrons, nucleus, and valence shell in an atom.",
            "description_ur": "ایٹم میں پروٹان، نیوٹران، الیکٹران، نیوکلیس اور مدار (شیل) کی شناخت کریں۔",
            "source_reference": "Punjab Textbook Board — Chemistry Class 9 (Structure of Atoms)",
            "content": {
                "diagram_key": "atom_model",
                "markers": [
                    {
                        "id": "a1",
                        "number": 1,
                        "x": 50,
                        "y": 50,
                        "label_en": "Nucleus",
                        "label_ur": "نیوکلیس (مرکزہ)",
                        "explanation_en": "Dense central core of the atom holding protons and neutrons.",
                        "explanation_ur": "ایٹم کا مرکزی حصہ جہاں پروٹان اور نیوٹران موجود ہوتے ہیں۔",
                    },
                    {
                        "id": "a2",
                        "number": 2,
                        "x": 44,
                        "y": 46,
                        "label_en": "Proton (+)",
                        "label_ur": "پروٹان (+)",
                        "explanation_en": "Positively charged particle in the nucleus; defines atomic number Z.",
                        "explanation_ur": "مثبت چارج والا ذرہ جو نیوکلیس میں ہوتا ہے اور ایٹمی نمبر طے کرتا ہے۔",
                    },
                    {
                        "id": "a3",
                        "number": 3,
                        "x": 56,
                        "y": 54,
                        "label_en": "Neutron (0)",
                        "label_ur": "نیوٹران (0)",
                        "explanation_en": "Neutral particle with no charge located inside the nucleus.",
                        "explanation_ur": "نیوکلیس میں موجود بغیر چارج والا ذرہ۔",
                    },
                    {
                        "id": "a4",
                        "number": 4,
                        "x": 79,
                        "y": 32,
                        "label_en": "Electron (−)",
                        "label_ur": "الیکٹران (−)",
                        "explanation_en": "Negatively charged particle revolving around the nucleus in shells.",
                        "explanation_ur": "منفی چارج والا ذرہ جو نیوکلیس کے گرد مداروں میں گردش کرتا ہے۔",
                    },
                    {
                        "id": "a5",
                        "number": 5,
                        "x": 20,
                        "y": 72,
                        "label_en": "Valence Shell (Orbit)",
                        "label_ur": "بیرونی مدار (Valence Shell)",
                        "explanation_en": "Outermost energy level that participates in chemical bonding.",
                        "explanation_ur": "سب سے بیرونی مدار جو کیمیائی بانڈ بنانے میں حصہ لیتا ہے۔",
                    },
                ],
            },
        },
        # ------------------------------------------------------------------
        # 7. KNOWLEDGE TREASURE HUNT MISSIONS (Multi-stage Checkpoints!)
        # ------------------------------------------------------------------
        {
            "activity_slug": "treasure_hunt",
            "code": "th_lost_science_treasure_v1",
            "subject_hint": "physics",
            "is_general_brain_game": False,
            "difficulty": "medium",
            "title_en": "The Lost Science Treasure",
            "title_ur": "گمشدہ سائنسی خزانے کی تلاش",
            "description_en": "Journey across 5 checkpoints — decode Physics clues, logic locks, formula matches & biology diagrams to unlock the treasure chest!",
            "description_ur": "5 دلچسپ مراحل طے کریں — فزکس کے اشارے، منطقی تالے، کلیے اور سائنسی سوالات حل کر کے خزانہ کھولیں!",
            "source_reference": "Punjab Textbook Board — Matric Science & Mathematics Expedition",
            "content": {
                "mission_theme": "island_expedition",
                "treasure_title_en": "Golden Crown of Punjab Scholars",
                "treasure_title_ur": "پنجاب اسکالرز کا سنہری تاج",
                "stages": [
                    {
                        "stage_number": 1,
                        "id": "st1",
                        "stage_type": "clue_mcq",
                        "location_en": "Harbor of Motion",
                        "location_ur": "حرکت کی بندرگاہ",
                        "prompt_en": "Clue 1: A sailor drops a stone from a mast. What is the SI unit of the force of gravity pulling it down?",
                        "prompt_ur": "اشارہ 1: کششِ ثقل کی قوت (Force) کی بین الاقوامی اکائی (SI Unit) کیا ہے؟",
                        "options_en": ["Joule (J)", "Newton (N)", "Watt (W)", "Pascal (Pa)"],
                        "options_ur": ["جول (J)", "نیوٹن (N)", "واٹ (W)", "پاسکل (Pa)"],
                        "correct_answer": "Newton (N)",
                        "correct_answer_ur": "نیوٹن (N)",
                        "hint_en": "Named after Sir Isaac Newton (1 N = 1 kg·m/s²).",
                        "hint_ur": "یہ اکائی سر آئزک نیوٹن کے نام پر رکھی گئی ہے۔",
                        "explanation_en": "Force is measured in Newtons (N), where 1 N = 1 kg·m/s².",
                        "explanation_ur": "قوت کی SI اکائی نیوٹن (N) ہے۔",
                    },
                    {
                        "stage_number": 2,
                        "id": "st2",
                        "stage_type": "logic_puzzle",
                        "location_en": "Bridge of Numbers",
                        "location_ur": "اعداد کا پل",
                        "prompt_en": "The stone bridge lock needs the next number: 3, 6, 12, 24, ?",
                        "prompt_ur": "پل کا تالا کھولنے کے لیے اگلا عدد منتخب کریں: 3, 6, 12, 24, ?",
                        "options_en": ["36", "42", "48", "50"],
                        "options_ur": ["36", "42", "48", "50"],
                        "correct_answer": "48",
                        "correct_answer_ur": "48",
                        "hint_en": "Each number doubles the previous number (×2).",
                        "hint_ur": "ہر عدد پچھلے عدد کا دگنا (×2) ہے۔",
                        "explanation_en": "24 × 2 = 48 unlocks the Bridge of Numbers!",
                        "explanation_ur": "24 کو 2 سے ضرب دینے پر 48 آتا ہے۔",
                    },
                    {
                        "stage_number": 3,
                        "id": "st3",
                        "stage_type": "matching",
                        "location_en": "Alchemy Cavern",
                        "location_ur": "کیمیا کا غار",
                        "prompt_en": "Match the chemical formula H₂O with its chemical name to light the torch:",
                        "prompt_ur": "مشعل جلانے کے لیے H₂O کا درست کیمیائی نام منتخب کریں:",
                        "options_en": ["Carbon Dioxide", "Water (Dihydrogen Monoxide)", "Hydrogen Peroxide", "Ammonia"],
                        "options_ur": ["کاربن ڈائی آکسائیڈ", "پانی (H₂O)", "ہائیڈروجن پرآکسائیڈ", "امونیا"],
                        "correct_answer": "Water (Dihydrogen Monoxide)",
                        "correct_answer_ur": "پانی (H₂O)",
                        "hint_en": "Two Hydrogen atoms bonded to one Oxygen atom.",
                        "hint_ur": "ہائیڈروجن کے دو ایٹم اور آکسیجن کا ایک ایٹم۔",
                        "explanation_en": "H₂O is pure water — essential for life and chemical solutions.",
                        "explanation_ur": "H₂O خالص پانی کا کیمیائی فارمولا ہے۔",
                    },
                    {
                        "stage_number": 4,
                        "id": "st4",
                        "stage_type": "diagram_clue",
                        "location_en": "Emerald Forest Gate",
                        "location_ur": "سبز جنگل کا دروازہ",
                        "diagram_key": "plant_cell",
                        "prompt_en": "Inspect the Plant Cell gate! Which green organelle traps sunlight for photosynthesis?",
                        "prompt_ur": "پودے کے خلیے کو دیکھیں! کون سا سبز حصہ ضیائی تالیف کے لیے سورج کی روشنی جذب کرتا ہے؟",
                        "options_en": ["Mitochondria", "Chloroplast", "Ribosome", "Cell Wall"],
                        "options_ur": ["مائٹوکونڈریا", "کلوروپلاسٹ", "رائبوسوم", "سیل وال"],
                        "correct_answer": "Chloroplast",
                        "correct_answer_ur": "کلوروپلاسٹ",
                        "hint_en": "It contains the green pigment chlorophyll.",
                        "hint_ur": "اس میں سبز مادہ کلوروفل پایا جاتا ہے۔",
                        "explanation_en": "Chloroplasts carry out photosynthesis in plant cells.",
                        "explanation_ur": "کلوروپلاسٹ میں ضیائی تالیف کا عمل ہوتا ہے۔",
                    },
                    {
                        "stage_number": 5,
                        "id": "st5",
                        "stage_type": "final_vault",
                        "location_en": "Vault of Ohm",
                        "location_ur": "خزانے کا دروازہ",
                        "prompt_en": "Final Vault Code! If a 12 V battery drives current through a 4 Ω resistor, what is the current I = V / R?",
                        "prompt_ur": "آخری کوڈ! اگر 12 V بیٹری کو 4 Ω رزسٹر سے جوڑا جائے تو کرنٹ I = V / R کتنا ہوگا؟",
                        "options_en": ["2 A", "3 A", "4 A", "8 A"],
                        "options_ur": ["2 A", "3 A", "4 A", "8 A"],
                        "correct_answer": "3 A",
                        "correct_answer_ur": "3 A",
                        "hint_en": "Use Ohm's Law: I = 12 ÷ 4.",
                        "hint_ur": "اوہم کا قانون استعمال کریں: I = 12 ÷ 4۔",
                        "explanation_en": "By Ohm's Law, I = V / R = 12 V / 4 Ω = 3 A. Treasure unlocked!",
                        "explanation_ur": "اوہم کے قانون کے مطابق I = 12 / 4 = 3 A۔ مبارک ہو! خزانہ کھل گیا!",
                    },
                ],
            },
        },
        # ------------------------------------------------------------------
        # 8. VIRTUAL SCIENCE LAB EXPERIMENTS (6 Safe Deterministic Simulations)
        # ------------------------------------------------------------------
        {
            "activity_slug": "science_lab",
            "code": "lab_circuit_builder_v1",
            "subject_hint": "physics",
            "is_general_brain_game": False,
            "difficulty": "easy",
            "title_en": "Circuit Builder (Ohm's Law Lab)",
            "title_ur": "سرکٹ بلڈر (اوہم کا قانون)",
            "description_en": "Adjust voltage, resistance & switch state to observe real-time current I = V/R and bulb brightness.",
            "description_ur": "وولٹیج، مزاحمت اور سوئچ تبدیل کر کے برقی کرنٹ I = V/R اور بلب کی روشنی کا مشاہدہ کریں۔",
            "source_reference": "Punjab Textbook Board — Physics Class 10 (Ohm's Law & DC Circuits)",
            "content": {
                "experiment_key": "circuit_builder",
                "objectives_en": [
                    "Close the switch so electric current flows through the closed loop.",
                    "Test how increasing Voltage (V) increases Current (I = V / R).",
                    "Test how increasing Resistance (R) reduces Current and dims the bulb.",
                ],
                "objectives_ur": [
                    "سوئچ بند (ON) کریں تاکہ مکمل سرکٹ میں کرنٹ بہہ سکے۔",
                    "دیکھیں کہ وولٹیج (V) بڑھانے سے کرنٹ (I = V / R) کیسے بڑھتا ہے۔",
                    "مشاہدہ کریں کہ مزاحمت (R) بڑھانے سے کرنٹ کم اور بلب مدھم ہو جاتا ہے۔",
                ],
                "assessment": {
                    "prompt_en": "In your simulation, with switch CLOSED, Voltage = 12 V, and Resistance = 4 Ω, what current flows through the circuit?",
                    "prompt_ur": "تجربے کے مطابق اگر سوئچ بند (ON) ہو، وولٹیج 12 V اور مزاحمت 4 Ω ہو تو کرنٹ کتنا ہوگا؟",
                    "options_en": ["0 A", "2 A", "3 A", "48 A"],
                    "options_ur": ["0 A", "2 A", "3 A", "48 A"],
                    "correct_answer": "3 A",
                    "hint_en": "Divide Voltage by Resistance: I = V / R.",
                    "hint_ur": "وولٹیج کو مزاحمت پر تقسیم کریں: I = V / R۔",
                    "explanation_en": "By Ohm's Law, I = V / R = 12 V / 4 Ω = 3 A.",
                    "explanation_ur": "اوہم کے قانون کے مطابق I = 12 / 4 = 3 A۔",
                },
            },
        },
        {
            "activity_slug": "science_lab",
            "code": "lab_magnet_explorer_v1",
            "subject_hint": "physics",
            "is_general_brain_game": False,
            "difficulty": "easy",
            "title_en": "Magnet Explorer (Poles & Materials)",
            "title_ur": "مقناطیس ایکسپلورر (قطبین اور مواد)",
            "description_en": "Flip magnetic poles, vary distance & test ferromagnetic vs non-magnetic materials safely.",
            "description_ur": "مقناطیسی قطبین، فاصلہ اور مختلف مواد (لوہا، تانبا، پلاسٹک) کا مقناطیسی عمل دیکھیں۔",
            "source_reference": "Punjab Textbook Board — Physics (Magnetism & Electromagnetism)",
            "content": {
                "experiment_key": "magnet_explorer",
                "objectives_en": [
                    "Observe that opposite poles (N–S) attract while like poles (N–N / S–S) repel.",
                    "Measure how magnetic force decreases rapidly as distance increases.",
                    "Classify Iron & Steel as magnetic, and Copper & Plastic as non-magnetic.",
                ],
                "objectives_ur": [
                    "مشاہدہ کریں کہ مخالف قطبین (N–S) کشش اور یکساں قطبین (N–N) دفع کرتے ہیں۔",
                    "دیکھیں کہ فاصلہ بڑھنے پر مقناطیسی قوت کم ہو جاتی ہے۔",
                    "لوہے اور اسٹیل کو مقناطیسی جبکہ تانبے اور پلاسٹک کو غیر مقناطیسی شناخت کریں۔",
                ],
                "assessment": {
                    "prompt_en": "Which pair of materials are BOTH strongly attracted by a bar magnet?",
                    "prompt_ur": "ان میں سے کون سے دونوں مواد مقناطیس کی طرف کشش ہوتے ہیں؟",
                    "options_en": ["Iron Nail & Steel Clip", "Copper Wire & Plastic Ruler", "Plastic Ruler & Iron Nail", "Copper Wire & Wood"],
                    "options_ur": ["لوہے کی کیل اور اسٹیل کلپ", "تانبے کی تار اور پلاسٹک", "پلاسٹک اور لوہے کی کیل", "تانبا اور لکڑی"],
                    "correct_answer": "Iron Nail & Steel Clip",
                    "correct_answer_ur": "لوہے کی کیل اور اسٹیل کلپ",
                    "hint_en": "Ferromagnetic materials contain iron, nickel, or cobalt.",
                    "hint_ur": "مقناطیسی مواد میں لوہا یا اسٹیل شامل ہوتا ہے۔",
                    "explanation_en": "Iron and Steel are ferromagnetic and strongly attracted to magnets; copper and plastic are non-magnetic.",
                    "explanation_ur": "لوہا اور اسٹیل مقناطیسی مواد ہیں جبکہ تانبا اور پلاسٹک غیر مقناطیسی ہیں۔",
                },
            },
        },
        {
            "activity_slug": "science_lab",
            "code": "lab_plant_growth_v1",
            "subject_hint": "biology",
            "is_general_brain_game": False,
            "difficulty": "easy",
            "title_en": "Plant Growth & Photosynthesis Lab",
            "title_ur": "پودے کی نشوونما اور ضیائی تالیف",
            "description_en": "Control sunlight, water & CO₂ to measure photosynthesis rate, O₂ output & plant growth.",
            "description_ur": "سورج کی روشنی، پانی اور کاربن ڈائی آکسائیڈ بدل کر ضیائی تالیف اور پودے کی بڑھوتری دیکھیں۔",
            "source_reference": "Punjab Textbook Board — Biology Class 9 (Bioenergetics & Photosynthesis)",
            "content": {
                "experiment_key": "plant_growth",
                "objectives_en": [
                    "Balance Sunlight, Water, and CO₂ to achieve optimal photosynthesis.",
                    "Observe limiting factors: zero sunlight stops O₂ bubble production.",
                    "Observe that excessive waterlogging reduces root oxygen and slows growth.",
                ],
                "objectives_ur": [
                    "بہترین ضیائی تالیف کے لیے روشنی، پانی اور CO₂ میں توازن پیدا کریں۔",
                    "دیکھیں کہ روشنی صفر ہونے پر آکسیجن کی پیداوار رک جاتی ہے۔",
                    "مناسب مقدار میں پانی اور روشنی سے پودے کی تیز نشوونما کا مشاہدہ کریں۔",
                ],
                "assessment": {
                    "prompt_en": "What gas is released as bubbles when a green plant receives adequate sunlight, water, and CO₂?",
                    "prompt_ur": "مناسب روشنی، پانی اور CO₂ ملنے پر سبز پودا ضیائی تالیف میں کون سی گیس خارج کرتا ہے؟",
                    "options_en": ["Oxygen (O₂)", "Nitrogen (N₂)", "Methane (CH₄)", "Carbon Monoxide (CO)"],
                    "options_ur": ["آکسیجن (O₂)", "نائٹروجن (N₂)", "میتھین (CH₄)", "کاربن مونو آکسائیڈ (CO)"],
                    "correct_answer": "Oxygen (O₂)",
                    "correct_answer_ur": "آکسیجن (O₂)",
                    "hint_en": "Photosynthesis: 6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂.",
                    "hint_ur": "ضیائی تالیف کی مساوات یاد کریں: گلوکوز کے ساتھ آکسیجن بنتی ہے۔",
                    "explanation_en": "Green plants release Oxygen (O₂) during photosynthesis.",
                    "explanation_ur": "ضیائی تالیف کے عمل میں پودے آکسیجن (O₂) گیس خارج کرتے ہیں۔",
                },
            },
        },
        {
            "activity_slug": "science_lab",
            "code": "lab_states_of_matter_v1",
            "subject_hint": "chemistry",
            "is_general_brain_game": False,
            "difficulty": "easy",
            "title_en": "States of Matter & Particle Motion",
            "title_ur": "مادے کی حالتیں اور ذرات کی حرکت",
            "description_en": "Heat or cool pure water from -20°C to 130°C to observe Solid, Liquid & Gas particle behavior.",
            "description_ur": "پانی کو -20°C سے 130°C تک گرم یا ٹھنڈا کر کے ٹھوس، مائع اور گیس کے ذرات کی حرکت دیکھیں۔",
            "source_reference": "Punjab Textbook Board — Chemistry Class 9 (Physical States of Matter)",
            "content": {
                "experiment_key": "states_of_matter",
                "objectives_en": [
                    "Observe particles vibrating in fixed positions below 0°C (Solid Ice).",
                    "Cross 0°C (melting point) to see particles sliding past each other (Liquid Water).",
                    "Cross 100°C (boiling point) to see high-speed free particles (Water Vapor / Gas).",
                ],
                "objectives_ur": [
                    "0°C سے نیچے ٹھوس برف میں ذرات کی ارتعاشی حرکت دیکھیں۔",
                    "0°C (نقطہ پگھلاؤ) کے بعد مائع حالت میں ذرات کا بہاؤ دیکھیں۔",
                    "100°C (نقطہ ابال) کے بعد گیس کے ذرات کی تیز اور آزاد حرکت کا مشاہدہ کریں۔",
                ],
                "assessment": {
                    "prompt_en": "At standard atmospheric pressure (1 atm), at what temperature does pure liquid water boil into gas (steam)?",
                    "prompt_ur": "معیاری فضائی دباؤ (1 atm) پر خالص پانی کس درجہ حرارت پر ابل کر گیس (بھاپ) بنتا ہے؟",
                    "options_en": ["0°C", "50°C", "100°C", "212°C"],
                    "options_ur": ["0°C", "50°C", "100°C", "212°C"],
                    "correct_answer": "100°C",
                    "hint_en": "Move the temperature slider to the boiling phase change.",
                    "hint_ur": "درجہ حرارت سلائیڈر کو مائع سے گیس کی تبدیلی تک لے جائیں۔",
                    "explanation_en": "Pure water melts at 0°C and boils at 100°C at 1 atm pressure.",
                    "explanation_ur": "معیاری دباؤ پر خالص پانی کا نقطہ ابال 100°C ہے۔",
                },
            },
        },
        {
            "activity_slug": "science_lab",
            "code": "lab_microscope_explorer_v1",
            "subject_hint": "biology",
            "is_general_brain_game": False,
            "difficulty": "medium",
            "title_en": "Microscope Explorer (Cell Slides)",
            "title_ur": "مائیکروسکوپ ایکسپلورر (خلیاتی سلائیڈز)",
            "description_en": "Switch 4×, 10× & 40× objective lenses and focus onion peel & leaf stomata slides.",
            "description_ur": "4×، 10× اور 40× لینز بدل کر پیاز کے خلیات اور پتے کے اسٹومیٹا پر فوکس کریں۔",
            "source_reference": "Punjab Textbook Board — Biology Class 9 (Microscopy & Cell Structure)",
            "content": {
                "experiment_key": "microscope_explorer",
                "objectives_en": [
                    "Calculate Total Magnification = Eyepiece (10×) × Objective Lens.",
                    "Tune the focus wheel until the blur drops to 0% and organelles sharpen.",
                    "Compare Onion Epidermis cells (rectangular cell wall) with Leaf Stomata (guard cells).",
                ],
                "objectives_ur": [
                    "کل میگنیفیکیشن معلوم کریں = آئی پیس (10×) × آبجیکٹو لینز۔",
                    "فوکس وہیل گھما کر سلائیڈ کو بالکل صاف کریں۔",
                    "پیاز کے خلیات اور پتے کے اسٹومیٹا (گارڈ سیلز) کا موازنہ کریں۔",
                ],
                "assessment": {
                    "prompt_en": "If the eyepiece lens is 10× and you select the 40× objective lens, what is the total magnification?",
                    "prompt_ur": "اگر آئی پیس لینز 10× ہو اور آپ 40× آبجیکٹو لینز منتخب کریں تو کل میگنیفیکیشن کتنی ہوگی؟",
                    "options_en": ["50×", "400×", "40×", "100×"],
                    "options_ur": ["50×", "400×", "40×", "100×"],
                    "correct_answer": "400×",
                    "hint_en": "Multiply eyepiece magnification by objective magnification (10 × 40).",
                    "hint_ur": "آئی پیس اور آبجیکٹو لینز کو ضرب دیں: 10 × 40۔",
                    "explanation_en": "Total magnification = 10 × 40 = 400×.",
                    "explanation_ur": "کل میگنیفیکیشن = 10 × 40 = 400×۔",
                },
            },
        },
        {
            "activity_slug": "science_lab",
            "code": "lab_ph_indicator_v1",
            "subject_hint": "chemistry",
            "is_general_brain_game": False,
            "difficulty": "medium",
            "title_en": "Safe Acid–Base Indicator & pH Lab",
            "title_ur": "محفوظ تیزاب، اساس اور pH انڈیکیٹر لیب",
            "description_en": "Safely simulate universal indicator colors and pH neutralization with household solutions.",
            "description_ur": "لیموں کے رس، بیکنگ سوڈا اور خالص پانی کے ساتھ محفوظ pH اور رنگ کی تبدیلی دیکھیں۔",
            "source_reference": "Punjab Textbook Board — Chemistry Class 10 (Acids, Bases and Salts)",
            "content": {
                "experiment_key": "acid_base_lab",
                "objectives_en": [
                    "Observe that acidic solutions (pH < 7) shift indicator toward red/orange.",
                    "Observe that basic solutions (pH > 7) shift indicator toward blue/purple.",
                    "Balance acid and base drops to reach neutral pH = 7 (green) — neutralization!",
                ],
                "objectives_ur": [
                    "دیکھیں کہ تیزابی محلول (pH < 7) انڈیکیٹر کو سرخ یا نارنجی کر دیتا ہے۔",
                    "دیکھیں کہ اساسی محلول (pH > 7) انڈیکیٹر کو نیلا یا جامنی کر دیتا ہے۔",
                    "تیزاب اور اساس کو برابر ملا کر نیوٹرل pH = 7 (سبز رنگ) حاصل کریں۔",
                ],
                "assessment": {
                    "prompt_en": "What is the pH of a completely neutral aqueous solution (such as pure water) at 25°C?",
                    "prompt_ur": "25°C پر خالص نیوٹرل محلول (جیسے خالص پانی) کی pH قدر کتنی ہوتی ہے؟",
                    "options_en": ["pH 2", "pH 5", "pH 7", "pH 12"],
                    "options_ur": ["pH 2", "pH 5", "pH 7", "pH 12"],
                    "correct_answer": "pH 7",
                    "hint_en": "Neutral lies right in the middle of the 0–14 pH scale.",
                    "hint_ur": "نیوٹرل قدر 0 سے 14 کے پیمانے کے عین درمیان ہوتی ہے۔",
                    "explanation_en": "Pure water is neutral with pH = 7. Below 7 is acidic; above 7 is basic.",
                    "explanation_ur": "خالص پانی نیوٹرل ہوتا ہے اور اس کی pH قدر 7 ہے۔",
                },
            },
        },
    ]


def ensure_funzone_seeded(db: Session) -> None:
    """Idempotently seeds the 8 FunZone activities, verified bilingual packs, rules, and achievements."""
    now = utc_now()
    existing_slugs = {
        row[0] for row in db.execute(select(FunZoneActivity.slug)).all()
    }
    created_any = False
    for entry in FUNZONE_ACTIVITIES_CATALOG:
        if entry["slug"] in existing_slugs:
            continue
        db.add(
            FunZoneActivity(
                slug=entry["slug"],
                category=entry["category"],
                title_en=entry["title_en"],
                title_ur=entry["title_ur"],
                description_en=entry["description_en"],
                description_ur=entry["description_ur"],
                instructions_en=entry["instructions_en"],
                instructions_ur=entry["instructions_ur"],
                icon=entry["icon"],
                accent_color=entry["accent_color"],
                default_difficulty=entry["default_difficulty"],
                estimated_minutes=entry["estimated_minutes"],
                supports_timer=entry["supports_timer"],
                supports_textbook_scope=entry["supports_textbook_scope"],
                supported_languages_json='["english","urdu"]',
                is_published=True,
                display_order=entry["display_order"],
                created_at=now,
                updated_at=now,
            )
        )
        created_any = True

    # Ensure gamification rule for FunZone sessions
    existing_rule = db.scalar(
        select(GamificationRule).where(GamificationRule.activity_type == "funzone_session_complete")
    )
    if existing_rule is None:
        db.add(
            GamificationRule(
                activity_type="funzone_session_complete",
                title="FunZone Activity Completed",
                description="Awarded when a student completes a verified FunZone game session.",
                points=20,
                daily_limit=15,
                is_active=True,
            )
        )
        created_any = True

    # Ensure FunZone achievements exist
    fz_achievements = [
        (
            "funzone_first_game",
            "FunZone Starter",
            "Complete your first interactive FunZone game session.",
            "gamepad",
            1,
            25,
        ),
        (
            "funzone_five_games",
            "FunZone Champion",
            "Complete 5 interactive FunZone activities across Brain, Study & Science zones.",
            "trophy",
            5,
            60,
        ),
    ]
    existing_ach_codes = {row[0] for row in db.execute(select(Achievement.code)).all()}
    for code, name, desc, icon, thresh, pts in fz_achievements:
        if code not in existing_ach_codes:
            db.add(
                Achievement(
                    code=code,
                    name=name,
                    description=desc,
                    icon=icon,
                    category=AchievementCategory.LEARNING,
                    criteria_type=AchievementCriteriaType.FUN_ACTIVITIES_COMPLETED,
                    criteria_config=json.dumps({"threshold": thresh}),
                    points_reward=pts,
                    is_active=True,
                )
            )
            created_any = True

    # Seed verified bilingual content packs
    existing_pack_codes = {row[0] for row in db.execute(select(FunZoneContentPack.code)).all()}
    all_subjects = list(db.scalars(select(Subject)).all())
    all_books = list(db.scalars(select(Book)).all())

    def _find_subject_and_book(hint: str) -> tuple[uuid.UUID | None, uuid.UUID | None, uuid.UUID | None]:
        hint_l = hint.lower()
        subj = next((s for s in all_subjects if hint_l in s.name.lower()), None)
        if subj is None:
            return None, None, None
        book = next((b for b in all_books if b.subject_id == subj.id), None)
        return subj.id, subj.class_id, (book.id if book else None)

    for pack in _default_content_packs():
        if pack["code"] in existing_pack_codes:
            continue
        subj_id, cls_id, book_id = _find_subject_and_book(pack["subject_hint"])
        db.add(
            FunZoneContentPack(
                activity_slug=pack["activity_slug"],
                code=pack["code"],
                title_en=pack["title_en"],
                title_ur=pack["title_ur"],
                description_en=pack.get("description_en"),
                description_ur=pack.get("description_ur"),
                difficulty=pack["difficulty"],
                is_general_brain_game=bool(pack["is_general_brain_game"]),
                class_id=cls_id,
                subject_id=subj_id,
                book_id=book_id,
                source_reference=pack.get("source_reference"),
                content_json=json.dumps(pack["content"], ensure_ascii=False),
                verification_status=FunZonePackVerificationStatus.VERIFIED,
                is_published=True,
                verified_at=now,
                created_at=now,
                updated_at=now,
            )
        )
        created_any = True

    # Seed bilingual verified Flashcard decks across all core Matric subjects (idempotent per subject+class)
    if all_subjects:
        admin_user = db.scalar(select(User).where(User.role == UserRole.ADMIN).limit(1))
        if admin_user is not None:
            classes = list(db.scalars(select(AcademicClass)).all())
            deck_specs = [
                (
                    "physics",
                    "Matric Physics Core Formulas & Laws",
                    "Verified Physics formulas and definitions (Bilingual EN / اردو).",
                    [
                        (
                            "State Newton's Second Law of Motion | نیوٹن کا دوسرا قانون کیا ہے؟",
                            "F = ma — Force equals mass multiplied by acceleration. | قوت کمیت اور اسراع کے حاصل ضرب کے برابر ہے (F = ma)۔",
                            "SI unit of Force is Newton (N).",
                        ),
                        (
                            "What is Ohm's Law? | اوہم کا قانون بیان کریں۔",
                            "V = IR — Potential difference is directly proportional to current at constant temperature. | مستقل درجہ حرارت پر وولٹیج کرنٹ کے راست متناسب ہے (V = IR)۔",
                            "SI unit of resistance is Ohm (Ω).",
                        ),
                        (
                            "Formula for Kinetic Energy | حرکی توانائی کا کلیہ لکھیں۔",
                            "K.E. = ½mv² | حرکی توانائی = ½mv²",
                            "Measured in Joules (J).",
                        ),
                        (
                            "Wave Speed Equation | ویو کی رفتار کی مساوات کیا ہے؟",
                            "v = fλ (speed = frequency × wavelength) | v = fλ (رفتار = فریکوئنسی × طولِ موج)",
                            "Applies to sound, light, and water waves.",
                        ),
                    ],
                ),
                (
                    "biology",
                    "Biology Cell & Photosynthesis Flashcards",
                    "Verified Biology definitions & organelle functions (Bilingual EN / اردو).",
                    [
                        (
                            "Function of Mitochondria | مائٹوکونڈریا کا کام کیا ہے؟",
                            "Powerhouse of the cell — produces ATP energy via aerobic respiration. | خلیے کا پاور ہاؤس — تنفس کے ذریعے ATP توانائی بناتا ہے۔",
                            "Found in eukaryotic plant and animal cells.",
                        ),
                        (
                            "Role of Chloroplast | کلوروپلاسٹ کا کردار کیا ہے؟",
                            "Contains chlorophyll and performs photosynthesis in plant cells. | اس میں کلوروفل ہوتا ہے جو ضیائی تالیف کا عمل سرانجام دیتا ہے۔",
                            "6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂",
                        ),
                        (
                            "What is Osmosis? | اوسموسس (Osmosis) کیا ہے؟",
                            "Movement of water molecules across a semi-permeable membrane from high to low water concentration. | نیم نفوذ پذیر جھلی کے آر پار پانی کے مالیکیولز کی حرکت۔",
                            "Essential for root hair water absorption.",
                        ),
                        (
                            "Define Mitosis | مائیٹوسس کی تعریف کریں۔",
                            "Cell division producing two genetically identical daughter cells with the same chromosome number. | خلیاتی تقسیم جس میں دو یکساں دختری خلیات بنتے ہیں۔",
                            "Responsible for growth and tissue repair.",
                        ),
                    ],
                ),
                (
                    "chemistry",
                    "Chemistry Formulas, Moles & Acids Flashcards",
                    "Verified Chemistry definitions, chemical formulas & pH rules (Bilingual EN / اردو).",
                    [
                        (
                            "What is Avogadro's Number? | ایوگیڈرو نمبر کیا ہے؟",
                            "6.02 × 10²³ particles per mole. | ایک مول میں ذرات کی تعداد 6.02 × 10²³ ہوتی ہے۔",
                            "Denoted by Nₐ.",
                        ),
                        (
                            "Chemical formula of Sulfuric Acid | سلفیورک ایسڈ کا کیمیائی فارمولا کیا ہے؟",
                            "H₂SO₄ — King of Chemicals. | H₂SO₄ — کیمیکلز کا بادشاہ۔",
                            "Strong diprotic acid used in batteries and industry.",
                        ),
                        (
                            "Define pH Scale | pH پیمانے کی تعریف کریں۔",
                            "pH < 7 is acidic, pH = 7 is neutral, and pH > 7 is basic/alkaline. | 7 سے کم تیزابی، 7 نیوٹرل، اور 7 سے زیادہ اساسی ہوتا ہے۔",
                            "pH = −log[H⁺].",
                        ),
                        (
                            "What is an Ionic Bond? | آئنی بانڈ (Ionic Bond) کیا ہے؟",
                            "Chemical bond formed by complete transfer of electrons from a metal to a non-metal (e.g. NaCl). | الیکٹران کی مکمل منتقلی سے بننے والا بانڈ (مثلاً NaCl)۔",
                            "Forms crystalline ionic solids.",
                        ),
                    ],
                ),
                (
                    "math",
                    "Matric Mathematics Core Formulas & Theorems",
                    "Verified Algebra, Matrices, Quadratic Formula & Geometry cards (Bilingual EN / اردو).",
                    [
                        (
                            "State the Quadratic Formula | دو درجی کلیہ (Quadratic Formula) کیا ہے؟",
                            "x = (−b ± √(b² − 4ac)) / 2a | x = (−b ± √(b² − 4ac)) / 2a",
                            "Solves ax² + bx + c = 0 where a ≠ 0.",
                        ),
                        (
                            "State Pythagoras Theorem | مسئلہ فیثاغورث بیان کریں۔",
                            "In a right-angled triangle: c² = a² + b². | قائمۃ الزاویہ مثلث میں وتر کا مربع = قاعدہ² + عمود²۔",
                            "c is the hypotenuse opposite the 90° angle.",
                        ),
                        (
                            "Determinant of a 2×2 Matrix [[a,b],[c,d]] | 2×2 قالب کا مقطع (Determinant) کیا ہے؟",
                            "|A| = ad − bc | |A| = ad − bc",
                            "If |A| = 0, the matrix is singular (no inverse).",
                        ),
                        (
                            "Algebraic Identity (a + b)² | الجبرائی کلیہ (a + b)² کیا ہے؟",
                            "(a + b)² = a² + 2ab + b² | (a + b)² = a² + 2ab + b²",
                            "Fundamental expansion identity.",
                        ),
                    ],
                ),
                (
                    "computer",
                    "Computer Science Fundamentals & Programming Cards",
                    "Verified Binary, Logic Gates & C/Algorithm concepts (Bilingual EN / اردو).",
                    [
                        (
                            "What is an Algorithm? | الگورتھم (Algorithm) کیا ہے؟",
                            "A finite, step-by-step procedure to solve a specific problem. | کسی مسئلے کو حل کرنے کے لیے ترتیب وار اور محدود مراحل کا مجموعہ۔",
                            "Algorithms are implemented in code.",
                        ),
                        (
                            "Convert Binary 1010₂ to Decimal | بائنری عدد 1010₂ کو اعشاری نظام میں بدلیں۔",
                            "10 (8 + 0 + 2 + 0 = 10) | 10",
                            "Each bit represents a power of 2.",
                        ),
                        (
                            "Truth table of AND Gate | AND گیٹ کا اصول کیا ہے؟",
                            "Output is 1 (TRUE) ONLY when ALL inputs are 1. | آؤٹ پٹ صرف اسی وقت 1 ہوتی ہے جب تمام ان پٹس 1 ہوں۔",
                            "Boolean expression: Y = A · B.",
                        ),
                    ],
                ),
                (
                    "english",
                    "Matric English Grammar & Tenses Flashcards",
                    "Verified English grammar rules, active/passive voice & parts of speech.",
                    [
                        (
                            "What is a Metaphor?",
                            "A direct comparison between two unlike things without using 'like' or 'as' (e.g., 'Time is a thief').",
                            "Similes use 'like' or 'as'; metaphors do not.",
                        ),
                        (
                            "Active to Passive: 'She writes a letter.'",
                            "A letter is written by her.",
                            "Present Indefinite Passive: is/am/are + 3rd form of verb.",
                        ),
                        (
                            "What is an Adverb?",
                            "A word that modifies a verb, adjective, or another adverb (e.g., quickly, very, always).",
                            "Often answers how, when, where, or to what extent.",
                        ),
                    ],
                ),
                (
                    "urdu",
                    "اردو قواعد اور اصنافِ سخن فلیش کارڈز",
                    "میٹرک اردو کے اہم قواعد، تشبیہ، استعارہ اور اصنافِ سخن۔",
                    [
                        (
                            "تشبیہ کی تعریف کریں۔",
                            "کسی ایک چیز کو کسی مشترکہ صفت کی بنیاد پر دوسری چیز جیسا قرار دینا (مثلاً: علی شیر کی طرح بہادر ہے)۔",
                            "تشبیہ کے پانچ ارکان ہوتے ہیں۔",
                        ),
                        (
                            "استعارہ کیا ہوتا ہے؟",
                            "کسی لفظ کو حقیقی معنوں کے بجائے مجازی معنوں میں ادھار لینا (مثلاً: میرا چاند آ گیا)۔",
                            "استعارہ کے لغوی معنی ادھار لینا ہیں۔",
                        ),
                        (
                            "غزل کا پہلا اور آخری شعر کیا کہلاتا ہے؟",
                            "پہلا شعر مطلع اور تخلص والا آخری شعر مقطع کہلاتا ہے۔",
                            "مطلع کے دونوں مصرعے ہم قافیہ ہوتے ہیں۔",
                        ),
                    ],
                ),
                (
                    "islamiat",
                    "اسلامیات اور ترجمۃ القرآن اہم نکات (Islamiat Flashcards)",
                    "میٹرک اسلامیات کے بنیادی عقائد اور اہم تاریخی واقعات۔",
                    [
                        (
                            "غزوہ بدر کس ہجری سال میں پیش آیا؟ | Battle of Badr Hijri Year?",
                            "2 ہجری (17 رمضان المبارک) | 2 AH (17 Ramadan)",
                            "یہ اسلام کا پہلا فیصلہ کن معرکہ تھا۔",
                        ),
                        (
                            "ارکانِ اسلام کتنے اور کون سے ہیں؟ | Pillars of Islam?",
                            "پانچ: کلمہ شہادت، نماز، روزہ، زکوٰۃ، حج | Five: Shahadah, Salah, Sawm, Zakah, Hajj.",
                            "یہ اسلام کے بنیادی ستون ہیں۔",
                        ),
                        (
                            "صلح حدیبیہ کس سال ہوئی؟ | Treaty of Hudaybiyyah Year?",
                            "6 ہجری | 6 AH",
                            "قرآنِ مجید میں اسے فتحِ مبین قرار دیا گیا۔",
                        ),
                    ],
                ),
                (
                    "pakistan",
                    "Pakistan Studies Key Dates & Milestones | مطالعہ پاکستان",
                    "Verified Pakistan Studies dates & constitutional facts (Bilingual EN / اردو).",
                    [
                        (
                            "When was the Lahore Resolution passed? | قراردادِ لاہور کب منظور ہوئی؟",
                            "23 March 1940 at Minto Park, Lahore. | 23 مارچ 1940ء کو منٹو پارک لاہور میں۔",
                            "Presented by A.K. Fazlul Haq.",
                        ),
                        (
                            "When was the Constitution of 1973 enforced? | 1973ء کا آئین کب نافذ ہوا؟",
                            "14 August 1973. | 14 اگست 1973ء کو۔",
                            "Pakistan's current parliamentary constitution.",
                        ),
                        (
                            "Who presented the Allahabad Address (1930)? | خطبہ الٰہ آباد کس نے پیش کیا؟",
                            "Allama Muhammad Iqbal in December 1930. | علامہ محمد اقبال نے دسمبر 1930ء میں۔",
                            "Envisioned a separate homeland in North-West India.",
                        ),
                    ],
                ),
            ]
            for subj_hint, d_title, d_desc, cards in deck_specs:
                for cls in classes:
                    matched_subjects = [
                        s
                        for s in all_subjects
                        if s.class_id == cls.id
                        and (
                            subj_hint in s.name.lower()
                            or (subj_hint == "islamiat" and "quran" in s.name.lower())
                            or (subj_hint == "physics" and "general science" in s.name.lower())
                        )
                    ]
                    for subj in matched_subjects:
                        existing_deck = db.scalar(
                            select(FlashcardDeck).where(
                                FlashcardDeck.title == d_title,
                                FlashcardDeck.class_id == cls.id,
                                FlashcardDeck.subject_id == subj.id,
                            )
                        )
                        if existing_deck is not None:
                            continue
                        book = next((b for b in all_books if b.subject_id == subj.id), None)
                        deck = FlashcardDeck(
                            title=d_title,
                            description=d_desc,
                            class_id=cls.id,
                            subject_id=subj.id,
                            created_by=admin_user.id,
                            visibility=FlashcardVisibility.SHARED,
                            source_type=FlashcardSourceType.ADMIN_CREATED,
                            status=FlashcardStatus.PUBLISHED,
                        )
                        db.add(deck)
                        db.flush()
                        for idx, (q_txt, a_txt, exp_txt) in enumerate(cards):
                            db.add(
                                Flashcard(
                                    deck_id=deck.id,
                                    question=q_txt,
                                    answer=a_txt,
                                    explanation=exp_txt,
                                    difficulty="medium",
                                    source_reference=f"Punjab Textbook Board — {subj.name}",
                                    source_book_id=book.id if book else None,
                                    source_type=FlashcardSourceType.ADMIN_CREATED,
                                    status=FlashcardStatus.PUBLISHED,
                                    display_order=idx,
                                )
                            )
                        created_any = True

    if created_any:
        db.commit()
