"""Per-paper numerical-template diversity; no persisted bank changes.

The signature is deliberately conservative: prose/operator structure is retained,
ordinary numbers, numeric fractions and mathematical powers are masked. Image-dependent and image-only items remain
ID-distinct because their meaning cannot be inferred from text alone.
"""
import hashlib
import re
from collections import defaultdict
from random import Random, SystemRandom

_rng = SystemRandom()
_DECIMAL = r"(?:\d+(?:\.\d+)?|\.\d+)(?:[eE][+-]?\d+)?"
_VALUE = _DECIMAL + r"(?:\s*/\s*" + _DECIMAL + r")?"
_NUMBER = re.compile(r"(?<![\w])" + _VALUE + r"(?![\w])")
_MATH_NUMBER = re.compile(r"(?<!\d)" + _VALUE + r"(?!\d)")
_NUMERIC_LIST = re.compile(r"(?<![\w.])(?:[+-]?" + _VALUE + r"\s*,\s*)+[+-]?" + _VALUE + r"(?![\w.])")
_SUP = re.compile(r"[⁰¹²³⁴⁵⁶⁷⁸⁹]+")
_LATEX_FRACTION = re.compile(r"\\(?:dfrac|tfrac|frac)\s*\{\s*[+-]?" + _DECIMAL + r"\s*\}\s*\{\s*[+-]?" + _DECIMAL + r"\s*\}")
_TWO_EVENTS = re.compile(r"^\s*(?:for|if|given)\s+two\s+events\b", re.I)
_PROBABILITY_VALUE = re.compile(r"\bP\s*\([^()\n]+\)\s*=", re.I)
_CONDITIONAL = re.compile(r"\bP\s*\([^()\n]+[|∣][^()\n]+\)", re.I)
_LABEL = re.compile(r"^\s*(?:question|q)\s+(?:[a-z]+\s+)?\d+(?:\s+\d+)*(?:\s*[:.)-]\s*|\s+|$)", re.I)
_MATH = re.compile(r"[=+*/^×÷∪∩√<>≤≥|−]|\\(?:frac|sqrt|binom)")


def family_key(pk, subject, stem, visual=''):
    if visual or not isinstance(stem, str) or not stem.strip():
        return ('id', pk)
    text = _LABEL.sub('', stem.strip(), count=1)
    # The uploaded Probability bank has a large family of two-event MCQs
    # where the union/intersection, complements and condition also rotate.
    # Treat these as one exercise model, not many superficially new items.
    if subject == 'mathematics' and _TWO_EVENTS.match(text) and len(_PROBABILITY_VALUE.findall(text)) >= 3 and _CONDITIONAL.search(text):
        return ('template', subject, 'two-event-conditional-probability')
    # Preserve chemical formula digits outside mathematics; coefficients and
    # superscript numeric powers in mathematics can be numerical variants.
    number = _MATH_NUMBER if subject == 'mathematics' else _NUMBER
    has_values = number.search(text) or (subject == 'mathematics' and _SUP.search(text))
    if not has_values or (len(re.findall(r'[A-Za-z]{2,}', text)) < 4 and not _MATH.search(text)):
        return ('id', pk)
    text = text.replace('′', "'").replace('’', "'").replace('−', '-').replace('∣','|')
    if subject == 'mathematics':
        text = _LATEX_FRACTION.sub('#', text)
        text = _SUP.sub('^#', text)
    # Different observation counts are still the same exercise model.
    if subject == "mathematics":
        text = _NUMERIC_LIST.sub("#list", text)
    masked = number.sub('#', text.casefold())
    masked = re.sub(r'\s+', ' ', masked).strip()
    masked = re.sub(r'\s*([=+*/^×÷∪∩√<>≤≥|(),:;−-])\s*', r'\1', masked)
    return ('template', subject, hashlib.sha256(masked.encode('utf-8')).hexdigest())


def wording_key(stem, visual=''):
    """Hash of the whitespace/case-normalised stem; '' when there is no text."""
    if visual or not isinstance(stem, str) or not stem.strip():
        return ''
    return hashlib.sha256(re.sub(r'\s+', ' ', stem).strip().casefold().encode('utf-8')).hexdigest()[:32]


def stored_keys(subject, stem, visual=''):
    """The (family, wording) column values saved on a Question."""
    key = family_key(0, subject, stem, visual)
    return ('' if key[0] == 'id' else key[2]), wording_key(stem, visual)


