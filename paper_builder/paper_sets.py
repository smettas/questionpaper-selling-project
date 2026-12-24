"""Exam sets (A, B, C, D) built from one paper.

Each set keeps every section and its question count, but shuffles the
question order inside each section and, where it is safe, the order of the
options. The answer key of each set follows its own option order.

Option order is left alone when moving options would change the meaning:
assertion–reason and statement questions (their options follow a fixed
convention), options that point at other options ("both (1) and (2)", "all of
the above", "none of these"), and solutions that name an option number.
"""
import copy
import re
from random import Random

LETTERS = "ABCD"
FIXED_KINDS = ("assertion-reason", "statement")
_REFERS = re.compile(r"\b(?:both|all|none|neither|either|above|below|options?)\b|\(\s*[1-4a-d]\s*\)|\b[1-4]\s*(?:and|&|,|or)\s*[1-4]\b", re.I)
_HINT_REFERS = re.compile(r"\(\s*[1-4]\s*\)|\boption\s*\(?\s*[1-4a-d]\b|\b(?:answer|ans)\s*(?:is|:)?\s*\(?\s*[1-4a-d]\s*\)?", re.I)


def can_shuffle_options(question):
    content = question.structured or {}
    options = content.get("options")
    if question.question_kind in FIXED_KINDS or not isinstance(options, list) or len(options) != 4:
        return False
    if any(not isinstance(o, str) or not o.strip() or _REFERS.search(o) for o in options):
        return False
    hint = content.get("hint") or ""
    # The stored solution may begin with "(n)", which is replaced on export.
    hint = re.sub(r"^\s*\(\s*[1-4]\s*\)\s*", "", str(hint))
    return not _HINT_REFERS.search(hint)


def shuffled_options(question, rng):
    order = list(range(4))
    while True:
        rng.shuffle(order)
        if order != [0, 1, 2, 3]:
            break
    content = dict(question.structured)
    content["options"] = [question.structured["options"][i] for i in order]
    copied = copy.copy(question)
    copied.structured = content
    copied.correct_option = order.index(question.correct_option - 1) + 1
    return copied


def build_sets(sections, count, shuffle_options=True, seed=None):
    """Return [(letter, sections)] for `count` sets. Set A keeps the original
    order so it matches what the teacher reviewed; B–D are shuffled."""
    rng = Random(seed)
    result = []
    for index in range(count):
        if index == 0:
            result.append((LETTERS[0], sections))
            continue
        version = []
        for label, questions in sections:
            order = list(questions)
            rng.shuffle(order)
            if shuffle_options:
                order = [shuffled_options(q, rng) if can_shuffle_options(q) else q for q in order]
            version.append((label, order))
        result.append((LETTERS[index], version))
    return result


def instruction_lines(text):
    lines = [re.sub(r"\s+", " ", line).strip() for line in str(text or "").splitlines()]
    return [line for line in lines if line][:12]
