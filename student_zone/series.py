"""Ready-made test series for students.

Every test has a fixed address: a series key plus a test number, such as
("chapter:12:hard", 3). The question list behind each address comes from a
small saved index (question id, topic, level, type: no question text), so
browsing and starting a test never scans the question bank. Run
``manage.py build_series`` (or the admin button) after uploading questions.

Order inside a series: each group (topic or chapter) is shuffled with a fixed
seed, then the groups are taken in turn, so every test covers many topics and
Test 1, Test 2, ... do not repeat questions until the series runs out.
"""
import random
import threading
import zlib
from array import array
from collections import defaultdict
from functools import lru_cache

from django.core.cache import cache
from django.utils import timezone

from question_bank.question_types import TYPE_KEYS, bucket

from . import engine

LEVELS = ("easy", "moderate", "hard")
LEVEL_LABEL = {"easy": "Easy", "moderate": "Moderate", "hard": "Hard"}
KIND_LABEL = {"mcq": "Standard MCQ", "numerical": "Numericals", "assertion-reason": "Assertion–Reason",
              "statement": "Statements", "matching": "Match the following", "diagram": "Diagrams & graphs"}
SIZE = {"subject": 30, "class": 30, "level": 25, "type": 15, "speed": 10, "chapter": 20, "chapter-level": 15, "topic": 10,
        "chapter-type": 10, "topic-type": 10}
SPEED = .6  # speed drills give 60% of the normal time per question
INDEX_KEY = "originals"
# Bump when the catalogue the app receives changes shape, so phones download it again.
CATALOGUE_REV = 2


def public_version(version):
    """Version the app sees: index version plus catalogue revision."""
    return f"{version}.{CATALOGUE_REV}"


def build_index():
    """Read the bank once (ids and labels only) and save a compact, compressed index."""
    from question_bank.models import Chapter, Subtopic
    from .models import SeriesIndex
    chapters = {c.pk: {"s": c.subject, "l": c.level, "n": c.name}
                for c in Chapter.objects.filter(track="").only("pk", "subject", "level", "name")}
    topics = {t.pk: [t.chapter_id, t.name] for t in Subtopic.objects.filter(chapter_id__in=chapters).only("pk", "chapter_id", "name")}
    pks, sids, levels, kinds = array("q"), array("i"), bytearray(), bytearray()
    for pk, sid, diff, kind, visual in (engine.originals().order_by("pk")
                                        .values_list("pk", "subtopic_id", "difficulty", "question_kind", "question_visual")
                                        .iterator(chunk_size=5000)):
        if sid in topics:
            pks.append(pk)
            sids.append(sid)
            levels.append(LEVELS.index(diff) if diff in LEVELS else 1)
            kinds.append(TYPE_KEYS.index(bucket(kind, visual)))
    used = set(sids)
    topics = {sid: v for sid, v in topics.items() if sid in used}
    alive = {v[0] for v in topics.values()}
    data = {"chapters": {str(k): v for k, v in chapters.items() if k in alive},
            "topics": {str(k): v for k, v in topics.items()}, "n": len(pks)}
    blob = zlib.compress(pks.tobytes() + sids.tobytes() + bytes(levels) + bytes(kinds), 6)
    version = timezone.now().strftime("%Y%m%d%H%M%S")
    SeriesIndex.objects.update_or_create(key=INDEX_KEY, defaults={"version": version, "data": data, "blob": blob, "questions": len(pks)})
    cache.delete("student-series-version")
    _loaded.clear()
    return version, len(pks)


_loaded = {}
_lock = threading.Lock()


def index():
    """(version, data). Kept in memory; the database is asked for the version once a minute."""
    from .models import SeriesIndex
    version = cache.get("student-series-version")
    if version is None:
        version = SeriesIndex.objects.filter(key=INDEX_KEY).values_list("version", flat=True).first()
        if version is None:
            version, _ = build_index()
        cache.set("student-series-version", version, 60)
    if _loaded.get("version") != version:
        with _lock:
            if _loaded.get("version") != version:
                row = SeriesIndex.objects.filter(key=INDEX_KEY).values_list("version", "data", "blob").first()
                if row is None or not row[2]:
                    build_index()
                    row = SeriesIndex.objects.filter(key=INDEX_KEY).values_list("version", "data", "blob").first()
                prepared = _prepare(row[1], bytes(row[2]))
                ordered.cache_clear()
                _catalogues.clear()
                _loaded.clear()
                _loaded.update(version=row[0], data=prepared)
    return _loaded["version"], _loaded["data"]