def key_rows(query):
    """Stream metadata with the stored family/wording keys. Only rows whose keys
    were never computed read their stem from the large `structured` JSON."""
    from django.db.models import Case, TextField, When
    from django.db.models.fields.json import KeyTextTransform
    stem = Case(When(family__isnull=True, then=KeyTextTransform('stem', 'structured')), default=None, output_field=TextField())
    rows = query.order_by().annotate(_div_stem=stem).values_list(
        'pk', 'subtopic__chapter_id', 'subtopic_id', 'difficulty', 'question_kind',
        'question_visual', 'subtopic__chapter__subject', 'family', 'wording', '_div_stem')
    for pk, chapter, topic, difficulty, kind, visual, subject, family, wording, raw in rows.iterator(chunk_size=2000):
        if family is None:
            family, wording = stored_keys(subject, raw, visual)
        yield (pk, chapter, topic, difficulty, kind, visual), subject, family, wording


def candidate_rows(query, stems=None):
    """Stream lightweight metadata and template family; never the question JSON.
    `stems` is accepted for older callers; use `LazyStems` to read wording."""
    for row, subject, family, _ in key_rows(query):
        yield row, (('template', subject, family) if family else ('id', row[0]))


class LazyStems:
    """Stems by question ID, read from the database only when asked for."""

    def __init__(self):
        self.known = {}

    def prefetch(self, ids):
        from django.db.models.fields.json import KeyTextTransform
        from question_bank.models import Question
        ids = [pk for pk in dict.fromkeys(ids) if pk not in self.known]
        for at in range(0, len(ids), 500):
            chunk = ids[at:at + 500]
            self.known.update(dict.fromkeys(chunk))
            self.known.update(Question.objects.filter(pk__in=chunk).annotate(
                _s=KeyTextTransform('stem', 'structured')).values_list('pk', '_s'))
        return self

    def get(self, pk, default=None):
        if pk not in self.known:
            self.prefetch([pk])
        value = self.known.get(pk)
        return default if value is None else value


def excluded_families(ids):
    from question_bank.models import Question
    ids = list(set(ids))
    result = set()
    for at in range(0, len(ids), 500):
        result.update(key for _, key in candidate_rows(Question.objects.filter(pk__in=ids[at:at+500])))
    return result


def balanced(rows, rng=None):
    """Randomized round-robin over chapters and subtopics (one per rotation)."""
    rng = rng or _rng
    groups = defaultdict(lambda: defaultdict(list))
    for row, key in rows:
        groups[row[1]][row[2]].append((row, key))
    chapters = list(groups)
    rng.shuffle(chapters)
    topics = {ch: list(groups[ch]) for ch in chapters}
    for ch in chapters:
        rng.shuffle(topics[ch])
        for group in groups[ch].values():
            rng.shuffle(group)
    offsets = defaultdict(int)
    while chapters:
        for ch in chapters[:]:
            ts = topics[ch]
            if not ts:
                chapters.remove(ch)
                continue
            i = offsets[ch] % len(ts)
            group = groups[ch][ts[i]]
            yield group.pop()
            if not group:
                ts.pop(i)
            else:
                i += 1
            offsets[ch] = i


def unique_candidates(rows, excluded=()):
    seen = set(excluded)
    for row, key in rows:
        if key not in seen:
            seen.add(key)
            yield row, key


def match_slots(jobs, pools):
    """Maximum bipartite matching by family, not by ID. Each pool contains
    (metadata row, family) pairs with at most one representative per family.
    Return a map of job index to row, or the first unsatisfied job index.
    Reassignment preserves each job's exact eligibility/format.
    """
    owner, assigned = {}, {}
    def place(job, visited):
        for row, family in pools[jobs[job]]:
            if family in visited:
                continue
            visited.add(family)
            if family not in owner or place(owner[family], visited):
                owner[family] = job
                assigned[job] = row
                return True
        return False
    for job in sorted(range(len(jobs)), key=lambda j: len(pools[jobs[j]])):
        if not place(job, set()):
            return None, job
    return assigned, None


def replacement_id(query, exclude=()):
    from .similarity import guard_for
    blocked = excluded_families(exclude)
    guard, stems, fallback = guard_for(exclude), LazyStems(), None
    for row, _ in unique_candidates(balanced(candidate_rows(query.exclude(pk__in=exclude))), blocked):
        if not guard.clashes(stems.get(row[0])):
            return row[0]
        fallback = fallback or row[0]
    if fallback:
        return fallback
    raise ValueError('No unused, different question template matches this selection. Widen the syllabus or change the difficulty; the existing question is unchanged.')


def browse_order(rows, seed):
    """Stable diverse representatives across pages for a fixed seed.
    Sort metadata by ID before seeded rotation to avoid database plan ordering.
    Return IDs and raw candidate count; never repeat a detected family.
    """
    rows = sorted(rows, key=lambda pair: pair[0][0])
    return [row[0] for row, _ in unique_candidates(balanced(rows, Random(seed)))], len(rows)
