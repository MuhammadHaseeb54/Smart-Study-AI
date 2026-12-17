from __future__ import annotations

import hashlib
import random
from typing import Literal

from app.models.student import PreferredLanguage, StudentProfile, StudyMedium

ActivityLang = Literal["english", "urdu", "roman_urdu"]


def resolve_student_activity_language(profile: StudentProfile) -> ActivityLang:
    """Resolve default activity language strictly from student's selected medium.

    - Urdu Medium -> Urdu
    - English Medium + Roman Urdu preference -> Roman Urdu
    - English Medium -> English
    """
    if profile.medium == StudyMedium.URDU:
        return "urdu"
    if profile.preferred_language == PreferredLanguage.ROMAN_URDU:
        return "roman_urdu"
    return "english"


def build_daily_challenge_copy(
    lang: ActivityLang, date_label: str, q_count: int, completed: bool
) -> tuple[str, str, str | None]:
    if lang == "urdu":
        title = f"آج کا تعلیمی چیلنج ({date_label})"
        desc = f"آپ کے منتخب مضامین سے {q_count} اہم سوالات — روزانہ مشق مکمل کر کے پوائنٹس اور بیجز حاصل کریں۔"
        msg = (
            "آج کا چیلنج مکمل ہو گیا! کل نئے چیلنج کے لیے دوبارہ آئیں۔"
            if completed
            else None
        )
        return title, desc, msg
    if lang == "roman_urdu":
        title = f"Aaj ka Learning Challenge ({date_label})"
        desc = f"Aap ke subjects se {q_count} chune hue sawalaat — rozana practice se points aur streak barhayein."
        msg = (
            "Aaj ka challenge mukammal ho gaya! Kal naye challenge ke liye wapas aayein."
            if completed
            else None
        )
        return title, desc, msg
    title = f"Daily Learning Challenge ({date_label})"
    desc = (
        f"{q_count} focused syllabus questions tailored to your class and enrolled subjects "
        "for today's daily practice."
    )
    msg = (
        "Completed for today! Come back tomorrow for a fresh challenge."
        if completed
        else None
    )
    return title, desc, msg