def _prepare(meta, blob):
    """Unpack the index into compact arrays plus per-chapter / per-topic counts."""
    raw = zlib.decompress(blob)
    n = meta["n"]
    pks, sids = array("q"), array("i")
    pks.frombytes(raw[:8 * n])
    sids.frombytes(raw[8 * n:12 * n])
    levels, kinds = raw[12 * n:13 * n], raw[13 * n:14 * n]
    chapters = {int(k): v for k, v in meta["chapters"].items()}
    topics = {int(k): v for k, v in meta["topics"].items()}
    chapter_of = {sid: v[0] for sid, v in topics.items()}
    rows = defaultdict(lambda: array("i"))  # chapter -> row positions (in id order)
    per_level = defaultdict(lambda: [0, 0, 0])
    per_kind = defaultdict(lambda: [0] * len(TYPE_KEYS))
    per_topic = defaultdict(int)
    per_topic_kind = defaultdict(lambda: [0] * len(TYPE_KEYS))
    for i in range(n):
        sid = sids[i]
        cid = chapter_of[sid]
        rows[cid].append(i)
        per_level[cid][levels[i]] += 1
        per_kind[cid][kinds[i]] += 1
        per_topic[sid] += 1
        per_topic_kind[sid][kinds[i]] += 1
    return {"chapters": chapters, "topics": topics, "pks": pks, "sids": sids, "levels": levels, "kinds": kinds,
            "rows": dict(rows), "per_level": dict(per_level), "per_kind": dict(per_kind), "per_topic": dict(per_topic),
            "per_topic_kind": dict(per_topic_kind)}


# ---- series definitions -----------------------------------------------------

def parse(key, exam_key):
    """key -> (groups(), size, title, seconds factor); groups() gives {group: [index rows]}. Raises ValueError for a bad key.

    Rows are positions in the saved index (pks[row] is the question id); keeping rows lets a test
    tell its chapters, topics and levels without another lookup."""
    exam = engine.exam_of(exam_key)
    _, data = index()
    chapters, rows = data["chapters"], data["rows"]
    pks, sids, levels, kinds = data["pks"], data["sids"], data["levels"], data["kinds"]
    parts = key.split(":") if isinstance(key, str) else []
    kind = parts[0] if parts else ""

    def by_chapter(subject, level=None, test=None):
        out = {}
        for cid, ch in chapters.items():
            if ch["s"] == subject and (level is None or ch["l"] == level) and cid in rows:
                ids = [i for i in rows[cid] if test is None or test(i)]
                if ids:
                    out[cid] = ids
        return out

    def by_topic(cid, test=None):
        out = defaultdict(list)
        for i in rows.get(cid, ()):
            if test is None or test(i):
                out[sids[i]].append(i)
        return dict(out)

    def chapter_of(value):
        cid = int(value) if value.isdecimal() else 0
        ch = chapters.get(cid)
        if ch is None or ch["s"] not in exam["subjects"]:
            raise ValueError("This chapter is not available for this exam.")
        return cid, ch

    sub = lambda s: engine.SUBJECT_LABEL.get(s, s)
    if kind in ("subject", "class", "level", "type", "speed") and (len(parts) < 2 or parts[1] not in exam["subjects"]):
        raise ValueError("This test series is not part of this exam.")
    if kind == "subject" and len(parts) == 2:
        return (lambda: by_chapter(parts[1])), SIZE["subject"], sub(parts[1]) + " full test", 1
    if kind == "class" and len(parts) == 3 and parts[2] in ("11", "12"):
        return (lambda: by_chapter(parts[1], int(parts[2]))), SIZE["class"], f"Class {parts[2]} {sub(parts[1])}", 1
    if kind == "level" and len(parts) == 3 and parts[2] in LEVELS:
        d = LEVELS.index(parts[2])
        return (lambda: by_chapter(parts[1], test=lambda i: levels[i] == d)), SIZE["level"], f"{sub(parts[1])} · {LEVEL_LABEL[parts[2]]}", 1
    if kind == "type" and len(parts) == 3 and parts[2] in TYPE_KEYS and parts[2] != "mcq":
        k = TYPE_KEYS.index(parts[2])
        return (lambda: by_chapter(parts[1], test=lambda i: kinds[i] == k)), SIZE["type"], f"{sub(parts[1])} · {KIND_LABEL[parts[2]]}", 1
    if kind == "speed" and len(parts) == 2:
        return (lambda: by_chapter(parts[1], test=lambda i: levels[i] < 2)), SIZE["speed"], f"{sub(parts[1])} speed drill", SPEED
    if kind == "chapter" and len(parts) in (2, 3):
        cid, ch = chapter_of(parts[1])
        if len(parts) == 3:
            if parts[2] not in LEVELS:
                raise ValueError("Unknown level.")
            d = LEVELS.index(parts[2])
            return (lambda: by_topic(cid, lambda i: levels[i] == d)), SIZE["chapter-level"], f"{ch['n']} · {LEVEL_LABEL[parts[2]]}", 1
        return (lambda: by_topic(cid)), SIZE["chapter"], ch["n"], 1
    if kind in ("ctype", "ttype") and len(parts) == 3:
        if parts[2] not in TYPE_KEYS or parts[2] == "mcq":
            raise ValueError("Unknown question type.")
        k = TYPE_KEYS.index(parts[2])
        if kind == "ctype":
            cid, ch = chapter_of(parts[1])
            return (lambda: by_topic(cid, lambda i: kinds[i] == k)), SIZE["chapter-type"], f"{ch['n']} · {KIND_LABEL[parts[2]]}", 1
        sid = int(parts[1]) if parts[1].isdecimal() else 0
        topic = data["topics"].get(sid)
        if topic is None:
            raise ValueError("This topic is not available.")
        chapter_of(str(topic[0]))
        return ((lambda: {sid: [i for i in rows.get(topic[0], ()) if sids[i] == sid and kinds[i] == k]}),
                SIZE["topic-type"], f"{topic[1]} · {KIND_LABEL[parts[2]]}", 1)
    if kind == "topic" and len(parts) == 2:
        sid = int(parts[1]) if parts[1].isdecimal() else 0
        topic = data["topics"].get(sid)
        if topic is None:
            raise ValueError("This topic is not available.")
        chapter_of(str(topic[0]))
        return (lambda: {sid: [i for i in rows.get(topic[0], ()) if sids[i] == sid]}), SIZE["topic"], topic[1], 1
    raise ValueError("Unknown test series.")


