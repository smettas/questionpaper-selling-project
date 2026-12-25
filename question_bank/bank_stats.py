"""One shared count table for the whole bank.

Every count the app shows (catalog, chapter picker, format tiles, difficulty
chips) is a sum over this table: for each topic, how many active questions
there are in each format at each difficulty (6 formats x 3 levels = 18
numbers).  It is built with a single GROUP BY, kept in memory for a few
minutes and dropped whenever a question, topic or chapter is saved, so a
teacher tapping filters no longer costs a database aggregate per tap.  The
phone downloads the same table once (``stats`` endpoint) and does the sums
itself.
"""
import hashlib
import json
import sys
import threading
import time

from django.conf import settings
from django.db.models import Count

from .question_types import TYPE_KEYS, bucket

LEVELS = ("easy", "moderate", "hard")
WIDTH = len(TYPE_KEYS) * len(LEVELS)
_lock = threading.Lock()
_state = {"at": 0.0, "data": None}


def ttl():
    default = 0 if "test" in sys.argv[1:2] else 600
    return getattr(settings, "BANK_STATS_TTL", default)


def invalidate(*args, **kwargs):
    _state["data"] = None


def cell(fmt, level):
    return TYPE_KEYS.index(fmt) * len(LEVELS) + LEVELS.index(level)


def _build():
    from .models import Chapter, Question, Subtopic
    topics = {}
    rows = (Question.objects.filter(active=True).order_by()
            .values_list("subtopic_id", "question_kind", "question_visual", "difficulty")
            .annotate(n=Count("pk")))
    for topic, kind, visual, level, n in rows:
        if level not in LEVELS:
            continue
        topics.setdefault(topic, [0] * WIDTH)[cell(bucket(kind, visual), level)] += n
    subtopics = list(Subtopic.objects.values_list("id", "chapter_id", "name"))
    chapter_of = {pk: chapter for pk, chapter, _ in subtopics}
    subject_of = dict(Chapter.objects.values_list("id", "subject"))
    by_subject = {}
    for topic, values in topics.items():
        subject = subject_of.get(chapter_of.get(topic))
        by_subject.setdefault(subject, {})[str(topic)] = values
    payloads = {}
    for subject, table in [(None, {str(k): v for k, v in topics.items()}), *by_subject.items()]:
        version = hashlib.sha1(json.dumps(table, sort_keys=True).encode()).hexdigest()[:16]
        payloads[subject] = {"version": version, "formats": list(TYPE_KEYS), "levels": list(LEVELS), "topics": table}
    return {"topics": topics, "subtopics": subtopics, "chapter_of": chapter_of, "payloads": payloads}


def data():
    current = _state["data"]
    if current is not None and time.monotonic() - _state["at"] < ttl():
        return current
    with _lock:
        current = _state["data"]
        if current is not None and time.monotonic() - _state["at"] < ttl():
            return current
        current = _build()
        _state.update(data=current, at=time.monotonic())
        return current


def table_for(subject=None):
    """What the phone downloads: {version, formats, levels, topics: {id: [18]}}."""
    return data()["payloads"].get(subject) or {"version": "empty", "formats": list(TYPE_KEYS),
                                                 "levels": list(LEVELS), "topics": {}}


def _parts(values, formats=None, levels=None):
    """Sum one topic row into totals by format and by level."""
    types, difficulty, total = {}, {}, 0
    for f, fmt in enumerate(TYPE_KEYS):
        if formats is not None and fmt not in formats:
            continue
        for l, level in enumerate(LEVELS):
            if levels is not None and level not in levels:
                continue
            n = values[f * len(LEVELS) + l]
            if n:
                types[fmt] = types.get(fmt, 0) + n
                difficulty[level] = difficulty.get(level, 0) + n
                total += n
    return total, types, difficulty


def catalog(track=""):
    """(chapters, topics) with the same fields the catalog always had, for one track."""
    from .models import Chapter
    from .chapter_order import order_chapters
    state = data()
    per_chapter = {}
    topics = []
    rows = list(Chapter.objects.filter(track=track).values("id", "subject", "level", "name"))
    wanted = {c["id"] for c in rows}
    for pk, chapter, name in state["subtopics"]:
        if chapter not in wanted:
            continue
        values = state["topics"].get(pk)
        if not values:
            continue
        total, types, difficulty = _parts(values)
        if not total:
            continue
        topics.append({"id": pk, "chapter_id": chapter, "name": name, "available": total,
                       "types": types, "difficulty": difficulty})
        item = per_chapter.setdefault(chapter, {"available": 0, "types": {}, "difficulty": {}})
        item["available"] += total
        for key, n in types.items():
            item["types"][key] = item["types"].get(key, 0) + n
        for key, n in difficulty.items():
            item["difficulty"][key] = item["difficulty"].get(key, 0) + n
    empty = {"available": 0, "types": {}, "difficulty": {}}
    chapters = [{**c, **per_chapter.get(c["id"], empty)} for c in rows]
    # Copies, so callers that annotate rows never touch the cached table.
    return order_chapters(chapters), topics


def scope_counts(topic_ids, kind="", difficulty=""):
    """The ``counts`` response for validated topics, without touching questions."""
    state = data()
    levels = (difficulty,) if difficulty in LEVELS else None
    formats = (kind,) if kind else None
    result = {"total": 0, "buckets": dict.fromkeys(TYPE_KEYS, 0), "difficulty": {},
              "type_counts": dict.fromkeys(TYPE_KEYS, 0), "scope_total": 0,
              "topics": {}, "topic_breakdown": {}}
    for topic in topic_ids:
        values = state["topics"].get(topic)
        if not values:
            continue
        total, types, by_level = _parts(values, formats, levels)
        if total:
            result["total"] += total
            result["topics"][str(topic)] = total
            for key, n in types.items():
                result["buckets"][key] += n
            for key, n in by_level.items():
                result["difficulty"][key] = result["difficulty"].get(key, 0) + n
        total, types, by_level = _parts(values, None, levels)
        if total:
            result["scope_total"] += total
            for key, n in types.items():
                result["type_counts"][key] += n
            result["topic_breakdown"][str(topic)] = {"total": total, "types": types, "difficulty": by_level}
    return result