def generate_math_challenge_items(
    *,
    lang: ActivityLang,
    difficulty: str = "medium",
    count: int = 5,
    seed: int | None = None,
) -> list[dict]:
    """Generate Class 9 & 10 Punjab Mathematics problems with exact math formatting and step-by-step explanations."""
    rng = random.Random(seed) if seed is not None else random.Random()
    items: list[dict] = []

    # 1. Linear Equation (ax + b = c)
    a = rng.randint(2, 6 if difficulty == "easy" else 9)
    x_ans = rng.randint(2, 9 if difficulty != "hard" else 14)
    b = rng.randint(3, 15)
    c = a * x_ans + b
    eq_str = f"{a}x + {b} = {c}"
    distractors_lin = [f"x = {x_ans + 1}", f"x = {max(1, x_ans - 1)}", f"x = {x_ans + 2}"]
    opts_lin = [f"x = {x_ans}"] + distractors_lin
    rng.shuffle(opts_lin)
    if lang == "urdu":
        items.append(
            {
                "item_id": "math-lin-1",
                "prompt": f"درج ذیل خطی مساوات میں x کی قیمت معلوم کریں: {eq_str}",
                "item_type": "mcq",
                "options": opts_lin,
                "correct_answer": f"x = {x_ans}",
                "hint": f"پہلے دونوں طرف سے {b} منفی کریں، پھر {a} پر تقسیم کریں۔",
                "explanation": f"مرحلہ وار حل: {a}x + {b} = {c} ⇒ {a}x = {c} - {b} = {c - b} ⇒ x = {c - b}/{a} = {x_ans}۔",
            }
        )
    elif lang == "roman_urdu":
        items.append(
            {
                "item_id": "math-lin-1",
                "prompt": f"Is linear equation mein x ki qeemat maloom karein: {eq_str}",
                "item_type": "mcq",
                "options": opts_lin,
                "correct_answer": f"x = {x_ans}",
                "hint": f"Pehle dono taraf se {b} minus karein, phir {a} se divide karein.",
                "explanation": f"Step-by-step: {a}x = {c} - {b} = {c - b} ⇒ x = {c - b}/{a} = {x_ans}.",
            }
        )
    else:
        items.append(
            {
                "item_id": "math-lin-1",
                "prompt": f"Find the value of x in the linear equation: {eq_str}",
                "item_type": "mcq",
                "options": opts_lin,
                "correct_answer": f"x = {x_ans}",
                "hint": f"Subtract {b} from both sides first, then divide by {a}.",
                "explanation": f"Step-by-step: {a}x = {c} - {b} = {c - b} ⇒ x = {c - b}/{a} = {x_ans}.",
            }
        )

    # 2. Quadratic Equation (x² - (r1+r2)x + r1*r2 = 0)
    r1 = rng.randint(1, 5)
    r2 = rng.randint(r1 + 1, 8)
    s_val = r1 + r2
    p_val = r1 * r2
    quad_eq = f"x² - {s_val}x + {p_val} = 0"
    ans_quad = f"{{{r1}, {r2}}}"
    opts_quad = [
        ans_quad,
        f"{{{r1}, {r2 + 1}}}",
        f"{{-{r1}, -{r2}}}",
        f"{{{r1 + 1}, {r2 + 2}}}",
    ]
    rng.shuffle(opts_quad)
    if lang == "urdu":
        items.append(
            {
                "item_id": "math-quad-2",
                "prompt": f"درج ذیل دو درجی مساوات حل کریں: {quad_eq}",
                "item_type": "mcq",
                "options": opts_quad,
                "correct_answer": ans_quad,
                "hint": f"ایسے دو اعداد تلاش کریں جن کا حاصلِ ضرب {p_val} اور مجموعہ {s_val} ہو۔",
                "explanation": f"تجزی (Factorization): (x - {r1})(x - {r2}) = 0 ⇒ x = {r1} یا x = {r2}۔ حل سیٹ = {ans_quad}۔",
            }
        )
    elif lang == "roman_urdu":
        items.append(
            {
                "item_id": "math-quad-2",
                "prompt": f"Quadratic equation hal karein (solution set batayein): {quad_eq}",
                "item_type": "mcq",
                "options": opts_quad,
                "correct_answer": ans_quad,
                "hint": f"Aise do numbers dhoondein jin ka product {p_val} aur sum {s_val} ho.",
                "explanation": f"Factorization: (x - {r1})(x - {r2}) = 0 ⇒ x = {r1}, {r2}. Solution set = {ans_quad}.",
            }
        )
    else:
        items.append(
            {
                "item_id": "math-quad-2",
                "prompt": f"Solve the following quadratic equation: {quad_eq}",
                "item_type": "mcq",
                "options": opts_quad,
                "correct_answer": ans_quad,
                "hint": f"Factor into (x - r₁)(x - r₂) = 0 where r₁·r₂ = {p_val} and r₁ + r₂ = {s_val}.",
                "explanation": f"Factoring gives (x - {r1})(x - {r2}) = 0, so x = {r1} or x = {r2}. Solution set = {ans_quad}.",
            }
        )

    # 3. 2x2 Matrix Determinant (Class 9 Ch 1)
    m11, m12 = rng.randint(2, 6), rng.randint(1, 4)
    m21, m22 = rng.randint(1, 4), rng.randint(2, 6)
    det_val = m11 * m22 - m12 * m21
    opts_det = [str(det_val), str(det_val + 2), str(m11 * m22 + m12 * m21), str(det_val - 3)]
    opts_det = list(dict.fromkeys(opts_det))
    while len(opts_det) < 4:
        opts_det.append(str(det_val + len(opts_det) + 4))
    rng.shuffle(opts_det)
    mat_str = f"A = [[{m11}, {m12}], [{m21}, {m22}]]"
    if lang == "urdu":
        items.append(
            {
                "item_id": "math-det-3",
                "prompt": f"قالب {mat_str} کا مقطع (Determinant |A|) معلوم کریں۔",
                "item_type": "mcq",
                "options": opts_det,
                "correct_answer": str(det_val),
                "hint": "2×2 قالب کے لیے کلیہ |A| = ad - bc استعمال کریں۔",
                "explanation": f"|A| = ({m11})({m22}) - ({m12})({m21}) = {m11 * m22} - {m12 * m21} = {det_val}۔",
            }
        )
    elif lang == "roman_urdu":
        items.append(
            {
                "item_id": "math-det-3",
                "prompt": f"Matrix {mat_str} ka Determinant |A| maloom karein.",
                "item_type": "mcq",
                "options": opts_det,
                "correct_answer": str(det_val),
                "hint": "2x2 matrix ke liye |A| = ad - bc formula lagayein.",
                "explanation": f"|A| = ({m11})({m22}) - ({m12})({m21}) = {m11 * m22} - {m12 * m21} = {det_val}.",
            }
        )
    else:
        items.append(
            {
                "item_id": "math-det-3",
                "prompt": f"Find the determinant |A| of the 2×2 matrix {mat_str}.",
                "item_type": "mcq",
                "options": opts_det,
                "correct_answer": str(det_val),
                "hint": "For a 2×2 matrix [[a, b], [c, d]], |A| = ad - bc.",
                "explanation": f"|A| = ({m11})({m22}) - ({m12})({m21}) = {m11 * m22} - {m12 * m21} = {det_val}.",
            }
        )

    # 4. Discriminant Formula Identification (Class 10 Ch 2)
    disc_opts = ["b² - 4ac", "b² + 4ac", "4ac - b²", "2a - b"]
    rng.shuffle(disc_opts)
    if lang == "urdu":
        items.append(
            {
                "item_id": "math-disc-4",
                "prompt": "دو درجی مساوات ax² + bx + c = 0 کا فرق کنندہ (Discriminant) کس کے برابر ہوتا ہے؟",
                "item_type": "mcq",
                "options": disc_opts,
                "correct_answer": "b² - 4ac",
                "hint": "دو درجی کلیے میں جزر (√) کے اندر آنے والی مقدار یاد کریں۔",
                "explanation": "معیاری دو درجی مساوات ax² + bx + c = 0 کا فرق کنندہ b² - 4ac ہوتا ہے جو روٹس کی نوعیت بتاتا ہے۔",
            }
        )
    elif lang == "roman_urdu":
        items.append(
            {
                "item_id": "math-disc-4",
                "prompt": "Quadratic equation ax² + bx + c = 0 ka Discriminant kis ke barabar hota hai?",
                "item_type": "mcq",
                "options": disc_opts,
                "correct_answer": "b² - 4ac",
                "hint": "Quadratic formula mein square root ke andar wali expression yaad karein.",
                "explanation": "Discriminant D = b² - 4ac roots ki nature (real, equal ya complex) batata hai.",
            }
        )
    else:
        items.append(
            {
                "item_id": "math-disc-4",
                "prompt": "What is the discriminant of the standard quadratic equation ax² + bx + c = 0?",
                "item_type": "mcq",
                "options": disc_opts,
                "correct_answer": "b² - 4ac",
                "hint": "Recall the expression inside the square root of the quadratic formula.",
                "explanation": "The discriminant is b² - 4ac, which determines whether the roots are real, equal, or imaginary.",
            }
        )

    # 5. Pythagoras Theorem Numerical
    triples = [(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17)]
    leg1, leg2, hyp = rng.choice(triples)
    opts_py = [f"{hyp} cm", f"{hyp + 2} cm", f"{leg1 + leg2} cm", f"{max(2, hyp - 1)} cm"]
    rng.shuffle(opts_py)
    if lang == "urdu":
        items.append(
            {
                "item_id": "math-pyth-5",
                "prompt": f"ایک قائمۃ الزاویہ مثلث کا قاعدہ {leg1} cm اور عمود {leg2} cm ہے۔ وتر (Hypotenuse) کی لمبائی معلوم کریں۔",
                "item_type": "mcq",
                "options": opts_py,
                "correct_answer": f"{hyp} cm",
                "hint": "مسئلہ فیثاغورث c² = a² + b² استعمال کریں۔",
                "explanation": f"c² = {leg1}² + {leg2}² = {leg1**2} + {leg2**2} = {hyp**2} ⇒ c = √{hyp**2} = {hyp} cm۔",
            }
        )
    elif lang == "roman_urdu":
        items.append(
            {
                "item_id": "math-pyth-5",
                "prompt": f"Ek right-angled triangle ka base {leg1} cm aur perpendicular {leg2} cm hai. Hypotenuse maloom karein.",
                "item_type": "mcq",
                "options": opts_py,
                "correct_answer": f"{hyp} cm",
                "hint": "Pythagoras theorem c² = a² + b² lagayein.",
                "explanation": f"c² = {leg1}² + {leg2}² = {leg1**2} + {leg2**2} = {hyp**2} ⇒ c = {hyp} cm.",
            }
        )
    else:
        items.append(
            {
                "item_id": "math-pyth-5",
                "prompt": f"A right-angled triangle has base {leg1} cm and perpendicular {leg2} cm. Find the hypotenuse.",
                "item_type": "mcq",
                "options": opts_py,
                "correct_answer": f"{hyp} cm",
                "hint": "Apply Pythagoras' theorem: c² = a² + b².",
                "explanation": f"c² = {leg1}² + {leg2}² = {leg1**2} + {leg2**2} = {hyp**2} ⇒ c = {hyp} cm.",
            }
        )

    return items[:count]


