"""Question formats: one place that classifies, filters and counts them.

Faculty choose from six sections:
    Standard MCQs · Numericals · Assertion–reason · Statement questions ·
    Match the following · Diagrams & graphs

Storage is unchanged: ``question_kind`` holds the text format and
``question_visual`` records a question-side figure ("diagram" or "graph").
Diagrams and graphs are one section for faculty. A question with a figure
belongs to that section whatever its text format, exactly as before.
"""
import re

from django.db.models import Q

QUESTION_TYPES = (
    ("mcq", "Standard MCQs"),
    ("numerical", "Numericals"),
    ("assertion-reason", "Assertion–reason"),
    ("statement", "Statement questions"),
    ("matching", "Match the following"),
    ("diagram", "Diagrams & graphs"),
)
TYPE_KEYS = tuple(key for key, _ in QUESTION_TYPES)
VISUALS = ("diagram", "graph")
# Installed apps from before this release still send "graph". It keeps its
# old meaning (graph figures only) so their filters and quotas still work.
LEGACY_TYPES = ("graph",)
ACCEPTED_TYPES = TYPE_KEYS + LEGACY_TYPES
# Numericals are a Physics, Chemistry and Biology section. In Mathematics
# nearly every question is a calculation, so Mathematics stays "mcq".
NUMERICAL_SUBJECTS = ("physics", "chemistry", "biology")

ASSERTION = re.compile(r"(?im)^\s*(?:Assertion(?:\s*\(A\))?|\(A\))\s*[:–—-]")
REASON = re.compile(r"(?im)^\s*(?:Reason(?:\s*\(R\))?|\(R\))\s*[:–—-]")
MATCHING = re.compile(r"\bmatch(?:ing)?\b|\blist\s*[-–—]?\s*(?:II|2)\b", re.I)
STATEMENT = re.compile(r"\bstatements?\b|\bstatements?\s*[-–—]?\s*(?:I|1)\b", re.I)
GRAPH = re.compile(r"\b(?:graphs?|plots?|curves?)\b", re.I)

# --- numerical answers -------------------------------------------------------
_LATEX = (
    (re.compile(r"\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}"), r"(\1)/(\2)"),
    (re.compile(r"\\sqrt\s*(?:\[[^\]]*\])?\s*\{([^{}]*)\}"), r"√(\1)"),
    (re.compile(r"\\(?:text|mathrm|mathbf|rm|operatorname)\s*\{([^{}]*)\}"), r" \1 "),
    (re.compile(r"\\(?:times|cdot)"), "×"),
    (re.compile(r"\\pi(?![A-Za-z])"), "π"),
    (re.compile(r"\\(?:circ|degree)(?![A-Za-z])"), "°"),
    (re.compile(r"\\mu(?![A-Za-z])"), "μ"),
    (re.compile(r"\\Omega(?![A-Za-z])"), "Ω"),
    (re.compile(r"\\infty(?![A-Za-z])"), "∞"),
    (re.compile(r"\\(?:approx|sim|simeq)(?![A-Za-z])"), "≈"),
    (re.compile(r"\\%"), "%"),
    (re.compile(r"\\(?:left|right|quad|qquad)(?![A-Za-z])|\\[,;:! ]"), " "),
)
_SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻⁺₀₁₂₃₄₅₆₇₈₉", "0123456789-+0123456789")
_UNIT = "|".join((
    r"(?:k|M|G|m|c|μ|u|n|p|d)?(?:m|g|s|N|J|W|V|A|Ω|C|F|H|T|K|Pa|Hz|L|l|eV|mol|Wb|S)",
    r"ohms?|atm|bar|torr|mmHg|cal|kcal|erg|dynes?|rad|amu|Å|M|%|°C|°F|°|′|″",
    r"min(?:utes?)?|hours?|hrs?|h|days?|years?|yrs?|seconds?|sec|litres?|liters?|metres?|meters?",
    r"moles?|grams?|joules?|watts?|volts?|amperes?|kelvin|units?|times|turns|rev(?:olutions)?|rpm",
    r"cells?|chromosomes?|molecules?|atoms?|electrons?|photons?|nucleotides?|bp|kb|ATP|NADPH|NADH",
    r"individuals|offspring|plants|progeny|generations?|codons?|amino\s+acids?|per\s*cent|percent|cent",
))
_UNITS = re.compile(rf"(?<![A-Za-z])(?:{_UNIT})(?:\^?\(?-?\d+\)?)?(?![A-Za-zα-ωΑ-Ω])")
_WORDS = re.compile(r"\b(?:zero|infinite|infinity|approx(?:imately)?|nearly|about|per)\b", re.I)
_ZERO = re.compile(r"\b(?:zero|infinite|infinity)\b|∞", re.I)
_LETTER = re.compile(r"[A-Za-zα-ορ-ωΑ-Ω]")  # π is a number here
_ALLOWED = re.compile(r"[\s\d.,+\-−–×*/÷^()\[\]{}√π:;%=≈<>≤≥~∞'·]")


