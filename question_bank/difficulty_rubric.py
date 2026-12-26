"""OJAS ONE scientific difficulty classifier (rubric v1).

Difficulty here means how long an average, adequately prepared student needs
to read, recall, reason, calculate, eliminate options and answer, under exam
conditions. It does not mean how deep the concept is. The estimate is built
from the question itself: the stem, the options, the worked hint (the number of
solution steps), the question format and any graph or diagram.

The rubric's provisional bands (Easy up to 45 s, Hard above 120 s) are
calibrated to exam speed, as its step 5 asks. NEET and KCET give about 60 s a
question, so Biology, Chemistry and Physics are Easy up to 40 s and Hard above
80 s. JEE Main Mathematics allows more working: Easy up to 50 s, Hard above
110 s. (Measured on the 440,206 OJAS Originals questions in December 2026,
the strict 120 s line left only 46 Hard Biology questions.)

Per the rubric, a question is never made Hard only because it is long, has
large numbers or looks complicated: reading time is counted as reading time,
and routine arithmetic is counted per real step of the hint. A question that is
incomplete (no stem, missing or repeated options) is flagged, not classified.
"""
import re

VERSION = 1
LEVELS = ("easy", "moderate", "hard")
# (easy up to, moderate up to) in seconds, per subject.
BANDS = {
    "biology": (40, 80),
    "chemistry": (40, 80),
    "physics": (40, 80),
    "mathematics": (50, 110),
}
DEFAULT_BAND = (40, 80)
# Seconds for one real calculation step, per subject.
STEP = {"biology": 9, "chemistry": 12, "physics": 13, "mathematics": 14}

_TAG = re.compile(r"<[^>]+>")
_LATEX_WRAP = re.compile(r"\\[()\[\]]")
_LATEX_CMD = re.compile(r"\\(frac|sqrt|int|sum|lim|log|ln|sin|cos|tan|theta|pi|vec|hat|left|right|cdot|times)")
_NUMBER = re.compile(r"(?<![A-Za-z])[−-]?\d+(?:[.,]\d+)?")
_SCI = re.compile(r"×\s*10|10\s*[⁻\-^]\s*[⁰¹²³⁴⁵⁶⁷⁸⁹\d]|e[−-]\d")
_STATEMENT = re.compile(r"(?:^|\s)(?:\(?(?:[A-Ea-e]|i{1,3}|iv|v|I{1,3}|IV|V)[.)]|\((?:[A-Ea-e]|i{1,3}|iv|v|I{1,3}|IV|V)\)|Statement\s+(?:I{1,3}|IV|\d))\s")
_PAIR = re.compile(r"(?:^|\s)\(?(?:[A-D]|[PQRS]|i{1,3}|iv|[1-4])[.)]\s")
_NEGATIVE = re.compile(r"\b(not|incorrect|except|false|wrong|cannot|never)\b", re.I)
_ORDER = re.compile(r"\b(order|increasing|decreasing|arrange|sequence|ascending|descending)\b|[<>]", re.I)
_COUNT_ALL = re.compile(r"\bhow many\b|\bnumber of (?:correct|incorrect|true|false)", re.I)
_HEAVY_MATH = re.compile(r"∫|∑|Σ|\blim\b|d/dx|dy/dx|\bdet\b|determinant|matrix|\binverse\b|∂|\bintegral\b|derivative|differential equation", re.I)
_CALC_OP = re.compile(r"[=×÷√^⇒∴]|\s[+\-−*/]\s|\bsqrt\b|\\frac|\\sqrt")
_SPLIT = re.compile(r"[;⇒∴]|(?<=\d)\.\s|\.\s+(?=[A-Z])|\bso\b|\bhence\b|\bthen\b|\btherefore\b", re.I)


def split_table(text):
    """Rows like 'P | 5 | 3' are a table: scanned quickly, not read as prose."""
    lines = str(text or "").split("\n")
    rows = [line.count("|") >= 2 for line in lines]
    if sum(rows) < 2:  # |A × B| is a magnitude, not a table
        return str(text or ""), ""
    table = [line for line, row in zip(lines, rows) if row]
    prose = [line for line, row in zip(lines, rows) if not row]
    return "\n".join(prose), " ".join(table)


def clean(text):
    text = _TAG.sub("", str(text or ""))
    text = _LATEX_WRAP.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def words(text):
    return len(text.split()) if text else 0


_HEAVY_STEP = re.compile(r"√|²|³|\^|\\frac|\\sqrt|×\s*10|\blog\b|\bln\b|\bsin\b|\bcos\b|\btan\b|\d/\(")


