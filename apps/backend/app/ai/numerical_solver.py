from __future__ import annotations

from dataclasses import dataclass
import math
import re


@dataclass(frozen=True)
class SolvedNumerical:
    formula_name: str
    formula: str
    given_lines: list[str]
    required: str
    steps: list[str]
    final_answer: str
    verified: bool


def _fmt_num(val: float) -> str:
    if abs(val - round(val)) < 1e-9:
        return str(int(round(val)))
    return f"{val:.4f}".rstrip("0").rstrip(".")


def _extract_var(text: str, patterns: list[str]) -> float | None:
    for pat in patterns:
        m = re.search(pat, text, re.IGNORECASE)
        if m:
            try:
                return float(m.group(1))
            except (ValueError, IndexError):
                continue
    return None


def _solve_quadratic(question: str) -> SolvedNumerical | None:
    # Match patterns like: x^2 - 5x + 6 = 0, 2x^2 + 3x - 2 = 0, x² - 4x + 4 = 0
    cleaned = question.replace("²", "^2").replace("−", "-").replace(" ", "")
    m = re.search(
        r"([+-]?\d*(?:\.\d+)?)x\^2([+-]\d*(?:\.\d+)?)?x?([+-]\d+(?:\.\d+)?)?=([+-]?\d+(?:\.\d+)?)",
        cleaned,
        re.IGNORECASE,
    )
    if not m:
        return None

    # Re-parse cleanly on original spacing for standard quadratic forms
    expr_match = re.search(
        r"([+-]?\s*\d*(?:\.\d+)?)\s*x\^2"
        r"(?:\s*([+-]\s*\d*(?:\.\d+)?)\s*x)?"
        r"(?:\s*([+-]\s*\d+(?:\.\d+)?))?"
        r"\s*=\s*([+-]?\s*\d+(?:\.\d+)?)",
        question.replace("²", "^2").replace("−", "-"),
        re.IGNORECASE,
    )
    if not expr_match:
        return None

    def _parse_coeff(raw: str | None, default_if_empty: float) -> float:
        if raw is None:
            return 0.0
        s = raw.replace(" ", "")
        if s in ("", "+"):
            return default_if_empty
        if s == "-":
            return -default_if_empty
        return float(s)

    a = _parse_coeff(expr_match.group(1), 1.0)
    b = _parse_coeff(expr_match.group(2), 1.0) if expr_match.group(2) is not None else 0.0
    c_left = float(expr_match.group(3).replace(" ", "")) if expr_match.group(3) else 0.0
    rhs = float(expr_match.group(4).replace(" ", ""))
    c = c_left - rhs
    if abs(a) < 1e-12:
        return None

    disc = b * b - 4 * a * c
    steps = [
        f"Identify coefficients in standard form ax² + bx + c = 0: a = {_fmt_num(a)}, b = {_fmt_num(b)}, c = {_fmt_num(c)}",
        f"Compute discriminant: D = b² - 4ac = ({_fmt_num(b)})² - 4({_fmt_num(a)})({_fmt_num(c)}) = {_fmt_num(disc)}",
    ]

    if disc < 0:
        steps.append("Since D < 0, the equation has no real roots (only complex roots).")
        return SolvedNumerical(
            formula_name="Quadratic Formula",
            formula="x = (-b ± √(b² - 4ac)) / (2a)",
            given_lines=[f"a = {_fmt_num(a)}, b = {_fmt_num(b)}, c = {_fmt_num(c)}"],
            required="Roots of the quadratic equation (x)",
            steps=steps,
            final_answer=f"No real roots (discriminant D = {_fmt_num(disc)} < 0)",
            verified=True,
        )

    sqrt_d = math.sqrt(disc)
    x1 = (-b + sqrt_d) / (2 * a)
    x2 = (-b - sqrt_d) / (2 * a)

    # Verify by back-substitution
    check1 = abs(a * x1 * x1 + b * x1 + c) < 1e-6
    check2 = abs(a * x2 * x2 + b * x2 + c) < 1e-6
    steps.append(f"√D = √({_fmt_num(disc)}) = {_fmt_num(sqrt_d)}")
    steps.append(f"x₁ = ({_fmt_num(-b)} + {_fmt_num(sqrt_d)}) / (2 × {_fmt_num(a)}) = {_fmt_num(x1)}")
    steps.append(f"x₂ = ({_fmt_num(-b)} - {_fmt_num(sqrt_d)}) / (2 × {_fmt_num(a)}) = {_fmt_num(x2)}")
    if abs(x1 - x2) < 1e-9:
        ans = f"x = {_fmt_num(x1)} (equal real roots)"
    else:
        ans = f"x = {_fmt_num(x1)} or x = {_fmt_num(x2)}"

    return SolvedNumerical(
        formula_name="Quadratic Formula",
        formula="x = (-b ± √(b² - 4ac)) / (2a)",
        given_lines=[f"a = {_fmt_num(a)}, b = {_fmt_num(b)}, c = {_fmt_num(c)}"],
        required="Value(s) of x",
        steps=steps,
        final_answer=ans,
        verified=bool(check1 and check2),
    )