def generate_funzone_items(
    *,
    mode: str,
    lang: ActivityLang,
    difficulty: str = "medium",
    seed: int | None = None,
) -> tuple[str, list[dict]]:
    """Generate medium-aware FunZone items (Urdu / English / Roman Urdu)."""
    if mode == "math_puzzle":
        title = (
            "ریاضی پزل زون (Math Puzzle Zone)"
            if lang == "urdu"
            else "Math Puzzle Zone"
        )
        return title, generate_math_challenge_items(
            lang=lang, difficulty=difficulty, count=5, seed=seed
        )

    if mode == "memory_match":
        if lang == "urdu":
            return (
                "میموری میچ — کلیے اور تعریفیں",
                [
                    {
                        "item_id": "mem-1",
                        "prompt": "بائیں طرف موجود طبیعیات کے قوانین کو دائیں طرف ان کے درست کلیے (Formulas) سے ملائیں:",
                        "item_type": "match_pair",
                        "options": [],
                        "pairs": {
                            "نیوٹن کا دوسرا قانون": "F = ma",
                            "اوہم کا قانون": "V = IR",
                            "رفتار کا کلیہ": "v = s / t",
                            "کائنیٹک انرجی": "KE = ½mv²",
                        },
                        "correct_answer": {
                            "نیوٹن کا دوسرا قانون": "F = ma",
                            "اوہم کا قانون": "V = IR",
                            "رفتار کا کلیہ": "v = s / t",
                            "کائنیٹک انرجی": "KE = ½mv²",
                        },
                        "hint": "ہر قانون کی بنیادی علامت (F, V, v, KE) پر غور کریں۔",
                        "explanation": "F = ma نیوٹن کا دوسرا قانون، V = IR اوہم کا قانون، v = s/t رفتار اور KE = ½mv² کائنیٹک انرجی ہے۔",
                    },
                    {
                        "item_id": "mem-2",
                        "prompt": "کیمیائی مرکبات کو ان کے درست کیمیائی فارمولے سے ملائیں:",
                        "item_type": "match_pair",
                        "options": [],
                        "pairs": {
                            "پانی (Water)": "H₂O",
                            "کھانے کا نمک": "NaCl",
                            "کاربن ڈائی آکسائیڈ": "CO₂",
                            "سلفیورک ایسڈ": "H₂SO₄",
                        },
                        "correct_answer": {
                            "پانی (Water)": "H₂O",
                            "کھانے کا نمک": "NaCl",
                            "کاربن ڈائی آکسائیڈ": "CO₂",
                            "سلفیورک ایسڈ": "H₂SO₄",
                        },
                        "hint": "سوڈیم کلورائیڈ NaCl ہے اور سلفیورک ایسڈ H₂SO₄۔",
                        "explanation": "پانی H₂O، کھانے کا نمک NaCl، کاربن ڈائی آکسائیڈ CO₂، اور سلفیورک ایسڈ H₂SO₄ ہے۔",
                    },
                ],
            )
        return (
            "Memory Match — Formulas & Definitions",
            [
                {
                    "item_id": "mem-1",
                    "prompt": "Match each Physics Law on the left with its exact formula on the right:",
                    "item_type": "match_pair",
                    "options": [],
                    "pairs": {
                        "Newton's 2nd Law": "F = ma",
                        "Ohm's Law": "V = IR",
                        "Wave Speed": "v = fλ",
                        "Kinetic Energy": "KE = ½mv²",
                    },
                    "correct_answer": {
                        "Newton's 2nd Law": "F = ma",
                        "Ohm's Law": "V = IR",
                        "Wave Speed": "v = fλ",
                        "Kinetic Energy": "KE = ½mv²",
                    },
                    "hint": "Check the symbols: F for Force, V for Voltage, λ for Wavelength.",
                    "explanation": "F = ma (Newton's 2nd Law), V = IR (Ohm's Law), v = fλ (Wave Speed), KE = ½mv² (Kinetic Energy).",
                },
                {
                    "item_id": "mem-2",
                    "prompt": "Match each Chemistry compound with its chemical formula:",
                    "item_type": "match_pair",
                    "options": [],
                    "pairs": {
                        "Water": "H₂O",
                        "Table Salt": "NaCl",
                        "Carbon Dioxide": "CO₂",
                        "Sulfuric Acid": "H₂SO₄",
                    },
                    "correct_answer": {
                        "Water": "H₂O",
                        "Table Salt": "NaCl",
                        "Carbon Dioxide": "CO₂",
                        "Sulfuric Acid": "H₂SO₄",
                    },
                    "hint": "Sodium Chloride is NaCl and Sulfuric Acid is H₂SO₄.",
                    "explanation": "Water is H₂O, Table Salt is NaCl, Carbon Dioxide is CO₂, and Sulfuric Acid is H₂SO₄.",
                },
            ],
        )

    if mode == "word_explorer":
        if lang == "urdu":
            return (
                "ورڈ ایکسپلورر — سائنسی اصطلاحات",
                [
                    {
                        "item_id": "word-1",
                        "prompt": "وہ عمل جس میں پودے سورج کی روشنی کی موجودگی میں اپنی خوراک تیار کرتے ہیں کیا کہلاتا ہے؟",
                        "item_type": "mcq",
                        "options": ["فوٹو سنتھیسز (Photosynthesis)", "عملِ تنفس (Respiration)", "تبخیر (Evaporation)", "انجماد (Freezing)"],
                        "correct_answer": "فوٹو سنتھیسز (Photosynthesis)",
                        "hint": "یہ عمل پودوں کے سبز پتوں (کلوروفل) میں ہوتا ہے۔",
                        "explanation": "فوٹو سنتھیسز (ضیائی تالیف) وہ عمل ہے جس میں پودے کاربن ڈائی آکسائیڈ اور پانی سے گلوکوز بناتے ہیں۔",
                    },
                    {
                        "item_id": "word-2",
                        "prompt": "جسم کے اندرونی ماحول کو متوازن رکھنے کے عمل کو حیاتیات میں کیا کہتے ہیں؟",
                        "item_type": "mcq",
                        "options": ["ہومیوسٹیسس (Homeostasis)", "میٹابولزم", "آسموسس", "ڈفیوژن"],
                        "correct_answer": "ہومیوسٹیسس (Homeostasis)",
                        "hint": "یہ Class 10 Biology کے باب 11 کا مرکزی موضوع ہے۔",
                        "explanation": "بیرونی ماحول میں تبدیلی کے باوجود جسم کے اندرونی درجہ حرارت اور پانی کے توازن کو ہومیوسٹیسس کہتے ہیں۔",
                    },
                    {
                        "item_id": "word-3",
                        "prompt": "برقی رو (Electric Current) کی SI اکائی کیا ہے؟",
                        "item_type": "mcq",
                        "options": ["ایمپیئر (Ampere)", "وولٹ (Volt)", "اوہم (Ohm)", "واٹ (Watt)"],
                        "correct_answer": "ایمپیئر (Ampere)",
                        "hint": "اس کی علامت A ہے۔",
                        "explanation": "برقی رو کی SI اکائی ایمپیئر (Ampere) ہے جبکہ وولٹیج کی اکائی وولٹ ہے۔",
                    },
                ],
            )
        return (
            "Word Explorer — Scientific Terminology",
            [
                {
                    "item_id": "word-1",
                    "prompt": "Which scientific term describes maintaining a stable internal body environment despite external changes?",
                    "item_type": "mcq",
                    "options": ["Homeostasis", "Photosynthesis", "Mitosis", "Diffusion"],
                    "correct_answer": "Homeostasis",
                    "hint": "Key chapter in Class 10 Biology (osmoregulation & thermoregulation).",
                    "explanation": "Homeostasis maintains stable internal water, salt, and temperature levels in organisms.",
                },
                {
                    "item_id": "word-2",
                    "prompt": "What is the SI unit of electrical resistance?",
                    "item_type": "mcq",
                    "options": ["Ohm (Ω)", "Volt (V)", "Ampere (A)", "Joule (J)"],
                    "correct_answer": "Ohm (Ω)",
                    "hint": "Named after Georg Simon Ohm (V = IR).",
                    "explanation": "Electrical resistance is measured in Ohms (Ω), where 1 Ω = 1 V / 1 A.",
                },
                {
                    "item_id": "word-3",
                    "prompt": "In Chemistry, what term describes a substance with pH less than 7 that donates H⁺ ions?",
                    "item_type": "mcq",
                    "options": ["Acid", "Base", "Neutral Salt", "Noble Gas"],
                    "correct_answer": "Acid",
                    "hint": "Examples include HCl and H₂SO₄.",
                    "explanation": "Acids have pH < 7, taste sour, turn blue litmus red, and donate H⁺ ions in aqueous solution.",
                },
            ],
        )

    if mode == "science_explorer":
        if lang == "urdu":
            return (
                "سائنس ایکسپلورر چیلنج",
                [
                    {
                        "item_id": "sci-1",
                        "prompt": "انسانی گردے (Kidney) کی ساختی اور فعلی اکائی کیا کہلاتی ہے؟",
                        "item_type": "mcq",
                        "options": ["نیفرون (Nephron)", "نیوران (Neuron)", "ایلویولائی (Alveoli)", "خلیہ"],
                        "correct_answer": "نیفرون (Nephron)",
                        "hint": "یہ خون کو فلٹر کر کے یوریا علیحدہ کرتی ہے۔",
                        "explanation": "ہر گردے میں لاکھوں نیفرونز ہوتے ہیں جو خون صاف کر کے پیشاب بناتے ہیں۔",
                    },
                    {
                        "item_id": "sci-2",
                        "prompt": "اگر کسی سرکٹ میں مزاحمت R = 4 Ω اور کرنٹ I = 3 A ہو تو وولٹیج V کتنا ہوگا؟",
                        "item_type": "mcq",
                        "options": ["12 V", "7 V", "1.33 V", "24 V"],
                        "correct_answer": "12 V",
                        "hint": "اوہم کا قانون V = I × R استعمال کریں۔",
                        "explanation": "اوہم کے قانون کے مطابق: V = I × R = 3 × 4 = 12 V۔",
                    },
                    {
                        "item_id": "sci-3",
                        "prompt": "خالص پانی کی pH قیمت 25°C پر کتنی ہوتی ہے؟",
                        "item_type": "mcq",
                        "options": ["7", "1", "14", "5"],
                        "correct_answer": "7",
                        "hint": "خالص پانی معتدل (Neutral) ہوتا ہے۔",
                        "explanation": "معتدل محلول (Neutral) جیسے خالص پانی کی pH قیمت 7 ہوتی ہے۔",
                    },
                ],
            )
        return (
            "Science Explorer Challenge",
            [
                {
                    "item_id": "sci-1",
                    "prompt": "What is the functional structural unit of the human kidney?",
                    "item_type": "mcq",
                    "options": ["Nephron", "Neuron", "Alveolus", "Villus"],
                    "correct_answer": "Nephron",
                    "hint": "It filters blood plasma to remove urea.",
                    "explanation": "Each kidney contains over a million nephrons responsible for filtration and urine formation.",
                },
                {
                    "item_id": "sci-2",
                    "prompt": "Using Ohm's Law (V = IR), if Resistance R = 4 Ω and Current I = 3 A, what is Voltage V?",
                    "item_type": "mcq",
                    "options": ["12 V", "7 V", "1.33 V", "24 V"],
                    "correct_answer": "12 V",
                    "hint": "Multiply current I by resistance R.",
                    "explanation": "By Ohm's Law: V = I × R = 3 A × 4 Ω = 12 V.",
                },
                {
                    "item_id": "sci-3",
                    "prompt": "What is the pH value of pure neutral water at 25°C?",
                    "item_type": "mcq",
                    "options": ["7", "1", "14", "5"],
                    "correct_answer": "7",
                    "hint": "Pure water is neither acidic nor basic.",
                    "explanation": "Neutral solutions have pH = 7, acids have pH < 7, and bases have pH > 7.",
                },
            ],
        )

    if mode == "picture_learning":
        if lang == "urdu":
            return (
                "تصویری تعلیم — ڈایاگرام چیلنج",
                [
                    {
                        "item_id": "pic-1",
                        "diagram_id": "right_triangle",
                        "prompt": "اوپر دکھائے گئے قائمۃ الزاویہ مثلث (Right Triangle) میں 90° زاویے کے سامنے والا سب سے لمبا ضلع کیا کہلاتا ہے؟",
                        "item_type": "mcq",
                        "options": ["وتر (Hypotenuse)", "قاعدہ (Base)", "عمود (Perpendicular)", "قطر (Diameter)"],
                        "correct_answer": "وتر (Hypotenuse)",
                        "hint": "مسئلہ فیثاغورث میں اسے c سے ظاہر کیا جاتا ہے۔",
                        "explanation": "قائمۃ الزاویہ مثلث میں 90° کے سامنے والا ضلع وتر (Hypotenuse) کہلاتا ہے اور c² = a² + b²۔",
                    },
                    {
                        "item_id": "pic-2",
                        "diagram_id": "ohms_circuit",
                        "prompt": "دکھائے گئے برقی سرکٹ (Electric Circuit) میں بیٹری (V = 10V) اور مزاحمت (R = 5Ω) جڑی ہوئی ہیں۔ کرنٹ I کتنا ہوگا؟",
                        "item_type": "mcq",
                        "options": ["2 A", "50 A", "5 A", "0.5 A"],
                        "correct_answer": "2 A",
                        "hint": "I = V / R کا فارمولا استعمال کریں۔",
                        "explanation": "اوہم کے قانون سے I = V / R = 10 / 5 = 2 A۔",
                    },
                    {
                        "item_id": "pic-3",
                        "diagram_id": "photosynthesis",
                        "prompt": "پودے کے پتے کی ڈایاگرام میں کون سی گیس سورج کی روشنی میں جذب ہو کر گلوکوز بناتی ہے؟",
                        "item_type": "mcq",
                        "options": ["کاربن ڈائی آکسائیڈ (CO₂)", "نائٹروجن (N₂)", "آرگون (Ar)", "میتھین (CH₄)"],
                        "correct_answer": "کاربن ڈائی آکسائیڈ (CO₂)",
                        "hint": "پودے CO₂ اور پانی جذب کر کے آکسیجن (O₂) خارج کرتے ہیں۔",
                        "explanation": "ضیائی تالیف (Photosynthesis) میں پودے CO₂ + H₂O سے گلوکوز اور O₂ تیار کرتے ہیں۔",
                    },
                ],
            )
        return (
            "Picture-Based Learning — Diagram Challenge",
            [
                {
                    "item_id": "pic-1",
                    "diagram_id": "right_triangle",
                    "prompt": "In the right-angled triangle diagram above, what is the longest side opposite the 90° angle called?",
                    "item_type": "mcq",
                    "options": ["Hypotenuse", "Base", "Perpendicular", "Chord"],
                    "correct_answer": "Hypotenuse",
                    "hint": "Represented by c in c² = a² + b².",
                    "explanation": "The side opposite the 90° right angle is always the hypotenuse (longest side).",
                },
                {
                    "item_id": "pic-2",
                    "diagram_id": "ohms_circuit",
                    "prompt": "In the circuit diagram above with V = 10 V and R = 5 Ω, what current I flows through the resistor?",
                    "item_type": "mcq",
                    "options": ["2 A", "50 A", "5 A", "0.5 A"],
                    "correct_answer": "2 A",
                    "hint": "Use Ohm's Law: I = V / R.",
                    "explanation": "By Ohm's Law, I = V / R = 10 V / 5 Ω = 2 A.",
                },
                {
                    "item_id": "pic-3",
                    "diagram_id": "photosynthesis",
                    "prompt": "Looking at the leaf photosynthesis diagram above, which gas is absorbed alongside water to produce glucose?",
                    "item_type": "mcq",
                    "options": ["Carbon Dioxide (CO₂)", "Nitrogen (N₂)", "Argon (Ar)", "Methane (CH₄)"],
                    "correct_answer": "Carbon Dioxide (CO₂)",
                    "hint": "Plants take in CO₂ and release O₂.",
                    "explanation": "During photosynthesis, chlorophyll captures light energy to convert CO₂ and H₂O into glucose and O₂.",
                },
            ],
        )

    # Default / Brain Blast mixed sprint
    seed_val = seed or int(hashlib.sha256(f"{mode}:{lang}:{difficulty}".encode()).hexdigest()[:8], 16)
    math_part = generate_math_challenge_items(lang=lang, difficulty=difficulty, count=2, seed=seed_val)
    _, sci_part = generate_funzone_items(mode="science_explorer", lang=lang, difficulty=difficulty, seed=seed_val)
    title = "برین بلاسٹ چیلنج (Brain Blast)" if lang == "urdu" else "Brain Blast Challenge"
    return title, (math_part + sci_part)[:5]