def mock_plan(exam_key, key):
    """Subjects and question counts for a full mock key ("mock" or KCET "mock:<subject>")."""
    exam = engine.exam_of(exam_key)
    parts = key.split(":")
    if exam["mock"] and key == "mock":
        return exam["mock"]
    if not exam["mock"] and len(parts) == 2 and parts[0] == "mock" and parts[1] in exam["subjects"]:
        return {parts[1]: 60}
    raise ValueError("Unknown mock test.")


@lru_cache(maxsize=48)
def ordered(version, exam_key, key):
    """The fixed question order of a series as index rows (cached per index version, as compact arrays)."""
    if key.startswith("mock"):
        return tuple((sub, _interleave(parse("subject:" + sub, exam_key)[0](), f"{version}:mock:{sub}"))
                     for sub in mock_plan(exam_key, key))
    groups, *_ = parse(key, exam_key)
    return _interleave(groups(), f"{version}:{key}")


def _interleave(groups, seed):
    """Shuffle each group with a fixed seed, then take one from each group in turn."""
    rng = random.Random(seed)
    order = sorted(groups)
    lists = []
    for g in order:
        items = list(groups[g])
        rng.shuffle(items)
        lists.append(items)
    rng.shuffle(lists)
    out, i = array("q"), 0
    while lists:
        alive = []
        for items in lists:
            if i < len(items):
                out.append(items[i])
                alive.append(items)
        lists, i = alive, i + 1
    return out