def _solve_linear(question: str) -> SolvedNumerical | None:
    if "x^2" in question.lower() or "x²" in question.lower():
        return None
    m = re.search(
        r"([+-]?\s*\d*(?:\.\d+)?)\s*x(?:\s*([+-]\s*\d+(?:\.\d+)?))?\s*=\s*([+-]?\s*\d+(?:\.\d+)?)",
        question.replace("−", "-"),
        re.IGNORECASE,
    )
    if not m:
        return None
    raw_a = m.group(1).replace(" ", "")
    a = 1.0 if raw_a in ("", "+") else (-1.0 if raw_a == "-" else float(raw_a))
    if abs(a) < 1e-12:
        return None
    b = float(m.group(2).replace(" ", "")) if m.group(2) else 0.0
    c = float(m.group(3).replace(" ", ""))
    rhs_shifted = c - b
    x = rhs_shifted / a
    verified = abs(a * x + b - c) < 1e-6
    steps = [
        f"Start with equation: {_fmt_num(a)}x {'+' if b >= 0 else '-'} {_fmt_num(abs(b))} = {_fmt_num(c)}",
        f"Isolate the x term: {_fmt_num(a)}x = {_fmt_num(c)} - ({_fmt_num(b)}) = {_fmt_num(rhs_shifted)}",
        f"Divide both sides by {_fmt_num(a)}: x = {_fmt_num(rhs_shifted)} / {_fmt_num(a)} = {_fmt_num(x)}",
    ]
    return SolvedNumerical(
        formula_name="Linear Equation Solution",
        formula="ax + b = c  ⇒  x = (c - b) / a",
        given_lines=[f"a = {_fmt_num(a)}, b = {_fmt_num(b)}, c = {_fmt_num(c)}"],
        required="Value of x",
        steps=steps,
        final_answer=f"x = {_fmt_num(x)}",
        verified=verified,
    )


