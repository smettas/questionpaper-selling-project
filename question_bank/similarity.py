"""Near-duplicate wording guard for one paper.

`diversity.family_key` already treats questions that differ only in their
numbers as one template. This module catches the other common repeat: the same
question reworded slightly ("Which of the following is ..." / "Which one of
these is ..."). It compares the sets of content words in two stems; numbers,
LaTeX commands and filler words are ignored. Very short stems carry too little
wording to judge, so they never count as similar.
"""
import re

_LABEL = re.compile(r"^\s*(?:question|q)\s*\.?\s*\d+\s*[:.)-]?\s*", re.I)
_LATEX = re.compile(r"\\[A-Za-z]+")
_TAGS = re.compile(r"</?[^>]+>")
_WORD = re.compile(r"[a-zα-ω]+")
STOP = frozenset("""
a an the of to in on at by for from with without and or nor but if then than as is are was were be been being am
do does did done has have had having it its this that these those there here which who whom whose what when where
why how all any both each either neither few many more most other some such only own same so too very can could
may might must shall should will would one two three four five six seven following given above below correct
incorrect statement statements true false option options choose select answer question find value among list
following also not no yes into onto upon about between under over per respectively let assertion reason
""".split())
MIN_WORDS = 5


def signature(stem):
    """Return the content-word set of a stem, or None when too short to judge."""
    if not isinstance(stem, str) or not stem.strip():
        return None
    text = _LABEL.sub("", stem.strip(), count=1).casefold()
    text = _TAGS.sub(" ", _LATEX.sub(" ", text))
    words = frozenset(w for w in _WORD.findall(text) if len(w) > 2 and w not in STOP)
    return words if len(words) >= MIN_WORDS else None


def similar(a, b):
    """Two signatures describe the same question in near-identical words."""
    if not a or not b:
        return False
    shared = len(a & b)
    if not shared:
        return False
    jaccard = shared / len(a | b)
    containment = shared / min(len(a), len(b))
    return jaccard >= 0.72 or (containment >= 0.9 and min(len(a), len(b)) >= 7)


class Guard:
    """The wording already on a paper; asks whether a new stem repeats it."""

    def __init__(self, stems=()):
        self.signatures = []
        self.index = {}
        for stem in stems:
            self.add(stem)

    def clashes(self, stem):
        sig = signature(stem)
        if sig is None:
            return False
        seen = set()
        for word in sig:
            for pos in self.index.get(word, ()):
                if pos not in seen:
                    seen.add(pos)
                    if similar(sig, self.signatures[pos]):
                        return True
        return False

    def add(self, stem):
        sig = signature(stem)
        if sig is None:
            return
        pos = len(self.signatures)
        self.signatures.append(sig)
        for word in sig:
            self.index.setdefault(word, []).append(pos)


def stems_for(ids):
    """Stems of the given question IDs, in batches, without image payloads."""
    from django.db.models.fields.json import KeyTextTransform
    from .models import Question
    ids = list(dict.fromkeys(ids))
    result = {}
    for at in range(0, len(ids), 500):
        rows = Question.objects.filter(pk__in=ids[at:at + 500]).annotate(
            _sim_stem=KeyTextTransform("stem", "structured")).values_list("pk", "_sim_stem")
        result.update(rows)
    return result


def guard_for(ids):
    return Guard(stems_for(ids).values())


def spread(picked, alternatives, stems, guard, families, same=lambda a, b: True):
    """Swap out picked rows whose wording repeats the paper or each other.

    `picked` is a list of metadata rows; `alternatives` yields (row, family)
    pairs that may replace them (or is a function returning them); `families` maps an ID to its template family;
    `same(old, new)` says whether a swap keeps the slot's requirements
    (format, difficulty, section). When nothing suitable is left the original
    row stays: a paper is never made shorter by this guard.
    """
    taken = {row[0] for row in picked}
    spare = None  # built on the first clash only; most papers have none
    used = {families.get(row[0], ("id", row[0])) for row in picked}
    result = []
    for row in picked:
        if guard.clashes(stems.get(row[0])):
            if spare is None:
                source = alternatives() if callable(alternatives) else alternatives
                spare = [(alt, family) for alt, family in source if alt[0] not in taken]
            for at, (alt, family) in enumerate(spare):
                if alt is None or family in used or not same(row, alt):
                    continue
                if guard.clashes(stems.get(alt[0])):
                    spare[at] = (None, None)  # the guard only grows: it will always clash
                    continue
                spare[at] = (None, None)
                used.discard(families.get(row[0], ("id", row[0])))
                used.add(family)
                row = alt
                break
        guard.add(stems.get(row[0]))
        result.append(row)
    return result