def calc_steps(hint):
    """Real working steps in the worked hint: pieces that contain a number and an
    operation. A chain a = b = c is one step; roots, powers, logs, trig and
    powers of ten make a step heavy (slower to do by hand)."""
    steps = heavy = 0
    for piece in _SPLIT.split(hint):
        if _NUMBER.search(piece) and _CALC_OP.search(piece):
            steps += 2 if len(re.findall(r"=|⇒", piece)) >= 4 else 1
            heavy += bool(_HEAVY_STEP.search(piece))
    return steps, heavy


def statements(stem):
    found = len(_STATEMENT.findall(" " + stem))
    return max(2, min(found, 6))


def analyse(structured, kind="mcq", visual="", subject=""):
    """Return {seconds, level, confidence, flag, factors} for one question."""
    data = structured if isinstance(structured, dict) else {}
    prose, table = split_table(data.get("stem"))
    stem, table = clean(prose), clean(table.replace("|", " "))
    options = [clean(o) for o in data.get("options") or []]
    hint = clean(data.get("hint"))

    flag = ""
    if words(stem) < 2 and not visual:
        flag = "no-stem"
    elif len(options) != 4 or any(not o for o in options):
        flag = "options-missing"
    elif len({o.casefold() for o in options}) < len(options):
        flag = "options-repeated"
    if flag:
        return {"seconds": None, "level": "", "confidence": "", "flag": flag, "factors": [flag]}

    factors = []
    step_seconds = STEP.get(subject, 12)
    # Read and understand the question, then glance at the options.
    seconds = 6 + words(stem) / 3.2 + sum(words(o) for o in options) / 4.5
    if table:
        seconds += 8 + words(table) / 8
        factors.append("table to read")
    numeric_options = sum(1 for o in options if _NUMBER.search(o) and words(o) <= 4)

    steps, heavy = calc_steps(hint)
    given = len(_NUMBER.findall(stem)) + min(len(_NUMBER.findall(table)), 4)
    calculation = (kind == "numerical" or (steps >= 1 and given >= 2) or numeric_options >= 3 and given >= 1
                   or subject == "mathematics" and steps >= 1)
    if calculation:
        steps = max(steps, 1)
        seconds += steps * step_seconds + heavy * 7 + min(given, 8) * 1.5
        seconds += 2.5 * min(len(_SCI.findall(stem)), 4)
        if any(_LATEX_CMD.search(str(o)) or "√" in o or "/" in o for o in data.get("options") or []):
            seconds += 4
        factors.append(f"{steps} calculation step{'s' * (steps != 1)}")
    else:
        # Concept retrieval and reasoning that the hint spells out in words.
        seconds += 6 + min(words(hint), 60) * 0.25

    if subject == "mathematics" and _HEAVY_MATH.search(stem + " " + " ".join(options)):
        seconds += 15
        factors.append("calculus / matrices")

    if kind == "statement":
        n = statements(stem)
        # With working, the hint steps already hold the calculation time.
        per = 6 if calculation else (8 if subject == "biology" else 10)
        seconds += n * per
        if _COUNT_ALL.search(stem):
            seconds += 0.25 * n * per
            factors.append("every statement must be judged")
        factors.append(f"{n} statements")
    elif kind == "assertion-reason":
        seconds += 22
        factors.append("assertion, reason and their link")
    elif kind == "matching":
        pairs = max(3, min(len(_PAIR.findall(" " + stem)) // 2, 6))
        seconds += pairs * (4 if calculation else 8)
        factors.append(f"{pairs} pairs to match")

    if visual == "graph":
        seconds += 15
        factors.append("graph to interpret")
    elif visual == "diagram":
        seconds += 10
        factors.append("diagram to read")
    if _ORDER.search(stem) and kind == "mcq":
        seconds += 10
        factors.append("ordering")
    if _NEGATIVE.search(stem):
        seconds += 5
        factors.append("negative wording trap")
    if numeric_options >= 3 and calculation:
        values = sorted({float(m.replace("−", "-").replace(",", ".")) for o in options
                         for m in _NUMBER.findall(o)[:1]})
        if len(values) >= 3 and values[-1] and (values[-1] - values[0]) / abs(values[-1]) < 0.35:
            seconds += 6
            factors.append("close numeric options")
    if calculation and steps >= 3:
        # A long chain: planning it, carrying results forward, checking them.
        seconds += (steps - 2) * 14

    seconds = int(round(seconds))
    easy, moderate = BANDS.get(subject, DEFAULT_BAND)
    level = "easy" if seconds <= easy else "moderate" if seconds <= moderate else "hard"
    edge = min(abs(seconds - easy), abs(seconds - moderate))
    confidence = "high" if edge >= 15 else "medium" if edge >= 6 else "low"
    if visual and confidence == "high":
        confidence = "medium"  # the figure itself is not read here
    return {"seconds": seconds, "level": level, "confidence": confidence, "flag": "", "factors": factors}