def count_for(n, size):
    """Number of tests a pool of n questions gives (a short last test is kept if it has half a test)."""
    if n < 5:
        return 0
    full, rest = divmod(n, size)
    return full + (1 if rest >= max(5, size // 2) or not full else 0)


def test_rows(exam_key, key, number):
    """Index rows of series test `number` (raises ValueError when it does not exist)."""
    version, _ = index()
    if type(number) is not int or number < 1:
        raise ValueError("Choose a test number.")
    if key.startswith("mock"):
        plan = mock_plan(exam_key, key)
        parts = dict(ordered(version, exam_key, key))
        total = min(len(parts[s]) // n for s, n in plan.items())
        if number > total:
            raise ValueError("This mock is not available yet.")
        out = []
        for sub, n in plan.items():
            out.extend(parts[sub][(number - 1) * n:number * n])
        return out
    _, size, _, _ = parse(key, exam_key)
    order = ordered(version, exam_key, key)
    if number > count_for(len(order), size):
        raise ValueError("This test is not available yet.")
    return list(order[(number - 1) * size:number * size])


def test_ids(exam_key, key, number):
    _, data = index()
    pks = data["pks"]
    return [pks[i] for i in test_rows(exam_key, key, number)]


OUTLINE_PAGE = 30


def outline(exam_key, key, first, count=OUTLINE_PAGE):
    """What each test of a series covers, for tests first .. first+count-1 (no question ids).

    [{"n", "questions", "groups": [[name, count], ...] (biggest first, at most 4), "more": other groups,
      "levels": [easy, moderate, hard], "subjects": [[label, count], ...] for mocks}]
    Chapter and topic series are told by topic; every other series by chapter."""
    _, data = index()
    chapters, topics, sids, levels = data["chapters"], data["topics"], data["sids"], data["levels"]
    by_topic = key.startswith(("chapter:", "topic:", "ctype:", "ttype:"))
    out = []
    for n in range(max(1, first), max(1, first) + max(1, min(count, OUTLINE_PAGE))):
        try:
            rows = test_rows(exam_key, key, n)
        except ValueError:
            break
        groups, lv, subs = defaultdict(int), [0, 0, 0], defaultdict(int)
        for i in rows:
            sid = sids[i]
            cid = topics[sid][0]
            groups[topics[sid][1] if by_topic else chapters[cid]["n"]] += 1
            lv[levels[i]] += 1
            subs[chapters[cid]["s"]] += 1
        top = sorted(groups.items(), key=lambda x: (-x[1], x[0].casefold()))
        row = {"n": n, "questions": len(rows), "groups": [list(g) for g in top[:4]], "more": max(0, len(top) - 4), "levels": lv}
        if key.startswith("mock"):
            row["subjects"] = [[engine.SUBJECT_LABEL.get(s, s), c] for s, c in subs.items()]
        out.append(row)
    return out


def build(exam_key, key, number):
    """A built test (as engine builders return) for series test `number`."""
    exam = engine.exam_of(exam_key)
    ids = test_ids(exam_key, key, number)
    if key.startswith("mock"):
        plan = mock_plan(exam_key, key)
        sub = "" if exam["mock"] else " · " + engine.SUBJECT_LABEL[next(iter(plan))]
        return {"kind": "series", "exam": exam_key, "title": f"{exam['label']} full mock {number}{sub}", "ids": ids,
                "time_limit": exam["mock_minutes"] * 60, "spec": {"series": key, "n": number}}
    _, _, title, factor = parse(key, exam_key)
    return {"kind": "series", "exam": exam_key, "title": f"{title} · Test {number}"[:150], "ids": ids,
            "time_limit": max(60, round(len(ids) * exam["seconds"] * factor)), "spec": {"series": key, "n": number}}


# ---- catalogue for the app --------------------------------------------------

_catalogues = {}


def catalogue(exam_key):
    """Everything the app shows (names and test counts), without question ids or question-bank sizes. Cached per index version."""
    exam = engine.exam_of(exam_key)
    version, data = index()
    hit = _catalogues.get((version, exam_key))
    if hit is None:
        hit = _catalogues[(version, exam_key)] = _catalogue(exam_key, exam, version, data)
    return hit


def _catalogue(exam_key, exam, version, data):
    chapters, topics = data["chapters"], data["topics"]
    per_level, per_kind, per_topic, rows = data["per_level"], data["per_kind"], data["per_topic"], data["rows"]
    per_topic_kind = data["per_topic_kind"]
    formats = [(k, kind) for k, kind in enumerate(TYPE_KEYS) if kind != "mcq"]

    def types(counts, size):
        """{question type: tests} for the special formats that have enough questions."""
        return {kind: c for k, kind in formats if (c := count_for(counts[k], size))}
    topic_names = defaultdict(list)
    for sid, (cid, name) in topics.items():
        topic_names[cid].append((name, sid))
    subjects, total, pool = [], 0, {}
    for subject in exam["subjects"]:
        mine = sorted(((cid, ch) for cid, ch in chapters.items() if ch["s"] == subject and cid in rows),
                      key=lambda x: (x[1]["l"], x[1]["n"].casefold()))
        n_all = sum(len(rows[cid]) for cid, _ in mine)
        if not n_all:
            continue
        lv = [sum(per_level[cid][d] for cid, _ in mine) for d in range(3)]
        kd = [sum(per_kind[cid][k] for cid, _ in mine) for k in range(len(TYPE_KEYS))]
        series = []

        def add(key, title, line, n, size, icon, theme, group):
            c = count_for(n, size)
            if c:
                series.append({"key": key, "title": title, "line": line, "tests": c, "size": size, "icon": icon, "theme": theme, "group": group})

        label = engine.SUBJECT_LABEL[subject]
        add(f"subject:{subject}", f"{label} full tests", "Whole syllabus mix", n_all, SIZE["subject"], "📚", "violet", "full")
        for cls in (11, 12):
            n = sum(len(rows[cid]) for cid, ch in mine if ch["l"] == cls)
            add(f"class:{subject}:{cls}", f"Class {cls} tests", f"Only Class {cls} chapters", n, SIZE["class"], "🎒", "ocean", "full")
        for d, lvl in enumerate(LEVELS):
            add(f"level:{subject}:{lvl}", f"{LEVEL_LABEL[lvl]} ladder", ("Warm up", "Exam level", "Topper level")[d],
                lv[d], SIZE["level"], ("🟢", "🟡", "🔴")[d], ("emerald", "gold", "sunset")[d], "level")
        for k, kind in enumerate(TYPE_KEYS):
            if kind != "mcq":
                add(f"type:{subject}:{kind}", KIND_LABEL[kind], "Practise this format", kd[k], SIZE["type"],
                    {"numerical": "🔢", "assertion-reason": "⚖️", "statement": "📝", "matching": "🔗", "diagram": "🖼️"}[kind], "rose", "type")
        add(f"speed:{subject}", "Speed drills", "10 questions · beat the clock", lv[0] + lv[1], SIZE["speed"], "⚡", "gold", "speed")
        chapter_rows = []
        for cid, ch in mine:
            tops = []
            for name, sid in sorted(topic_names[cid], key=lambda x: x[0].casefold()):
                t = count_for(per_topic.get(sid, 0), SIZE["topic"])
                if t:
                    row = {"id": sid, "name": name, "tests": t}
                    ty = types(per_topic_kind[sid], SIZE["topic-type"])
                    if ty:
                        row["types"] = ty
                    tops.append(row)
            tests = {"mix": count_for(len(rows[cid]), SIZE["chapter"]),
                     **{lvl: count_for(per_level[cid][d], SIZE["chapter-level"]) for d, lvl in enumerate(LEVELS)}}
            chapter_rows.append({"id": cid, "name": ch["n"], "level": ch["l"], "tests": tests, "topics": tops,
                                 "types": types(per_kind[cid], SIZE["chapter-type"])})
        n_tests = sum(x["tests"] for x in series) + sum(sum(c["tests"].values()) + sum(c["types"].values())
                                                        + sum(t["tests"] + sum(t.get("types", {}).values()) for t in c["topics"])
                                                        for c in chapter_rows)
        total += n_tests
        pool[subject] = n_all
        subjects.append({"key": subject, "label": label, "tests": n_tests, "series": series, "chapters": chapter_rows})
    mocks = []
    if exam["mock"]:
        n = min((pool.get(sub, 0) // c for sub, c in exam["mock"].items()), default=0)
        if n:
            mocks.append({"key": "mock", "title": f"{exam['label']} full mocks", "tests": n, "size": sum(exam["mock"].values()), "minutes": exam["mock_minutes"]})
    else:
        for x in subjects:
            n = pool[x["key"]] // 60
            if n:
                mocks.append({"key": "mock:" + x["key"], "title": f"KCET {x['label']} mocks", "tests": n, "size": 60, "minutes": exam["mock_minutes"]})
    total += sum(m["tests"] for m in mocks)
    return {"version": public_version(version), "exam": exam_key, "label": exam["label"], "seconds": exam["seconds"],
            "marking": {"right": exam["right"], "wrong": exam["wrong"]}, "total": total, "mocks": mocks, "subjects": subjects}


def progress(user, exam_key):
    """{series key: {test number: [attempt id, submitted, percent]}} for this student (newest attempt wins)."""
    out = defaultdict(dict)
    rows = (user.attempts.filter(kind="series", exam=exam_key).order_by("created_at")
            .values_list("pk", "spec", "submitted", "score", "max_score"))
    for pk, spec, submitted, score, max_score in rows:
        key, n = spec.get("series"), spec.get("n")
        if isinstance(key, str) and type(n) is int:
            out[key][str(n)] = [str(pk), submitted, round(100 * max(0, score) / max_score) if submitted and max_score else None]
    return out