def _plain(option):
    text = str(option or "").replace("$$", " ").replace("$", " ")
    text = re.sub(r"<sup>(.*?)</sup>", r"^\1", text, flags=re.S)
    text = re.sub(r"<sub>(.*?)</sub>", r"\1", text, flags=re.S)
    text = re.sub(r"<[^>]+>", " ", text)
    for pattern, replacement in _LATEX:
        text = pattern.sub(replacement, text)
    text = text.translate(_SUPERSCRIPT).replace("\\", " ")
    # 2 x 10^-3 and 1.2e-3
    text = re.sub(r"(?<=\d)\s*[xX]\s*(?=10)", "×", text)
    return re.sub(r"(?<=\d)[eE](?=[-+]?\d)", "×", text)


def numeric_option(option):
    """True when an option is a value: numbers with optional units, nothing symbolic."""
    text = _plain(option)
    if not re.search(r"\d", text) and not _ZERO.search(text):
        return False
    # A value starts with a number ("2 mg"), never a symbol ("mg/2").
    first = re.search(r"[0-9A-Za-zα-ωΑ-Ω∞]", text)
    if first and not (first.group().isdigit() or first.group() in "π∞" or _ZERO.match(text, first.start())):
        return False
    text = _UNITS.sub(" ", text)
    text = _WORDS.sub(" ", text)
    if _LETTER.search(text):
        return False  # a variable, formula, chemical or word is left: not a value
    return not _ALLOWED.sub("", text)


def is_numerical(content):
    options = [o for o in content.get("options", ()) if str(o or "").strip()]
    if len(options) < 3:
        return False
    numeric = sum(1 for option in options if numeric_option(option))
    # Allow one non-value option such as "None of these".
    return numeric >= 3 and numeric >= len(options) - 1


def classify_question(content, declared="", subject=""):
    stem = content.get("stem", "")
    options = " ".join(str(o) for o in content.get("options", ()))
    if declared == "assertion-reason" or (ASSERTION.search(stem) and REASON.search(stem)):
        kind = "assertion-reason"
    elif declared == "matching" or MATCHING.search(stem):
        kind = "matching"
    elif declared == "statement" or STATEMENT.search(stem):
        kind = "statement"
    elif subject in NUMERICAL_SUBJECTS and (declared == "numerical" or is_numerical(content)):
        kind = "numerical"
    else:
        kind = "mcq"
    visual = ""
    if any(isinstance(asset, dict) and asset.get("placement") == "question" for asset in content.get("diagrams", ())):
        visual = "graph" if GRAPH.search(f"{stem} {options}") else "diagram"
    return kind, visual


# --- one rule for every filter and counter ----------------------------------
def type_filter(kind):
    """The database rule for a section, as faculty see it."""
    if kind == "diagram":
        return Q(question_visual__in=VISUALS)
    if kind == "graph":  # legacy clients
        return Q(question_visual="graph")
    if kind not in TYPE_KEYS:
        raise ValueError("Choose a valid question format.")
    return Q(question_kind=kind) & ~Q(question_visual__in=VISUALS)


def bucket(kind, visual):
    """The section a stored question belongs to."""
    if visual in VISUALS:
        return "diagram"
    return kind if kind in TYPE_KEYS else "mcq"

