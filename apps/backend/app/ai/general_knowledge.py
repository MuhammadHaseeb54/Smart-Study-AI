from __future__ import annotations

import ast
import math
import os
import re
from urllib.parse import quote

import httpx

from app.ai.numerical_solver import solve_curriculum_numerical
from app.models.student import PreferredLanguage


# ---------------------------------------------------------------------------
# 1. Safe Math & Equation Solver (English + Roman Urdu + Urdu Script)
# ---------------------------------------------------------------------------
_ALLOWED_BINOPS = {
    ast.Add: lambda a, b: a + b,
    ast.Sub: lambda a, b: a - b,
    ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b,
    ast.Pow: lambda a, b: a**b if abs(b) <= 20 else float("nan"),
    ast.Mod: lambda a, b: a % b,
}
_ALLOWED_UNARYOPS = {
    ast.UAdd: lambda a: +a,
    ast.USub: lambda a: -a,
}


def _safe_eval_expr(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _safe_eval_expr(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINOPS:
        return _ALLOWED_BINOPS[type(node.op)](
            _safe_eval_expr(node.left), _safe_eval_expr(node.right)
        )
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARYOPS:
        return _ALLOWED_UNARYOPS[type(node.op)](_safe_eval_expr(node.operand))
    raise ValueError("Unsupported expression")


def _pick_lang(lang: PreferredLanguage, en: str, roman: str, urdu: str) -> str:
    if lang == PreferredLanguage.URDU:
        return urdu
    if lang == PreferredLanguage.ROMAN_URDU:
        return roman
    return en


def try_solve_general_math(question: str, lang: PreferredLanguage) -> str | None:
    q = question.strip()

    # Check curriculum physics/chemistry numerical solver first
    solved = solve_curriculum_numerical(q)
    if solved is not None:
        steps_md = "\n".join(f"{i}. {s}" for i, s in enumerate(solved.steps, start=1))
        return _pick_lang(
            lang,
            en=(
                f"### Step-by-Step Numerical Solution ({solved.title})\n\n"
                f"**Formula:** `{solved.formula}`\n\n"
                f"**Steps:**\n{steps_md}\n\n"
                f"**Final Answer:** **{solved.final_answer}**"
            ),
            roman=(
                f"### Step-by-Step Numerical Hal ({solved.title})\n\n"
                f"**Formula:** `{solved.formula}`\n\n"
                f"**Marahil (Steps):**\n{steps_md}\n\n"
                f"**Aakhri Jawab:** **{solved.final_answer}**"
            ),
            urdu=(
                f"### مرحلہ وار عددی حل ({solved.title})\n\n"
                f"**کلیہ (Formula):** `{solved.formula}`\n\n"
                f"**مراحل:**\n{steps_md}\n\n"
                f"**حتمی جواب:** **{solved.final_answer}**"
            ),
        )

    # Check quadratic equation ax^2 + bx + c = 0
    quad_m = re.search(
        r"([+-]?\s*\d*)\s*x\^2\s*([+-]\s*\d*)\s*x\s*([+-]\s*\d+)\s*=\s*0",
        q.replace(" ", "").replace("²", "^2"),
        re.IGNORECASE,
    )
    if quad_m:
        def _parse_coeff(raw: str) -> float:
            if raw in ("", "+"):
                return 1.0
            if raw == "-":
                return -1.0
            return float(raw)

        a = _parse_coeff(quad_m.group(1))
        b = _parse_coeff(quad_m.group(2))
        c = float(quad_m.group(3))
        if a != 0:
            disc = b * b - 4 * a * c
            if disc >= 0:
                r1 = (-b + math.sqrt(disc)) / (2 * a)
                r2 = (-b - math.sqrt(disc)) / (2 * a)
                ans_en = f"`x = {r1:.4g}` and `x = {r2:.4g}`"
                ans_ur = f"`x = {r1:.4g}` اور `x = {r2:.4g}`"
            else:
                real = -b / (2 * a)
                imag = math.sqrt(-disc) / (2 * a)
                ans_en = f"`x = {real:.4g} ± {imag:.4g}i` (complex roots)"
                ans_ur = f"`x = {real:.4g} ± {imag:.4g}i` (غیر حقیقی روٹس)"
            return _pick_lang(
                lang,
                en=(
                    "### Quadratic Equation Solution (Step-by-Step)\n\n"
                    f"1. **Standard Form:** `a = {a:g}, b = {b:g}, c = {c:g}`\n"
                    f"2. **Discriminant:** `Δ = b² - 4ac = ({b:g})² - 4({a:g})({c:g}) = {disc:g}`\n"
                    "3. **Quadratic Formula:** `x = (-b ± √Δ) / (2a)`\n"
                    f"4. **Final Answer:** {ans_en}"
                ),
                roman=(
                    "### Quadratic Equation ka Step-by-Step Hal\n\n"
                    f"1. **Values:** `a = {a:g}, b = {b:g}, c = {c:g}`\n"
                    f"2. **Discriminant:** `Δ = b² - 4ac = ({b:g})² - 4({a:g})({c:g}) = {disc:g}`\n"
                    "3. **Quadratic Formula:** `x = (-b ± √Δ) / (2a)`\n"
                    f"4. **Jawab:** {ans_en}"
                ),
                urdu=(
                    "### دو درجی مساوات کا مرحلہ وار حل\n\n"
                    f"1. **معیاری قیمتیں:** `a = {a:g}, b = {b:g}, c = {c:g}`\n"
                    f"2. **فرق کنندہ (Discriminant):** `Δ = b² - 4ac = ({b:g})² - 4({a:g})({c:g}) = {disc:g}`\n"
                    "3. **دو درجی کلیہ:** `x = (-b ± √Δ) / (2a)`\n"
                    f"4. **حتمی جواب:** {ans_ur}"
                ),
            )

    # Check simple linear equation ax + b = c
    lin_m = re.search(
        r"([+-]?\d*)\s*x\s*([+-]\d+)?\s*=\s*([+-]?\d+(?:\.\d+)?)",
        q.replace(" ", ""),
        re.IGNORECASE,
    )
    if lin_m and "^" not in q and "²" not in q:
        raw_a = lin_m.group(1)
        a = 1.0 if raw_a in ("", "+") else (-1.0 if raw_a == "-" else float(raw_a))
        b = float(lin_m.group(2)) if lin_m.group(2) else 0.0
        c = float(lin_m.group(3))
        if a != 0:
            x = (c - b) / a
            return _pick_lang(
                lang,
                en=(
                    "### Linear Equation Solution\n\n"
                    f"1. **Equation:** `{a:g}x + ({b:g}) = {c:g}`\n"
                    f"2. **Isolate x term:** `{a:g}x = {c - b:g}`\n"
                    f"3. **Divide by {a:g}:** `x = {x:g}`\n\n"
                    f"**Final Answer:** **x = {x:g}**"
                ),
                roman=(
                    "### Linear Equation ka Hal\n\n"
                    f"1. **Equation:** `{a:g}x + ({b:g}) = {c:g}`\n"
                    f"2. **x wali raqam alag karein:** `{a:g}x = {c - b:g}`\n"
                    f"3. **{a:g} par taqseem karein:** `x = {x:g}`\n\n"
                    f"**Jawab:** **x = {x:g}**"
                ),
                urdu=(
                    "### خطی مساوات کا مرحلہ وار حل\n\n"
                    f"1. **مساوات:** `{a:g}x + ({b:g}) = {c:g}`\n"
                    f"2. **x کی رقم علیحدہ کریں:** `{a:g}x = {c - b:g}`\n"
                    f"3. **دونوں طرف {a:g} پر تقسیم کریں:** `x = {x:g}`\n\n"
                    f"**حتمی جواب:** **x = {x:g}**"
                ),
            )

    # Check pure arithmetic expression inside the question
    expr_m = re.search(
        r"(?:^|[\s:=])(\(?-?\d+(?:\.\d+)?(?:\s*[\+\-\*\/\^%]\s*\(?-?\d+(?:\.\d+)?\)?)+)",
        q,
    )
    if expr_m:
        raw_expr = expr_m.group(1).strip()
        py_expr = raw_expr.replace("^", "**")
        try:
            tree = ast.parse(py_expr, mode="eval")
            val = _safe_eval_expr(tree)
            if not math.isnan(val) and not math.isinf(val):
                val_str = str(int(val)) if val == int(val) else f"{val:.4f}".rstrip("0").rstrip(".")
                return _pick_lang(
                    lang,
                    en=f"### Quick Math Calculation\n\n**Expression:** `{raw_expr}`\n\n**Result:** **{val_str}**",
                    roman=f"### Fori Hisab (Calculation)\n\n**Sawal:** `{raw_expr}`\n\n**Jawab:** **{val_str}**",
                    urdu=f"### فوری ریاضی حساب\n\n**مسئلہ:** `{raw_expr}`\n\n**جواب:** **{val_str}**",
                )
        except Exception:
            pass

    return None


# ---------------------------------------------------------------------------
# 2. Comprehensive Trilingual AI Chatbot Knowledge Base (EN + Roman Urdu + Urdu)
# Each entry: (keywords, english_answer, roman_urdu_answer, urdu_script_answer)
# ---------------------------------------------------------------------------
GENERAL_KB: list[tuple[tuple[str, ...], str, str, str]] = [
    (
        ("photosynthesis", "chlorophyll", "plants make food", "فوٹو سنتھیسز", "ضیائی تالیف", "پودے خوراک"),
        "**Photosynthesis** is the process by which green plants convert sunlight, carbon dioxide (`CO₂`), and water (`H₂O`) into glucose (`C₆H₁₂O₆`) and oxygen (`O₂`) using chlorophyll.\n\n**Equation:** `6CO₂ + 6H₂O + Sunlight → C₆H₁₂O₆ + 6O₂`\n\n- **Light Reactions (Thylakoids):** Capture light energy to split water and produce ATP.\n- **Dark Reactions / Calvin Cycle (Stroma):** Use CO₂ and ATP to build glucose.",
        "**Photosynthesis** woh amal hai jis mein sabz pauday sooraj ki roshni, pani (`H₂O`), aur carbon dioxide (`CO₂`) ko chlorophyll ki madad se apni khurak (glucose) aur oxygen (`O₂`) mein tabdeel karte hain.\n\n**Equation:** `6CO₂ + 6H₂O + Roshni → C₆H₁₂O₆ + 6O₂`",
        "**فوٹو سنتھیسز (ضیائی تالیف)** وہ قدرتی عمل ہے جس کے ذریعے سبز پودے سورج کی روشنی، کاربن ڈائی آکسائیڈ (`CO₂`) اور پانی (`H₂O`) کی مدد سے کلوروفل میں اپنی خوراک (گلوکوز) اور آکسیجن (`O₂`) تیار کرتے ہیں۔\n\n**کیمیائی مساوات:** `6CO₂ + 6H₂O + روشنی → C₆H₁₂O₆ + 6O₂`\n\n- **روشنی کے تعاملات (Light Reactions):** کلوروفل سورج کی توانائی جذب کر کے ATP بناتا ہے۔\n- **تاریک تعاملات (Calvin Cycle):** کاربن ڈائی آکسائیڈ سے گلوکوز تیار ہوتا ہے۔",
    ),
    (
        ("newton", "law of motion", "inertia", "f = ma", "نیوٹن", "قانون حرکت", "جمود"),
        "**Newton's Three Laws of Motion:**\n1. **First Law (Inertia):** An object stays at rest or in uniform motion unless acted upon by a net external force.\n2. **Second Law (`F = ma`):** Net force produces acceleration directly proportional to force and inversely proportional to mass.\n3. **Third Law (Action & Reaction):** Every action has an equal and opposite reaction.",
        "**Newton ke Harkat ke Teen Qawaneen:**\n1. **Pehla Qanoon (Inertia):** Koi jism sakoon ya yak-saan harkat mein rehta hai jab tak us par koi bahari force na lage.\n2. **Doosra Qanoon (`F = ma`):** Force lagane se acceleration paida hota hai jo force ke directly proportional hota hai.\n3. **Teesra Qanoon:** Har amal (action) ka barabar aur mukhalif rad-e-amal (reaction) hota hai.",
        "**نیوٹن کے حرکت کے تین قوانین:**\n1. **پہلا قانون (جمود / Inertia):** ہر جسم اپنی سکون یا یکساں حرکت کی حالت برقرار رکھتا ہے جب تک اس پر کوئی بیرونی قوت (Force) عمل نہ کرے۔\n2. **دوسرا قانون (`F = ma`):** جب کسی جسم پر قوت لگائی جاتی ہے تو اس میں پیدا ہونے والا اسراع (Acceleration) قوت کے راست متناسب اور کمیت کے بالعکس متناسب ہوتا ہے۔\n3. **تیسرا قانون (عمل اور ردِعمل):** ہر عمل کا ایک برابر مگر مخالف سمت میں ردِعمل ہوتا ہے۔",
    ),
    (
        ("ohm", "voltage", "resistance", "electric current", "اوہم", "وولٹیج", "مزاحمت", "کرنٹ"),
        "**Ohm's Law** states that the current (`I`) flowing through a conductor is directly proportional to the potential difference (`V`) across its ends, provided temperature stays constant.\n\n**Formula:** `V = I × R`\n- `V` = Voltage (Volts)\n- `I` = Current (Amperes)\n- `R` = Resistance (Ohms, `Ω`)\n\n**Example:** If `I = 2 A` and `R = 5 Ω`, then `V = 2 × 5 = 10 V`.",
        "**Ohm's Law** ke mutabiq kisi conductor mein behne wala current (`I`) us ke siron ke darmiyan voltage (`V`) ke directly proportional hota hai (jab temperature constant rahe).\n\n**Formula:** `V = I × R`\n**Misal:** Agar `I = 2 A` aur `R = 5 Ω` ho to `V = 2 × 5 = 10 V`.",
        "**اوہم کا قانون (Ohm's Law):** اگر کسی موصل (Conductor) کا درجہ حرارت مستقل رہے تو اس میں بہنے والا برقی کرنٹ (`I`) اس کے سروں کے درمیان وولٹیج (`V`) کے راست متناسب ہوتا ہے۔\n\n**کلیہ:** `V = I × R`\n- `V` = وولٹیج (وولٹ)\n- `I` = برقی کرنٹ (ایمپیئر)\n- `R` = مزاحمت (اوہم `Ω`)\n\n**مثال:** اگر `I = 2 A` اور `R = 5 Ω` ہو تو `V = 2 × 5 = 10 V` ہوگا۔",
    ),
    (
        ("gravity", "gravitation", "mass and weight", "mass aur weight", "کشش ثقل", "کمیت اور وزن", "وزن"),
        "**Gravity & Mass vs. Weight:**\n- **Gravity:** Attractive force between any two masses (`F = G m₁m₂ / r²`). On Earth, `g ≈ 9.8 m/s²`.\n- **Mass (`m`):** Amount of matter in a body (unit: `kg`). It stays the same everywhere.\n- **Weight (`W = mg`):** Gravitational force acting on a body (unit: Newton `N`). Weight changes on the Moon because `g` is smaller.",
        "**Gravity aur Mass vs Weight:**\n- **Gravity:** Zameen ki kashish-e-saqal jo har cheez ko apni taraf khainchti hai (`g ≈ 9.8 m/s²`).\n- **Mass (`m`):** Jism mein maaday ki miqdar (`kg`) — yeh har jagah aik jaisa rehta hai.\n- **Weight (`W = mg`):** Zameen ki kashish ki force (`Newton`) — yeh chand par kam ho jata hai.",
        "**کششِ ثقل اور کمیت و وزن میں فرق:**\n- **کششِ ثقل (Gravity):** زمین کی وہ قوت جو ہر جسم کو اپنے مرکز کی طرف کھینچتی ہے (`g ≈ 9.8 m/s²`)۔\n- **کمیت (Mass):** کسی جسم میں مادے کی مقدار جس کی اکائی کلوگرام (`kg`) ہے۔ یہ ہر جگہ یکساں رہتی ہے۔\n- **وزن (Weight):** کسی جسم پر لگنے والی کششِ ثقل کی قوت (`W = mg`)، جس کی اکائی نیوٹن (`N`) ہے۔ چاند پر وزن کم ہو جاتا ہے۔",
    ),
    (
        ("quadratic", "discriminant", "دو درجی", "فرق کنندہ"),
        "**Quadratic Equation:** Standard form is `ax² + bx + c = 0` (`a ≠ 0`).\n- **Quadratic Formula:** `x = (-b ± √(b² - 4ac)) / (2a)`\n- **Discriminant:** `Δ = b² - 4ac` tells the nature of roots (`Δ > 0`: real & distinct, `Δ = 0`: real & equal, `Δ < 0`: complex).\n\n*Send me any quadratic equation like `x^2 - 5x + 6 = 0` and I'll solve it step-by-step!*",
        "**Quadratic Equation:** Standard form `ax² + bx + c = 0` (`a ≠ 0`) hoti hai.\n- **Quadratic Formula:** `x = (-b ± √(b² - 4ac)) / (2a)`\n- **Discriminant:** `Δ = b² - 4ac` se roots ki qisam pata chalti hai.\n\n*Koi bhi equation bhejein jaise `x^2 - 5x + 6 = 0`, main step-by-step hal kar doonga!*",
        "**دو درجی مساوات (Quadratic Equation):** اس کی معیاری شکل `ax² + bx + c = 0` ہے جہاں `a ≠ 0` ہو۔\n- **دو درجی کلیہ:** `x = (-b ± √(b² - 4ac)) / (2a)`\n- **فرق کنندہ (Discriminant):** `Δ = b² - 4ac` روٹس کی نوعیت بتاتا ہے (`Δ = 0` پر روٹس برابر اور حقیقی ہوتے ہیں)۔\n\n*کوئی بھی مساوات لکھیں جیسے `x^2 - 5x + 6 = 0` تو میں فوراً مرحلہ وار حل کر دوں گا!*",
    ),
    (
        ("acid", "base", "ph scale", "neutralization", "تیزاب", "اساس", "نمک"),
        "**Acids, Bases & pH Scale:**\n- **Acids (`pH < 7`):** Taste sour, donate `H⁺` ions, turn blue litmus red (e.g., `HCl`, `H₂SO₄`).\n- **Bases (`pH > 7`):** Taste bitter, soapy feel, accept `H⁺` / release `OH⁻`, turn red litmus blue (e.g., `NaOH`).\n- **Neutralization:** `Acid + Base → Salt + Water` (`HCl + NaOH → NaCl + H₂O`).",
        "**Acids, Bases aur pH Scale:**\n- **Acids (`pH < 7`):** Khattay hote hain aur blue litmus ko red kar dete hain (jaise `HCl`).\n- **Bases (`pH > 7`):** Karway hote hain aur red litmus ko blue karte hain (jaise `NaOH`).\n- **Neutralization:** Acid aur Base mil kar Salt aur Pani banate hain.",
        "**تیزاب (Acids)، اساس (Bases) اور pH اسکیل:**\n- **تیزاب (`pH < 7`):** ذائقے میں ترش ہوتے ہیں، `H⁺` آئنز دیتے ہیں اور نیلے لٹمس کو سرخ کر دیتے ہیں (مثلاً `HCl`, `H₂SO₄`)۔\n- **اساس (`pH > 7`):** ذائقے میں کڑوے ہوتے ہیں اور سرخ لٹمس کو نیلا کر دیتے ہیں (مثلاً `NaOH`)۔\n- **تعدیل (Neutralization):** تیزاب اور اساس مل کر نمک اور پانی بناتے ہیں: `HCl + NaOH → NaCl + H₂O`۔",
    ),
    (
        ("solar system", "planet", "earth", "mars", "sun", "moon", "نظام شمسی", "سیارے", "سورج", "زمین", "چاند"),
        "**The Solar System 🌌:**\nOur Solar System has the **Sun** at the center and **8 planets** orbiting it:\n1. Mercury (closest to Sun)\n2. Venus (hottest planet)\n3. **Earth** (our home with liquid water & life)\n4. Mars (the Red Planet)\n5. Jupiter (largest planet)\n6. Saturn (famous for its icy rings)\n7. Uranus & 8. Neptune (ice giants).",
        "**Solar System (Nizam-e-Shamsi) 🌌:**\nHamare nizam-e-shamsi ke markaz mein **Sooraj** hai aur us ke gird **8 sayyaray (planets)** ghoomte hain: Mercury, Venus, **Earth (Zameen)**, Mars (Surkh Sayyara), Jupiter (sab se bara), Saturn (rings wala), Uranus aur Neptune.",
        "**نظامِ شمسی (Solar System) 🌌:**\nہمارے نظامِ شمسی کے مرکز میں **سورج** ہے اور اس کے گرد **8 سیارے** گردش کرتے ہیں:\n1. عطارد (Mercury) — سورج کے سب سے قریب\n2. زہرہ (Venus) — سب سے گرم سیارہ\n3. **زمین (Earth)** — جہاں زندگی اور پانی موجود ہے\n4. مریخ (Mars) — سرخ سیارہ\n5. مشتری (Jupiter) — سب سے بڑا سیارہ\n6. زحل (Saturn) — خوبصورت حلقوں والا سیارہ\n7. یورینس اور 8. نیپچون۔",
    ),
    (
        ("water cycle", "evaporation", "condensation", "rain", "آبی چکر", "بارش", "تبخیر"),
        "**The Water Cycle 💧:**\n1. **Evaporation:** Sun heats rivers and oceans, turning liquid water into water vapor.\n2. **Condensation:** Vapor rises, cools, and forms clouds.\n3. **Precipitation:** Water falls back to Earth as rain or snow.\n4. **Collection:** Water gathers in rivers, lakes, and groundwater and the cycle repeats!",
        "**Water Cycle (Pani ka Chakkar) 💧:**\n1. **Evaporation:** Sooraj ki garmi se pani bhaap (vapor) ban kar upar uthta hai.\n2. **Condensation:** Upar thanda ho kar baadal bante hain.\n3. **Precipitation:** Baadalon se barish ya baraf barasti hai aur pani dobara daryaon mein jama ho jata hai.",
        "**آبی چکر (Water Cycle) 💧:**\n1. **عملِ تبخیر (Evaporation):** سورج کی گرمی سے دریاؤں اور سمندروں کا پانی بخارات بن کر اوپر اٹھتا ہے۔\n2. **عملِ تکثیف (Condensation):** بلندی پر بخارات ٹھنڈے ہو کر بادل بناتے ہیں۔\n3. **بارش (Precipitation):** بادلوں سے پانی بارش یا برف کی صورت میں زمین پر برستا ہے اور دوبارہ دریاؤں میں جمع ہو جاتا ہے۔",
    ),
    (
        ("heart", "brain", "human body", "blood", "دل", "دماغ", "انسانی جسم", "خون"),
        "**Human Heart & Brain Essentials ❤️🧠:**\n- **Heart:** A 4-chambered muscular organ (2 atria, 2 ventricles) that pumps oxygenated blood to the body via arteries and returns deoxygenated blood via veins.\n- **Brain:** Control center of the nervous system — **Cerebrum** (thinking & memory), **Cerebellum** (balance & movement), and **Medulla** (breathing & heartbeat).",
        "**Insani Dil aur Dimagh ❤️🧠:**\n- **Dil (Heart):** 4 khanon par mushtamil aza jo poore jism mein khoon pump karta hai.\n- **Dimagh (Brain):** Jism ka control center — **Cerebrum** (soch aur yaadasht), **Cerebellum** (tawazun/balance), aur **Medulla** (saans aur dil ki dhadkan).",
        "**انسانی دل اور دماغ ❤️🧠:**\n- **دل (Heart):** چار خانوں پر مشتمل عضلاتی عضو ہے جو پورے جسم میں آکسیجن والا خون پمپ کرتا ہے۔\n- **دماغ (Brain):** اعصابی نظام کا مرکز ہے:\n  - **سیریبرم (Cerebrum):** سوچنے، سیکھنے اور یادداشت کا مرکز۔\n  - **سیری بیلم (Cerebellum):** جسم کا توازن اور حرکات کنٹرول کرتا ہے۔\n  - **میڈولا (Medulla):** سانس اور دل کی دھڑکن کو کنٹرول کرتا ہے۔",
    ),
    (
        ("artificial intelligence", "what is ai", "machine learning", "computer", "internet", "programming", "python", "کمپیوٹر", "انٹرنیٹ", "مصنوعی ذہانت", "پروگرامنگ"),
        "**Computers, Programming & Artificial Intelligence 💻🤖:**\n- **Computer:** An electronic machine that takes input, processes data via the CPU & memory, and produces output.\n- **Programming:** Writing step-by-step instructions (in C, Python, JavaScript, etc.) that computers execute.\n- **Artificial Intelligence (AI):** Technology enabling software to understand language, solve problems, and assist humans — just like **Zuno**!",
        "**Computer, Programming aur AI 💻🤖:**\n- **Computer:** Aisi electronic machine jo input leti hai, CPU se process karti hai aur output deti hai.\n- **Programming:** Computer ko C ya Python jaisi zaban mein hidayat (instructions) dena.\n- **Artificial Intelligence (AI):** Aisa smart software jo insano ki tarah seekh aur madad kar sake — bilkul **Zuno** ki tarah!",
        "**کمپیوٹر، پروگرامنگ اور مصنوعی ذہانت (AI) 💻🤖:**\n- **کمپیوٹر:** ایک الیکٹرانک مشین ہے جو ان پٹ لیتی ہے، CPU کے ذریعے ڈیٹا پراسیس کرتی ہے اور نتیجہ (آؤٹ پٹ) دکھاتی ہے۔\n- **پروگرامنگ:** کمپیوٹر کو C یا Python جیسی زبانوں میں مرحلہ وار ہدایات دینا۔\n- **مصنوعی ذہانت (AI):** ایسا جدید سافٹ ویئر جو زبان سمجھ سکے، مسائل حل کر سکے اور طلبہ کی رہنمائی کر سکے — بالکل **زونو (Zuno)** کی طرح!",
    ),
    (
        ("quran", "tarjuma", "surah", "badr", "uhud", "hudaibiyah", "zakat", "islam", "قرآن", "ترجمۃ القرآن", "سورۃ", "غزوہ بدر", "اسلامیات", "زکوٰۃ"),
        "**Islamiat & Tarjuma-tul-Quran Key Highlights 📖:**\n- **Holy Quran:** 114 Surahs and 30 Paras; **Surah Al-Baqarah** is the longest Surah, and **Surah Yaseen** is called the *Heart of the Quran*.\n- **Battle of Badr:** Fought on **17 Ramadan 2 AH** — first decisive victory of Muslims.\n- **Treaty of Hudaibiyah:** Signed in **6 AH**, called *Fath-e-Mubeen*.\n- **Zakat:** Means purification and growth; one of the five pillars of Islam.",
        "**Islamiat aur Tarjuma-tul-Quran ke Aham Nuqaat 📖:**\n- **Quran Majeed:** Kul 114 Suratein aur 30 Paray hain. **Surah Al-Baqarah** sab se lambi Surah aur **Surah Yaseen** ko Quran ka dil kaha jata hai.\n- **Ghazwa-e-Badr:** 17 Ramazan 2 Hijri ko pesh aya.\n- **Sulh-e-Hudaibiyah:** 6 Hijri mein hui jise Fath-e-Mubeen kaha gaya.\n- **Zakat:** Maal ko paak karne aur barkat ka zariya.",
        "**اسلامیات اور ترجمۃ القرآن کے اہم نکات 📖:**\n- **قرآن مجید:** کل **114 سورتیں** اور **30 پارے** ہیں۔ **سورۃ البقرہ** سب سے طویل سورت ہے اور **سورۃ یٰسین** کو حدیث میں قرآن کا دل قرار دیا گیا ہے۔\n- **غزوہ بدر:** 17 رمضان **2 ہجری** کو پیش آیا جو حق و باطل کا پہلا عظیم معرکہ تھا۔\n- **صلح حدیبیہ:** **6 ہجری** میں ہوئی جسے قرآن نے *فتحِ مبین* فرمایا۔\n- **زکوٰۃ:** اسلام کا اہم رکن جس کے لغوی معنی پاکیزگی اور بڑھوتری کے ہیں۔\n\n*اگر آپ کسی خاص سورت یا آیت کا تعارف جاننا چاہتے ہیں تو ضرور پوچھیں!*",
    ),
    (
        ("pakistan", "allama iqbal", "quaid-e-azam", "quaid e azam", "1947", "1973", "lahore resolution", "پاکستان", "علامہ اقبال", "قائداعظم", "آئین"),
        "**Pakistan Studies Key Highlights 🇵🇰:**\n- **Lahore Resolution:** Passed on **23 March 1940** at Minto Park (Minar-e-Pakistan), Lahore.\n- **Independence:** **14 August 1947**, under the leadership of **Quaid-e-Azam Muhammad Ali Jinnah**.\n- **Allama Iqbal:** Poet of the East (*Shair-e-Mashriq*), presented the Allahabad Address (1930).\n- **1973 Constitution:** Enforced on **14 August 1973** with a bicameral Parliament (Senate + National Assembly).",
        "**Pakistan Studies ke Aham Nuqaat 🇵🇰:**\n- **Qarardad-e-Lahore:** 23 March 1940 ko Lahore mein manzoor hui.\n- **Azaadi:** 14 August 1947 ko Quaid-e-Azam ki qiyadat mein Pakistan bana.\n- **Allama Iqbal:** Shair-e-Mashriq jinhon ne 1930 ka Khutba-e-Allahabad diya.\n- **1973 ka Aaeen:** 14 August 1973 ko nafiz hua (Senate + National Assembly).",
        "**مطالعہ پاکستان کے اہم نکات 🇵🇰:**\n- **قراردادِ لاہور:** 23 مارچ 1940 کو منٹو پارک (مینارِ پاکستان) لاہور میں منظور ہوئی۔\n- **قیامِ پاکستان:** 14 اگست 1947 کو **قائداعظم محمد علی جناح** کی قیادت میں پاکستان معرضِ وجود میں آیا۔\n- **علامہ محمد اقبال:** شاعرِ مشرق جنہوں نے 1930 کے خطبہ الہ آباد میں الگ وطن کا تصور پیش کیا۔\n- **1973 کا آئین:** 14 اگست 1973 کو نافذ ہوا جس کے تحت پارلیمنٹ سینٹ اور قومی اسمبلی پر مشتمل ہے۔",
    ),
    (
        ("dna", "rna", "cell", "mitosis", "meiosis", "homeostasis", "genetics", "mendel", "خلیہ", "ہومیوسٹیسس", "وراثت"),
        "**Core Biology Concepts 🧬:**\n- **Homeostasis:** Maintaining a stable internal body environment (water, salt, temperature).\n- **DNA:** Double-helix molecule carrying hereditary genetic information.\n- **Mitosis vs Meiosis:** Mitosis produces 2 identical cells (growth/repair); Meiosis produces 4 haploid gametes (reproduction).",
        "**Biology ke Bunyadi Concepts 🧬:**\n- **Homeostasis:** Bahar ki tabdeeli ke bawajood jism ke andaruni mahol ko mutawazin rakhna.\n- **DNA:** Double-helix molecule jo wirasati maloomat store karta hai.\n- **Mitosis / Meiosis:** Cell division ke do tareeqay (growth aur reproduction ke liye).",
        "**بیالوجی کے بنیادی تصورات 🧬:**\n- **ہومیوسٹیسس (Homeostasis):** بیرونی ماحول کی تبدیلیوں کے باوجود جسم کے اندرونی ماحول (پانی، نمکیات، درجہ حرارت) کو متوازن رکھنا۔\n- **ڈی این اے (DNA):** دوہری مرغولہ (Double-Helix) ساخت جو وراثتی معلومات محفوظ رکھتی ہے۔\n- **مائٹوسس اور میوسس:** مائٹوسس سے 2 ایک جیسے خلیے (نشوونما کے لیے) اور میوسس سے 4 خلیے (تولید کے لیے) بنتے ہیں۔",
    ),
    (
        ("study tip", "how to study", "exam prep", "board exam", "topper", "time table", "پڑھائی", "امتحان", "تیاری", "ٹائم ٹیبل"),
        "**Zuno's Top 5 Study Tips for Board Exams 🎯:**\n1. **25-Minute Focus Blocks:** Study 25 min with zero phone distractions, then take a 5-min break.\n2. **Follow the Pairing Scheme:** Check high-weightage chapters first in SmartStudy's *Pairing Schemes*.\n3. **Active Recall:** After reading a page, close the book and test yourself with a quick quiz or flashcards.\n4. **Practice Past Papers:** Solve the last 5 years of Punjab BISE MCQs & short questions.\n5. **Sleep & Revise:** Revise formulas before sleeping so your brain locks them into long-term memory!",
        "**Board Exams mein Top karne ke Zuno ke 5 Tips 🎯:**\n1. **25-Minute Focus:** Bina mobile ke 25 minute parhein, phir 5 minute break lein.\n2. **Pairing Scheme dekhein:** Pehle zyada marks wale chapters tayyar karein.\n3. **Active Recall:** Parhne ke baad khud se sawal poochein ya Flashcards use karein.\n4. **Past Papers:** Pichlay 5 saal ke board MCQs aur short questions zaroor hal karein.\n5. **Neend aur Revision:** Sone se pehle formulas zaroor dohra lein!",
        "**بورڈ امتحانات میں نمایاں کامیابی کے لیے زونو کے 5 سنہری اصول 🎯:**\n1. **25 منٹ کی توجہ:** موبائل دور رکھ کر 25 منٹ پوری توجہ سے پڑھیں، پھر 5 منٹ کا وقفہ لیں۔\n2. **پیئرنگ اسکیم فالو کریں:** پہلے زیادہ نمبروں والے ابواب مکمل تیار کریں۔\n3. **دہرائی (Active Recall):** سبق پڑھنے کے بعد کتاب بند کر کے خود سے سوالات پوچھیں یا فلیش کارڈز استعمال کریں۔\n4. **سابقہ پرچے (Past Papers):** پچھلے 5 سال کے بورڈ سوالات اور MCQs لازمی حل کریں۔\n5. **مکمل نیند اور صبح کی دہرائی:** روزانہ وقت پر سوئیں اور اہم کلیے روزانہ دہرائیں!",
    ),
    (
        ("joke", "funny", "laugh", "bored", "riddle", "motivate", "motivation", "tired", "لطیفہ", "پہیلی", "تھک", "حوصلہ"),
        "**Study Break Fun with Zuno! 🎉**\n\n**Joke:** Why did the math book look so sad? Because it had too many *problems*! 😄\n\n**Quick Brain Riddle:** I have cities, but no houses. I have mountains, but no trees. I have water, but no fish. What am I? *(Answer: A Map!)*\n\n**You've got this!** Even 15 focused minutes today moves you closer to an A+ in your Matric board exams!",
        "**Zuno ka Study Break Joke! 🎉**\n\n**Lateefa:** Math ki book hamesha udaas kyun rehti hai? Kyunke uske paas bohot zyada *problems* hoti hain! 😄\n\n**Paheli:** Woh kaunsi cheez hai jisme shehar hain magar ghar nahi, samandar hai magar pani nahi? *(Jawab: Naqsha / Map!)*\n\nBas thori si mehnat aur — aap Board Exams mein top zaroor karenge! 💪",
        "**زونو کے ساتھ ہلکا پھلکا وقفہ! 🎉**\n\n**لطیفہ:** ریاضی کی کتاب ہمیشہ اداس کیوں رہتی ہے؟ کیونکہ اس کے پاس بہت زیادہ *مسائل (Problems)* ہوتے ہیں! 😄\n\n**دلچسپ پہیلی:** وہ کون سی چیز ہے جس میں شہر ہیں مگر گھر نہیں، پہاڑ ہیں مگر درخت نہیں، سمندر ہے مگر پانی نہیں؟ *(جواب: نقشہ / Map!)*\n\n**ہمت رکھیں!** روزانہ صرف 15 سے 30 منٹ کی مستقل محنت آپ کو میٹرک بورڈ میں شاندار نمبر دلائے گی! 💪",
    ),
    (
        ("hello", "hi", "salam", "assalam", "hey", "how are you", "who are you", "zuno", "سلام", "السلام", "کون ہو", "کیسے ہو"),
        "**Hey! I'm Zuno 👋 — your Personal AI Learning Companion!**\n\nYou can ask me **anything** — Class 9 & 10 subjects, Math equations, Physics numericals, Chemistry formulas, Islamiat, Tarjuma-tul-Quran, general knowledge, or study tips!\n\nTry asking:\n- *\"Solve x^2 - 5x + 6 = 0\"*\n- *\"Explain Ohm's Law in simple words\"*\n- *\"Tell me about the Solar System\"*\n- *\"Give me board exam study tips!\"*",
        "**Assalam-o-Alaikum! 👋 Main Zuno hoon, aapka Personal AI Learning Companion!**\n\nAap mujhse **kuch bhi** pooch sakte hain — Class 9 & 10 ke subjects, Math ke sawal, Physics numericals, general knowledge, ya study tips!\n\nMisal ke taur par poochein:\n- *\"Quadratic formula samjha do\"*\n- *\"Photosynthesis kya hota hai?\"*\n- *\"Solve 2x + 5 = 15\"*",
        "**السلام علیکم! 👋 میں زونو (Zuno) ہوں — آپ کا ذاتی AI تعلیمی ساتھی!**\n\nآپ مجھ سے **کوئی بھی سوال** پوچھ سکتے ہیں — کلاس 9 اور 10 کے تمام مضامین، ریاضی کی مساوات، فزکس، کیمسٹری، بیالوجی، ترجمۃ القرآن، اسلامیات، یا عمومی معلومات!\n\nمثال کے طور پر پوچھیں:\n- *\"دو درجی مساوات آسان الفاظ میں سمجھائیں\"*\n- *\"اوہم کا قانون کیا ہے؟\"*\n- *\"نظامِ شمسی کے بارے میں بتائیں\"*\n- *\"Solve 2x + 5 = 15\"*",
    ),
]


# Class 9 & 10 Subject-wise Quick Revision Summaries (EN + Roman Urdu + Urdu Script)
SUBJECT_SUMMARIES: dict[str, tuple[str, str, str]] = {
    "biology": (
        "### Class 9 & 10 Biology — Key Syllabus Summary 🧬\n\n1. **Gaseous Exchange:** Stomata in plants; alveoli in human lungs.\n2. **Homeostasis:** Kidneys & **nephrons** maintain internal water/salt balance.\n3. **Coordination & Control:** Nervous system (Brain, Neurons) & Hormones (Insulin, Adrenaline).\n4. **Genetics & Inheritance:** DNA double helix, chromosomes, and **Mendel's Laws**.\n5. **Biotechnology:** Fermentation & genetic engineering.",
        "### Biology — Mukhtasar Summary 🧬\n\n1. **Gaseous Exchange:** Pauday stomata se aur insan alveoli se gason ka tabadla karte hain.\n2. **Homeostasis:** Gurday aur **nephrons** khoon saaf kar ke tawazun rakhte hain.\n3. **Coordination:** Dimagh, neurons aur hormones (Insulin, Adrenaline).\n4. **Inheritance:** DNA, genes aur **Mendel ke Qawaneen**.\n5. **Biotechnology:** Fermentation aur genetic engineering.",
        "### بیالوجی — مختصر نصابی خلاصہ 🧬\n\n1. **گیسوں کا تبادلہ:** پودے سٹومیٹا اور انسان پھیپھڑوں کے **ایلویولائی** کے ذریعے آکسیجن اور `CO₂` کا تبادلہ کرتے ہیں۔\n2. **ہومیوسٹیسس:** گردے اور **نیفرونز** خون صاف کر کے جسم کا اندرونی توازن برقرار رکھتے ہیں۔\n3. **کوآرڈینیشن اور کنٹرول:** دماغ، نیورانز اور ہارمونز (انسولین، ایڈرینالین) جسم کو کنٹرول کرتے ہیں۔\n4. **وراثت (Genetics):** DNA، جینز، کروموسومز اور **مینڈل کے قوانینِ وراثت**۔\n5. **بائیو ٹیکنالوجی:** خمیر (Fermentation) اور جینیاتی انجینئرنگ کے فوائد۔",
    ),
    "physics": (
        "### Class 9 & 10 Physics — Key Syllabus Summary ⚡\n\n1. **SHM & Waves:** Pendulum `T = 2π√(l/g)` and wave equation `v = fλ`.\n2. **Sound:** Mechanical wave, pitch, loudness, ultrasound.\n3. **Optics:** Reflection, refraction, lenses & mirror formula `1/f = 1/p + 1/q`.\n4. **Electricity:** Ohm's Law (`V = IR`), series/parallel circuits, power `P = VI`.\n5. **Nuclear Physics:** Radioactivity (α, β, γ), half-life, fission & fusion.",
        "### Physics — Mukhtasar Summary ⚡\n\n1. **SHM & Waves:** Pendulum `T = 2π√(l/g)` aur wave equation `v = fλ`.\n2. **Sound:** Mechanical wave, pitch, loudness aur ultrasound.\n3. **Optics:** Reflection, refraction, lenses aur `1/f = 1/p + 1/q`.\n4. **Electricity:** Ohm's Law (`V = IR`) aur power `P = VI`.\n5. **Nuclear Physics:** Radioactivity, half-life, fission aur fusion.",
        "### فزکس — مختصر نصابی خلاصہ ⚡\n\n1. **سادہ ہارمونک موشن اور موجیں:** پنڈولم کا کلیہ `T = 2π√(l/g)` اور موج کی مساوات `v = fλ`۔\n2. **آواز (Sound):** مکینیکل ویو، بلندی، پچ اور الٹراساؤنڈ کے استعمالات۔\n3. **جیومیٹریکل آپٹکس:** روشنی کا انعکاس، انعطاف، عدسے (Lenses) اور `1/f = 1/p + 1/q`۔\n4. **کرنٹ الیکٹریسٹی:** اوہم کا قانون (`V = IR`)، سیریز اور متوازی سرکٹس، اور پاور `P = VI`۔\n5. **ایٹمی اور نیوکلیئر فزکس:** تابکاری (`α, β, γ`)، نصف عمر، فشن اور فیوژن۔",
    ),
    "chemistry": (
        "### Class 9 & 10 Chemistry — Key Syllabus Summary 🧪\n\n1. **Chemical Equilibrium:** Reversible reactions & Law of Mass Action (`Kc`).\n2. **Acids, Bases & Salts:** Arrhenius, Brønsted-Lowry, Lewis theories & pH scale (0–14).\n3. **Organic Chemistry:** Alkanes (`CₙH₂ₙ₊₂`), Alkenes (`CₙH₂ₙ`), Alkynes (`CₙH₂ₙ₋₂`).\n4. **Biochemistry:** Carbohydrates, proteins, lipids, DNA/RNA & vitamins.\n5. **Environmental Chemistry:** Acid rain, greenhouse effect & water hardness.",
        "### Chemistry — Mukhtasar Summary 🧪\n\n1. **Chemical Equilibrium:** Reversible reactions aur Law of Mass Action (`Kc`).\n2. **Acids, Bases & Salts:** pH scale (0–14) aur neutralization.\n3. **Organic Chemistry:** Alkanes (`CₙH₂ₙ₊₂`), Alkenes (`CₙH₂ₙ`), Alkynes (`CₙH₂ₙ₋₂`).\n4. **Biochemistry:** Carbohydrates, proteins, lipids, DNA aur vitamins.\n5. **Environmental Chemistry:** Acid rain, greenhouse effect aur hard water.",
        "### کیمسٹری — مختصر نصابی خلاصہ 🧪\n\n1. **کیمیائی توازن (Chemical Equilibrium):** دو طرفہ تعاملات اور قانونِ کمیتِ عمل (`Kc`)۔\n2. **تیزاب، اساس اور نمکیات:** آرہینیس اور برونسٹڈ-لوری نظریات، pH اسکیل (0 تا 14) اور تعدیل۔\n3. **نامیاتی کیمیا (Organic Chemistry):** الکینز (`CₙH₂ₙ₊₂`)، الکینز (`CₙH₂ₙ`) اور الکائنز (`CₙH₂ₙ₋₂`)۔\n4. **حیاتیاتی کیمیا (Biochemistry):** کاربوہائیڈریٹس، پروٹینز، لپڈز، وٹامنز اور DNA۔\n5. **ماحولیاتی کیمیا:** تیزابی بارش، گرین ہاؤس اثر اور پانی کا سخت پن دور کرنے کے طریقے۔",
    ),
    "mathematics": (
        "### Class 9 & 10 Mathematics — Key Syllabus Summary 📐\n\n1. **Quadratic Equations:** `ax² + bx + c = 0`, Factorization & Quadratic Formula.\n2. **Discriminant & Roots:** `Δ = b² - 4ac`, sum `-b/a`, product `c/a`.\n3. **Matrices & Variations:** 2×2 determinant `ad - bc`, direct/inverse variation.\n4. **Sets & Functions:** Union, Intersection, De Morgan's Laws.\n5. **Trigonometry & Geometry:** `sin²θ + cos²θ = 1`, Pythagoras `c² = a² + b²`.",
        "### Mathematics — Mukhtasar Summary 📐\n\n1. **Quadratic Equations:** `ax² + bx + c = 0`, Factorization aur Quadratic Formula.\n2. **Discriminant:** `Δ = b² - 4ac`, sum `-b/a`, product `c/a`.\n3. **Matrices:** 2×2 determinant `ad - bc`.\n4. **Sets & Functions:** Union, Intersection aur De Morgan's Laws.\n5. **Trigonometry:** `sin²θ + cos²θ = 1` aur Pythagoras `c² = a² + b²`.",
        "### ریاضی — مختصر نصابی خلاصہ 📐\n\n1. **دو درجی مساوات:** `ax² + bx + c = 0` کو تجزی، تکمیلِ مربع اور دو درجی کلیے سے حل کرنا۔\n2. **فرق کنندہ اور روٹس:** `Δ = b² - 4ac`، روٹس کا مجموعہ `-b/a` اور حاصلِ ضرب `c/a`۔\n3. **قالب اور تغیرات:** 2×2 قالب کا مقطع `|A| = ad - bc` اور راست/معکوس تغیر۔\n4. **سیٹس اور تفاعل:** تقاطع، اتحاد اور ڈی مورگن کے قوانین۔\n5. **تکونیات اور جیومیٹری:** `sin²θ + cos²θ = 1` اور مسئلہ فیثاغورث `c² = a² + b²`۔",
    ),
    "computer": (
        "### Computer Science (C Language) — Summary 💻\n\n1. **Basics:** Compiler, `stdio.h`, `main()`, variables (`int`, `float`, `char`).\n2. **I/O:** `printf()` and `scanf()` with format specifiers (`%d`, `%f`, `%c`).\n3. **Conditions:** `if`, `if-else`, `switch`.\n4. **Loops & Arrays:** `for`, `while`, `do-while`, 0-indexed arrays.\n5. **Functions:** Reusable modular code blocks.",
        "### Computer Science — Mukhtasar Summary 💻\n\n1. **Basics:** Compiler, `stdio.h`, `main()`, variables (`int`, `float`, `char`).\n2. **I/O:** `printf()` aur `scanf()` functions.\n3. **Logic:** `if`, `if-else`, aur `switch` statements.\n4. **Loops & Arrays:** `for`, `while`, `do-while` aur 0-index arrays.\n5. **Functions:** Reusable code blocks.",
        "### کمپیوٹر سائنس (C لینگویج) — مختصر خلاصہ 💻\n\n1. **بنیادی باتیں:** کمپائلر، `stdio.h`، `main()` اور ویری ایبلز (`int`, `float`, `char`)۔\n2. **ان پٹ اور آؤٹ پٹ:** سکرین پر دکھانے کے لیے `printf()` اور ان پٹ کے لیے `scanf()`۔\n3. **شرطیہ بیانات:** فیصلے کرنے کے لیے `if`، `if-else` اور `switch`۔\n4. **لوپس اور ارے:** تکرار کے لیے `for`, `while`, `do-while` اور ارے (انڈیکس 0 سے شروع)۔\n5. **فنکشنز:** کوڈ کو چھوٹے اور دوبارہ قابلِ استعمال حصوں میں تقسیم کرنا۔",
    ),
    "quran": (
        "### Tarjuma-tul-Quran — Key Summary 📖\n\n1. **Makki Surahs:** Focus on *Tauheed* (Oneness of Allah), Prophethood, and the Day of Judgment (e.g., Surah Al-An'am, Al-A'raf, Yunus, Luqman).\n2. **Moral Teachings:** Respect for parents, honesty, patience, avoiding *Shirk* and arrogance.\n3. **Stories of Prophets:** Lessons of perseverance from Prophet Nuh, Ibrahim, Musa, and Yunus (AS).\n4. **Exam Prep:** Focus on word meanings (*Alfaz-Maani*), short notes on Surahs, and key verse translations.",
        "### Tarjuma-tul-Quran — Mukhtasar Summary 📖\n\n1. **Makki Suratein:** Tauheed, Risalat aur Akhirat par zor (jaise Surah Al-An'am, Yunus, Luqman).\n2. **Akhlaqi Taleemat:** Walidain ki khidmat, sachai, sabr aur shirk se bachna.\n3. **Anbiya ke Qissay:** Hazrat Nuh, Ibrahim, Musa aur Yunus (AS) ke sabaq-amoz waqiat.\n4. **Imtihan ki Tayyari:** Alfaz-maani, Suraton ka taaruf aur aham ayaat ka tarjuma zaroor yaad karein.",
        "### ترجمۃ القرآن — مختصر نصابی خلاصہ 📖\n\n1. **مکی سورتوں کے مرکزی مضامین:** توحید، رسالت اور آخرت کے دلائل (مثلاً سورۃ الانعام، الاعراف، یونس، ہود اور لقمان)۔\n2. **اخلاقی و معاشرتی ہدایات:** شرک سے اجتناب، والدین کے ساتھ حسنِ سلوک، سچائی، صبر اور عاجزی۔\n3. **انبیاء کرامؑ کے قصص:** حضرت نوحؑ، ابراہیمؑ، موسیٰؑ اور یونسؑ کی دعوت اور استقامت کے سبق آموز واقعات۔\n4. **امتحانی تیاری:** مشکل الفاظ کے معانی، سورتوں کا مختصر تعارف اور منتخب آیات کا بامحاورہ ترجمہ ضرور دہرائیں۔",
    ),
    "islamiat": (
        "### Islamiat — Key Summary 🕌\n\n1. **Quran & Hadith:** Revelation, compilation, and practical guidance from selected Ahadith.\n2. **Seerat-un-Nabi (SAW):** Battles of Badr (2 AH), Uhud (3 AH), Treaty of Hudaibiyah (6 AH), Conquest of Makkah (8 AH).\n3. **Pillars & Ethics:** Salah, Zakat, Sawm, Hajj, honesty, tolerance, and rights of neighbors.",
        "### Islamiat — Mukhtasar Summary 🕌\n\n1. **Quran o Hadith:** Hifazat-e-Quran aur muntakhib Ahadith par amal.\n2. **Seerat-un-Nabi (SAW):** Ghazwa-e-Badr (2 Hijri), Uhud (3 Hijri), Sulh-e-Hudaibiyah (6 Hijri).\n3. **Arkan-e-Islam aur Akhlaq:** Namaz, Roza, Zakat, Hajj aur husn-e-sulook.",
        "### اسلامیات — مختصر نصابی خلاصہ 🕌\n\n1. **قرآن و حدیث:** حفاظتِ قرآن، منتخب آیات اور احادیثِ مبارکہ کی عملی تعلیمات۔\n2. **سیرتِ طیبہ ﷺ:** غزوہ بدر (2 ہجری)، غزوہ احد (3 ہجری)، صلح حدیبیہ (6 ہجری) اور فتح مکہ (8 ہجری)۔\n3. **عبادات و اخلاقیات:** نماز، روزہ، زکوٰۃ، حج، عدل و انصاف، رواداری اور حقوق العباد۔",
    ),
    "pakistan": (
        "### Pakistan Studies — Key Summary 🇵🇰\n\n1. **Ideology & 1940–47:** Two-Nation Theory, Lahore Resolution (1940), Independence (14 Aug 1947).\n2. **Constitutional History:** 1956, 1962, and 1973 Constitution (federal parliamentary system).\n3. **Geography & Economy:** Rivers, dams (Tarbela, Mangla), CPEC, agriculture & foreign policy.",
        "### Pakistan Studies — Mukhtasar Summary 🇵🇰\n\n1. **Nazriya-e-Pakistan:** Do-Qaumi Nazriya, Qarardad-e-Lahore (1940), Azaadi (1947).\n2. **Aaeeni Tareekh:** 1956, 1962 aur 1973 ka Aaeen.\n3. **Jughrafiya o Maeeshat:** Darya, dams (Tarbela, Mangla), ziraat aur kharja policy.",
        "### مطالعہ پاکستان — مختصر نصابی خلاصہ 🇵🇰\n\n1. **نظریہ پاکستان و تحریکِ آزادی:** دو قومی نظریہ، قراردادِ لاہور (1940) اور قیامِ پاکستان (14 اگست 1947)۔\n2. **آئینی ارتقا:** 1956، 1962 اور 1973 کا متفقہ آئین (وفاقی پارلیمانی نظام)۔\n3. **جغرافیہ اور معیشت:** دریا، ڈیمز (تربیلا، منگلا)، زراعت، صنعت اور پاکستان کی خارجہ پالیسی۔",
    ),
    "urdu": (
        "### Urdu — Key Summary ✒️\n\n1. **Prose (Nasr):** Summaries (*Khulasa*), author introductions, and context-based explanations (*Siyaq-o-Sabaq*).\n2. **Poetry (Nazm & Ghazal):** Central idea (*Markazi Khayal*), Matla, Maqta, Tashbeeh, Talmeeh, and Isteara.\n3. **Grammar & Essays:** Idioms (*Muhawarat*), letters, applications, and structured essays.",
        "### Urdu — Mukhtasar Summary ✒️\n\n1. **Nasr:** Sabaq ka khulasa, musannif ka taaruf aur siyaq-o-sabaq.\n2. **Shairi (Nazm o Ghazal):** Markazi khayal, Matla, Maqta, Tashbeeh, Talmeeh aur Isteara.\n3. **Grammar aur Mazmoon:** Muhawarat, khatoot, darkhwastein aur mazameen.",
        "### اردو — مختصر نصابی خلاصہ ✒️\n\n1. **حصہ نثر:** اسباق کے خلاصے، مصنفین کا تعارف اور سیاق و سباق کے ساتھ اقتباسات کی تشریح۔\n2. **حصہ نظم و غزل:** مرکزی خیال، اشعار کی تشریح، مطلع، مقطع، تشبیہ، استعارہ اور تلمیح۔\n3. **قواعد و انشاء:** محاورات کا جملوں میں استعمال، خطوط، درخواستیں اور معیاری مضامین۔",
    ),
    "english": (
        "### English — Key Summary 📘\n\n1. **Translation & Comprehension:** Accurate Urdu-to-English & English-to-Urdu paragraph translation.\n2. **Grammar:** Tenses, Active/Passive Voice, Direct/Indirect Narration, Parts of Speech.\n3. **Composition:** Essays, summaries of poems, letters, and pair of words.",
        "### English — Mukhtasar Summary 📘\n\n1. **Translation:** Urdu se English aur English se Urdu tarjuma.\n2. **Grammar:** Tenses, Active/Passive Voice, Direct/Indirect aur Parts of Speech.\n3. **Writing:** Essays, poem summaries, letters aur pair of words.",
        "### انگلش (English) — مختصر نصابی خلاصہ 📘\n\n1. **ترجمہ اور تفہیم:** انگریزی پیراگراف کا اردو ترجمہ اور سوالات کے جوابات۔\n2. **گرامر:** Tenses، Active/Passive Voice، Direct/Indirect اور Parts of Speech۔\n3. **انشاء پردازی:** مضامین (Essays)، نظموں کے خلاصے، خطوط اور الفاظ کے جوڑے (Pair of Words)۔",
    ),
}


def _fetch_wiki_extract(client: httpx.Client, wiki_lang: str, query: str) -> tuple[str, str] | None:
    search_url = (
        f"https://{wiki_lang}.wikipedia.org/w/api.php"
        f"?action=opensearch&search={quote(query)}&limit=1&namespace=0&format=json"
    )
    sr = client.get(search_url)
    if sr.status_code != 200:
        return None
    data = sr.json()
    titles = data[1] if isinstance(data, list) and len(data) > 1 else []
    if not titles:
        return None
    title = str(titles[0])
    sum_r = client.get(
        f"https://{wiki_lang}.wikipedia.org/api/rest_v1/page/summary/{quote(title.replace(' ', '_'))}"
    )
    if sum_r.status_code != 200:
        return None
    extract = (sum_r.json().get("extract") or "").strip()
    if len(extract) >= 30:
        return title, extract
    return None


def _lookup_wikipedia_summary(
    question: str, lang: PreferredLanguage
) -> tuple[str, str, str] | None:
    """Fast, safe, language-aware Wikipedia lookup (returns title, extract, wiki_lang).

    Skipped during pytest so offline unit tests stay deterministic.
    """
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return None
    cleaned = re.sub(
        r"^(what is|what are|who is|who was|define|explain|tell me about|about|meaning of|"
        r"kya hai|kya hota hai|samjha do|batao|کیا ہے|کیا ہوتا ہے|سمجھائیں|بتائیں)\s+",
        "",
        question.strip(),
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"[?!؟۔]+$", "", cleaned).strip()
    if len(cleaned) < 2 or len(cleaned) > 90:
        return None
    try:
        with httpx.Client(timeout=3.0, headers={"User-Agent": "SmartStudyAI/1.0"}) as client:
            if lang == PreferredLanguage.URDU:
                # 1. Direct Urdu Wikipedia lookup
                ur_res = _fetch_wiki_extract(client, "ur", cleaned)
                if ur_res:
                    return ur_res[0], ur_res[1], "ur"
                # 2. If student typed an English term while in Urdu mode, bridge via EN -> UR langlinks!
                en_search = client.get(
                    "https://en.wikipedia.org/w/api.php"
                    f"?action=opensearch&search={quote(cleaned)}&limit=1&namespace=0&format=json"
                )
                if en_search.status_code == 200:
                    en_titles = en_search.json()[1] if len(en_search.json()) > 1 else []
                    if en_titles:
                        en_title = str(en_titles[0])
                        ll_r = client.get(
                            "https://en.wikipedia.org/w/api.php"
                            f"?action=query&titles={quote(en_title)}&prop=langlinks&lllang=ur&format=json"
                        )
                        if ll_r.status_code == 200:
                            pages = (ll_r.json().get("query") or {}).get("pages") or {}
                            for p in pages.values():
                                lls = p.get("langlinks") or []
                                if lls:
                                    ur_title = str(lls[0].get("*") or lls[0].get("title") or "")
                                    if ur_title:
                                        ur_bridged = _fetch_wiki_extract(client, "ur", ur_title)
                                        if ur_bridged:
                                            return ur_bridged[0], ur_bridged[1], "ur"
                return None

            en_res = _fetch_wiki_extract(client, "en", cleaned)
            if en_res:
                return en_res[0], en_res[1], "en"
    except Exception:
        return None
    return None


def build_general_tutor_answer(
    *,
    question: str,
    lang: PreferredLanguage,
    subject_name: str | None,
    chapter_title: str | None,
) -> str:
    """Intelligent trilingual (English / Roman Urdu / Urdu) chatbot responder for Zuno AI."""
    # 1. Try math / equation / physics numerical solver first
    math_ans = try_solve_general_math(question, lang)
    if math_ans:
        footer = _pick_lang(
            lang,
            en="*(Solved by Zuno AI — ask if you want another practice example!)*",
            roman="*(Zuno AI ne step-by-step hal kiya — mazeed example ke liye poochein!)*",
            urdu="*(زونو AI کی طرف سے مرحلہ وار حل — مزید مثال یا مشق کے لیے پوچھیں!)*",
        )
        return f"{math_ans}\n\n{footer}"

    # 2. Match comprehensive trilingual knowledge base & general chatbot topics
    q_lower = question.lower()
    for keywords, en_ans, roman_ans, urdu_ans in GENERAL_KB:
        if any(kw in q_lower for kw in keywords):
            return _pick_lang(lang, en=en_ans, roman=roman_ans, urdu=urdu_ans)

    # 3. Check if student asked for a chapter/subject summary, revision, or key points
    summary_triggers = (
        "summary",
        "khulasa",
        "mukhtasar",
        "important",
        "key points",
        "revision",
        "chapter",
        "samjha",
        "samjhao",
        "overview",
        "notes",
        "اہم",
        "خلاصہ",
        "باب",
        "مختصر",
        "سمجھائیں",
        "دہرائی",
    )
    if any(t in q_lower for t in summary_triggers) and subject_name:
        s_lower = subject_name.lower()
        for key, (en_sum, roman_sum, urdu_sum) in SUBJECT_SUMMARIES.items():
            if key in s_lower:
                return _pick_lang(lang, en=en_sum, roman=roman_sum, urdu=urdu_sum)

    # 4. Live general-knowledge Wikipedia lookup (Urdu Wikipedia for Urdu mode, English for EN/Roman)
    wiki = _lookup_wikipedia_summary(question, lang)
    if wiki:
        title, extract, wiki_lang = wiki
        if lang == PreferredLanguage.URDU and wiki_lang == "ur":
            return (
                f"### {title}\n\n"
                f"{extract}\n\n"
                "💡 **زونو کا مشورہ:** اگر آپ اس موضوع کو مزید آسان الفاظ میں یا مثال کے ساتھ سمجھنا چاہتے ہیں تو ضرور پوچھیں!\n\n"
                "*(عمومی علمی معلومات — زونو AI چیٹ بوٹ)*"
            )
        if lang == PreferredLanguage.ROMAN_URDU:
            return (
                f"### {title} — Zuno AI Explanation\n\n"
                f"{extract}\n\n"
                "**Tip:** Agar aap is topic ko mazeed aasaan Roman Urdu mein ya example ke saath samajhna chahte hain to mujhse poochein!\n\n"
                "*(General AI Knowledge — Zuno AI)*"
            )
        return (
            f"### {title}\n\n"
            f"{extract}\n\n"
            "*(Note: I could not find enough relevant information in the available approved textbooks, "
            "so this explanation is provided from Zuno AI general knowledge — ask for an example, key points, or a quick quiz!)*"
        )

    # 5. Friendly, natural conversational AI chatbot response in the EXACT selected language
    topic_label = question.strip().rstrip("?!؟۔")
    scope = chapter_title or subject_name or "کلاس 9 اور 10 کی پڑھائی"
    scope_en = chapter_title or subject_name or "Class 9 & 10 Studies"
    return _pick_lang(
        lang,
        en=(
            f"### Zuno AI — Let's explore \"{topic_label}\"\n\n"
            f"Great question! I could not find enough relevant information for **{topic_label}** in your indexed **{scope_en}** textbook yet, "
            "but I can help you right away like your personal study chatbot:\n\n"
            "1. **Ask with a specific keyword:** e.g. *\"Explain photosynthesis\"*, *\"What is gravity?\"*, *\"Tell me about the Solar System\"*, or *\"Explain Battle of Badr\"*.\n"
            "2. **Math or Physics Problem:** Send the exact equation or numbers (like `x^2 - 5x + 6 = 0` or `m = 5 kg, a = 2 m/s^2`) and I'll solve every step.\n"
            "3. **Chapter Revision:** Ask *\"Summarize this subject\"* or *\"Give me board exam study tips\"*!"
        ),
        roman=(
            f"### Zuno AI — Aaiye \"{topic_label}\" ko samajhte hain\n\n"
            f"Bohat acha sawal hai! **{topic_label}** abhi indexed **{scope_en}** textbook mein seedha nahi mila, lekin main aapki foran madad kar sakta hoon:\n\n"
            "1. **Wazeh sawal poochein:** jaise *\"Gravity kya hai?\"*, *\"Photosynthesis samjhao\"*, *\"Solar System kya hai?\"*, ya *\"Ghazwa-e-Badr ke baray mein batao\"*.\n"
            "2. **Math ya Physics Numerical:** Equation ya numbers bhejein (jaise `2x + 5 = 15` ya `x^2 - 5x + 6 = 0`), main step-by-step hal kar doonga.\n"
            "3. **Summary ya Tips:** Poochein *\"Is subject ka khulasa batao\"* ya *\"Board exam ke tips do\"*!"
        ),
        urdu=(
            f"### زونو AI — آئیے \"{topic_label}\" کو سمجھتے ہیں\n\n"
            f"بہت اچھا سوال ہے! **{topic_label}** ابھی آپ کی **{scope}** کی انڈیکس شدہ کتاب میں براہِ راست موجود نہیں ملا، لیکن میں بطور آپ کا ذاتی AI چیٹ بوٹ فوراً آپ کی مدد کر سکتا ہوں:\n\n"
            "1. **موضوع کی وضاحت:** آپ سائنسی، اسلامی، تاریخی یا عمومی معلومات کا کوئی بھی سوال پوچھ سکتے ہیں — مثلاً *\"کششِ ثقل کیا ہے؟\"*، *\"نظامِ شمسی کے بارے میں بتائیں\"*، یا *\"غزوہ بدر کب ہوا؟\"*۔\n"
            "2. **ریاضی اور فزکس کے مسائل:** کوئی بھی مساوات یا عددی سوال لکھیں (جیسے `2x + 5 = 15` یا `x^2 - 5x + 6 = 0`)، میں مرحلہ وار حل کر دوں گا۔\n"
            "3. **باب کا خلاصہ یا امتحانی تیاری:** لکھیں *\"اس مضمون کا مختصر خلاصہ بتائیں\"* یا *\"امتحان کی تیاری کے اصول بتائیں\"*!"
        ),
    )