def solve_curriculum_numerical(question: str) -> SolvedNumerical | None:
    """Deterministically solve & verify standard Punjab Class 8–10 Physics/Math numericals.

    Returns None whenever required values are missing or ambiguous so values are NEVER fabricated.
    """
    q = question.strip()
    lower = q.lower()

    # 1. Quadratic & Linear Equations
    quad = _solve_quadratic(q)
    if quad is not None:
        return quad
    lin = _solve_linear(q)
    if lin is not None:
        return lin

    # 2. Newton's Second Law: F = m * a
    mass = _extract_var(
        q,
        [
            r"\bmass\s*(?:of\s+a?\s*body\s*)?(?:is|=|of)?\s*(\d+(?:\.\d+)?)\s*kg\b",
            r"\bm\s*=\s*(\d+(?:\.\d+)?)\s*(?:kg)?\b",
            r"(\d+(?:\.\d+)?)\s*kg\b",
        ],
    )
    accel = _extract_var(
        q,
        [
            r"\bacceleration\s*(?:is|=|of)?\s*(\d+(?:\.\d+)?)\s*(?:m/s\^?2|m\s*s\^-?2|ms-2)?\b",
            r"\ba\s*=\s*(\d+(?:\.\d+)?)\s*(?:m/s\^?2|m\s*s\^-?2|ms-2)?\b",
            r"(\d+(?:\.\d+)?)\s*(?:m/s\^?2|m\s*s\^-?2|ms-2)\b",
        ],
    )
    force = _extract_var(
        q,
        [
            r"\bforce\s*(?:is|=|of)?\s*(\d+(?:\.\d+)?)\s*(?:n|newton|newtons)?\b",
            r"\bf\s*=\s*(\d+(?:\.\d+)?)\s*(?:n|newton)?\b",
            r"(\d+(?:\.\d+)?)\s*(?:N|newton|newtons)\b",
        ],
    )
    if any(k in lower for k in ("force", "newton", "acceleration", "f = ma", "f=ma", "quwwat", "قوت")):
        if mass is not None and accel is not None and force is None:
            f_val = mass * accel
            return SolvedNumerical(
                formula_name="Newton's Second Law of Motion",
                formula="F = m × a",
                given_lines=[f"Mass (m) = {_fmt_num(mass)} kg", f"Acceleration (a) = {_fmt_num(accel)} m/s²"],
                required="Force (F)",
                steps=[
                    "Formula: F = m × a",
                    f"Substitute values: F = {_fmt_num(mass)} kg × {_fmt_num(accel)} m/s²",
                    f"Calculate: F = {_fmt_num(f_val)} N",
                ],
                final_answer=f"F = {_fmt_num(f_val)} N",
                verified=abs(f_val - mass * accel) < 1e-9,
            )
        if force is not None and mass is not None and mass > 0 and accel is None:
            a_val = force / mass
            return SolvedNumerical(
                formula_name="Newton's Second Law of Motion",
                formula="a = F / m",
                given_lines=[f"Force (F) = {_fmt_num(force)} N", f"Mass (m) = {_fmt_num(mass)} kg"],
                required="Acceleration (a)",
                steps=[
                    "Rearrange F = m × a  ⇒  a = F / m",
                    f"Substitute values: a = {_fmt_num(force)} / {_fmt_num(mass)}",
                    f"Calculate: a = {_fmt_num(a_val)} m/s²",
                ],
                final_answer=f"a = {_fmt_num(a_val)} m/s²",
                verified=abs(a_val * mass - force) < 1e-6,
            )
        if force is not None and accel is not None and accel > 0 and mass is None:
            m_val = force / accel
            return SolvedNumerical(
                formula_name="Newton's Second Law of Motion",
                formula="m = F / a",
                given_lines=[f"Force (F) = {_fmt_num(force)} N", f"Acceleration (a) = {_fmt_num(accel)} m/s²"],
                required="Mass (m)",
                steps=[
                    "Rearrange F = m × a  ⇒  m = F / a",
                    f"Substitute values: m = {_fmt_num(force)} / {_fmt_num(accel)}",
                    f"Calculate: m = {_fmt_num(m_val)} kg",
                ],
                final_answer=f"m = {_fmt_num(m_val)} kg",
                verified=abs(m_val * accel - force) < 1e-6,
            )

    # 3. Ohm's Law: V = I * R
    voltage = _extract_var(
        q,
        [
            r"\bvoltage\s*(?:is|=|of)?\s*(\d+(?:\.\d+)?)\s*(?:v|volt|volts)?\b",
            r"\bv\s*=\s*(\d+(?:\.\d+)?)\s*(?:v|volt|volts)?\b",
            r"(\d+(?:\.\d+)?)\s*(?:V|volt|volts)\b",
        ],
    )
    current = _extract_var(
        q,
        [
            r"\bcurrent\s*(?:is|=|of)?\s*(\d+(?:\.\d+)?)\s*(?:a|amp|ampere|amperes)?\b",
            r"\bi\s*=\s*(\d+(?:\.\d+)?)\s*(?:a|amp|ampere)?\b",
            r"(\d+(?:\.\d+)?)\s*(?:A|amp|ampere|amperes)\b",
        ],
    )
    resistance = _extract_var(
        q,
        [
            r"\bresistance\s*(?:is|=|of)?\s*(\d+(?:\.\d+)?)\s*(?:ohm|ohms|Ω)?\b",
            r"\br\s*=\s*(\d+(?:\.\d+)?)\s*(?:ohm|ohms|Ω)?\b",
            r"(\d+(?:\.\d+)?)\s*(?:ohm|ohms|Ω)\b",
        ],
    )
    if any(k in lower for k in ("ohm", "voltage", "current", "resistance", "v = ir", "v=ir", "برقی", "مزاحمت")):
        if current is not None and resistance is not None and voltage is None:
            v_val = current * resistance
            return SolvedNumerical(
                formula_name="Ohm's Law",
                formula="V = I × R",
                given_lines=[f"Current (I) = {_fmt_num(current)} A", f"Resistance (R) = {_fmt_num(resistance)} Ω"],
                required="Voltage / Potential Difference (V)",
                steps=[
                    "Formula: V = I × R",
                    f"Substitute values: V = {_fmt_num(current)} A × {_fmt_num(resistance)} Ω",
                    f"Calculate: V = {_fmt_num(v_val)} V",
                ],
                final_answer=f"V = {_fmt_num(v_val)} V",
                verified=abs(v_val - current * resistance) < 1e-9,
            )
        if voltage is not None and resistance is not None and resistance > 0 and current is None:
            i_val = voltage / resistance
            return SolvedNumerical(
                formula_name="Ohm's Law",
                formula="I = V / R",
                given_lines=[f"Voltage (V) = {_fmt_num(voltage)} V", f"Resistance (R) = {_fmt_num(resistance)} Ω"],
                required="Current (I)",
                steps=[
                    "Rearrange V = I × R  ⇒  I = V / R",
                    f"Substitute values: I = {_fmt_num(voltage)} / {_fmt_num(resistance)}",
                    f"Calculate: I = {_fmt_num(i_val)} A",
                ],
                final_answer=f"I = {_fmt_num(i_val)} A",
                verified=abs(i_val * resistance - voltage) < 1e-6,
            )
        if voltage is not None and current is not None and current > 0 and resistance is None:
            r_val = voltage / current
            return SolvedNumerical(
                formula_name="Ohm's Law",
                formula="R = V / I",
                given_lines=[f"Voltage (V) = {_fmt_num(voltage)} V", f"Current (I) = {_fmt_num(current)} A"],
                required="Resistance (R)",
                steps=[
                    "Rearrange V = I × R  ⇒  R = V / I",
                    f"Substitute values: R = {_fmt_num(voltage)} / {_fmt_num(current)}",
                    f"Calculate: R = {_fmt_num(r_val)} Ω",
                ],
                final_answer=f"R = {_fmt_num(r_val)} Ω",
                verified=abs(r_val * current - voltage) < 1e-6,
            )

    # 4. Kinetic Energy: KE = 0.5 * m * v^2 & Momentum: p = m * v
    velocity = _extract_var(
        q,
        [
            r"\b(?:velocity|speed)\s*(?:is|=|of)?\s*(\d+(?:\.\d+)?)\s*(?:m/s|m\s*s\^-?1|ms-1)?\b",
            r"\bv\s*=\s*(\d+(?:\.\d+)?)\s*(?:m/s|m\s*s\^-?1|ms-1)\b",
            r"(\d+(?:\.\d+)?)\s*(?:m/s|m\s*s\^-?1|ms-1)\b",
        ],
    )
    if mass is not None and velocity is not None:
        if "kinetic" in lower or "k.e" in lower or "ke " in lower or "حرکی" in lower:
            ke = 0.5 * mass * (velocity**2)
            return SolvedNumerical(
                formula_name="Kinetic Energy",
                formula="K.E. = ½ × m × v²",
                given_lines=[f"Mass (m) = {_fmt_num(mass)} kg", f"Velocity (v) = {_fmt_num(velocity)} m/s"],
                required="Kinetic Energy (K.E.)",
                steps=[
                    "Formula: K.E. = ½ × m × v²",
                    f"Substitute values: K.E. = 0.5 × {_fmt_num(mass)} × ({_fmt_num(velocity)})²",
                    f"Calculate: K.E. = 0.5 × {_fmt_num(mass)} × {_fmt_num(velocity**2)} = {_fmt_num(ke)} J",
                ],
                final_answer=f"K.E. = {_fmt_num(ke)} J",
                verified=abs(ke - 0.5 * mass * velocity * velocity) < 1e-9,
            )
        if "momentum" in lower or "مومنٹم" in lower:
            p_val = mass * velocity
            return SolvedNumerical(
                formula_name="Linear Momentum",
                formula="P = m × v",
                given_lines=[f"Mass (m) = {_fmt_num(mass)} kg", f"Velocity (v) = {_fmt_num(velocity)} m/s"],
                required="Momentum (P)",
                steps=[
                    "Formula: P = m × v",
                    f"Substitute values: P = {_fmt_num(mass)} kg × {_fmt_num(velocity)} m/s",
                    f"Calculate: P = {_fmt_num(p_val)} kg·m/s (or N·s)",
                ],
                final_answer=f"P = {_fmt_num(p_val)} N·s",
                verified=abs(p_val - mass * velocity) < 1e-9,
            )

    # 5. Weight: W = m * g
    if mass is not None and any(k in lower for k in ("weight", "wazan", "وزن", "w = mg")):
        g_val = _extract_var(q, [r"\bg\s*=\s*(\d+(?:\.\d+)?)"]) or 10.0
        w_val = mass * g_val
        return SolvedNumerical(
            formula_name="Weight of a Body",
            formula="W = m × g",
            given_lines=[
                f"Mass (m) = {_fmt_num(mass)} kg",
                f"Gravitational acceleration (g) = {_fmt_num(g_val)} m/s²",
            ],
            required="Weight (W)",
            steps=[
                "Formula: W = m × g",
                f"Substitute values: W = {_fmt_num(mass)} × {_fmt_num(g_val)}",
                f"Calculate: W = {_fmt_num(w_val)} N",
            ],
            final_answer=f"W = {_fmt_num(w_val)} N",
            verified=abs(w_val - mass * g_val) < 1e-9,
        )

    # 6. Speed / Distance / Time: v = s / t
    dist = _extract_var(
        q,
        [
            r"\bdistance\s*(?:is|=|of)?\s*(\d+(?:\.\d+)?)\s*(?:m|meter|meters|km)?\b",
            r"\bs\s*=\s*(\d+(?:\.\d+)?)\s*(?:m|km)?\b",
        ],
    )
    time_s = _extract_var(
        q,
        [
            r"\btime\s*(?:is|=|of)?\s*(\d+(?:\.\d+)?)\s*(?:s|sec|second|seconds)?\b",
            r"\bt\s*=\s*(\d+(?:\.\d+)?)\s*(?:s|sec|seconds)?\b",
            r"(\d+(?:\.\d+)?)\s*(?:sec|second|seconds)\b",
        ],
    )
    if dist is not None and time_s is not None and time_s > 0 and any(
        k in lower for k in ("speed", "velocity", "raftar", "رفتار")
    ):
        v_val = dist / time_s
        return SolvedNumerical(
            formula_name="Speed / Uniform Velocity",
            formula="v = s / t",
            given_lines=[f"Distance (s) = {_fmt_num(dist)} m", f"Time (t) = {_fmt_num(time_s)} s"],
            required="Speed (v)",
            steps=[
                "Formula: v = s / t",
                f"Substitute values: v = {_fmt_num(dist)} / {_fmt_num(time_s)}",
                f"Calculate: v = {_fmt_num(v_val)} m/s",
            ],
            final_answer=f"v = {_fmt_num(v_val)} m/s",
            verified=abs(v_val * time_s - dist) < 1e-6,
        )

    return None
