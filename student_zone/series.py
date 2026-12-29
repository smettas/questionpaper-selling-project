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
SIZE = {"subject": 30, "class": 30, "level": 25, "type": 15, "speed": 10, "chapter": 20, "chapter-level": 15, "topic": 10}
SPEED = .6  # speed drills give 60% of the normal time per question
INDEX_KEY = "originals"


def build_index():
    """Read the bank once (ids and labels only) and save the index."""
    from question_bank.models import Chapter, Subtopic
    from .models import SeriesIndex
    chapters = {c.pk: {"s": c.subject, "l": c.level, "n": c.name}
                for c in Chapter.objects.filter(track="").only("pk", "subject", "level", "name")}
    topics = {t.pk: [t.chapter_id, t.name] for t in Subtopic.objects.filter(chapter_id__in=chapters).only("pk", "chapter_id", "name")}
    rows = []
    for pk, sid, diff, kind, visual in (engine.originals().order_by("pk")
                                        .values_list("pk", "subtopic_id", "difficulty", "question_kind", "question_visual")
                                        .iterator(chunk_size=5000)):
        rows.append([pk, sid, LEVELS.index(diff) if diff in LEVELS else 1, TYPE_KEYS.index(bucket(kind, visual))])
    used = {r[1] for r in rows}
    topics = {sid: v for sid, v in topics.items() if sid in used}
    alive = {v[0] for v in topics.values()}
    data = {"chapters": {str(k): v for k, v in chapters.items() if k in alive},
            "topics": {str(k): v for k, v in topics.items()}, "q": rows}
    version = timezone.now().strftime("%Y%m%d%H%M%S")
    SeriesIndex.objects.update_or_create(key=INDEX_KEY, defaults={"version": version, "data": data, "questions": len(rows)})
    cache.delete("student-series-version")
    _loaded.clear()
    return version, len(rows)


_loaded = {}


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
        row = SeriesIndex.objects.filter(key=INDEX_KEY).values_list("version", "data").first()
        if row is None:
            build_index()
            row = SeriesIndex.objects.filter(key=INDEX_KEY).values_list("version", "data").first()
        _loaded.clear()
        _loaded.update(version=row[0], data=_prepare(row[1]))
        ordered.cache_clear()
    return _loaded["version"], _loaded["data"]


def _prepare(raw):
    chapters = {int(k): v for k, v in raw["chapters"].items()}
    topics = {int(k): v for k, v in raw["topics"].items()}
    by_chapter = defaultdict(list)
    for pk, sid, d, k in raw["q"]:
        topic = topics.get(sid)
        if topic:
            by_chapter[topic[0]].append((pk, sid, d, k))
    return {"chapters": chapters, "topics": topics, "by_chapter": by_chapter}


# ---- series definitions -----------------------------------------------------

def parse(key, exam_key):
    """key -> (rows [(id, group)], size, title, seconds factor). Raises ValueError for a bad key."""
    exam = engine.exam_of(exam_key)
    _, data = index()
    chapters, by_chapter = data["chapters"], data["by_chapter"]
    parts = key.split(":") if isinstance(key, str) else []
    kind = parts[0] if parts else ""

    def subject_rows(subject, level=None, test=lambda r: True):
        if subject not in exam["subjects"]:
            raise ValueError("This test series is not part of this exam.")
        out = []
        for cid, ch in chapters.items():
            if ch["s"] == subject and (level is None or ch["l"] == level):
                out.extend((r[0], cid) for r in by_chapter[cid] if test(r))
        return out

    def chapter_of(value):
        cid = int(value) if value.isdecimal() else 0
        ch = chapters.get(cid)
        if ch is None or ch["s"] not in exam["subjects"]:
            raise ValueError("This chapter is not available for this exam.")
        return cid, ch

    sub = lambda s: engine.SUBJECT_LABEL.get(s, s)
    if kind == "subject" and len(parts) == 2:
        return subject_rows(parts[1]), SIZE["subject"], sub(parts[1]) + " full test", 1
    if kind == "class" and len(parts) == 3 and parts[2] in ("11", "12"):
        return subject_rows(parts[1], int(parts[2])), SIZE["class"], f"Class {parts[2]} {sub(parts[1])}", 1
    if kind == "level" and len(parts) == 3 and parts[2] in LEVELS:
        d = LEVELS.index(parts[2])
        return subject_rows(parts[1], test=lambda r: r[2] == d), SIZE["level"], f"{sub(parts[1])} · {LEVEL_LABEL[parts[2]]}", 1
    if kind == "type" and len(parts) == 3 and parts[2] in TYPE_KEYS and parts[2] != "mcq":
        k = TYPE_KEYS.index(parts[2])
        return subject_rows(parts[1], test=lambda r: r[3] == k), SIZE["type"], f"{sub(parts[1])} · {KIND_LABEL[parts[2]]}", 1
    if kind == "speed" and len(parts) == 2:
        return subject_rows(parts[1], test=lambda r: r[2] < 2), SIZE["speed"], f"{sub(parts[1])} speed drill", SPEED
    if kind == "chapter" and len(parts) in (2, 3):
        cid, ch = chapter_of(parts[1])
        if len(parts) == 3:
            if parts[2] not in LEVELS:
                raise ValueError("Unknown level.")
            d = LEVELS.index(parts[2])
            rows = [(r[0], r[1]) for r in by_chapter[cid] if r[2] == d]
            return rows, SIZE["chapter-level"], f"{ch['n']} · {LEVEL_LABEL[parts[2]]}", 1
        return [(r[0], r[1]) for r in by_chapter[cid]], SIZE["chapter"], ch["n"], 1
    if kind == "topic" and len(parts) == 2:
        sid = int(parts[1]) if parts[1].isdecimal() else 0
        topic = data["topics"].get(sid)
        if topic is None:
            raise ValueError("This topic is not available.")
        chapter_of(str(topic[0]))
        return [(r[0], r[1]) for r in by_chapter[topic[0]] if r[1] == sid], SIZE["topic"], topic[1], 1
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


@lru_cache(maxsize=256)
def ordered(version, exam_key, key):
    """The fixed question order of a series (cached per index version)."""
    if key.startswith("mock"):
        return tuple((sub, _interleave(_rows_of_subject(exam_key, sub), f"{version}:{exam_key}:mock:{sub}"))
                     for sub in mock_plan(exam_key, key))
    rows, *_ = parse(key, exam_key)
    return _interleave(rows, f"{version}:{key}")


def _rows_of_subject(exam_key, subject):
    return parse("subject:" + subject, exam_key)[0]


def _interleave(rows, seed):
    rng = random.Random(seed)
    groups = defaultdict(list)
    for pk, group in sorted(rows):
        groups[group].append(pk)
    order = sorted(groups)
    for g in order:
        rng.shuffle(groups[g])
    rng.shuffle(order)
    out, i = [], 0
    while order:
        alive = []
        for g in order:
            if i < len(groups[g]):
                out.append(groups[g][i])
                alive.append(g)
        order, i = alive, i + 1
    return tuple(out)


def count_for(n, size):
    """Number of tests a pool of n questions gives (a short last test is kept if it has half a test)."""
    if n < 5:
        return 0
    full, rest = divmod(n, size)
    return full + (1 if rest >= max(5, size // 2) or not full else 0)


def test_ids(exam_key, key, number):
    version, _ = index()
    if type(number) is not int or number < 1:
        raise ValueError("Choose a test number.")
    if key.startswith("mock"):
        plan = mock_plan(exam_key, key)
        parts = dict(ordered(version, exam_key, key))
        total = min(len(parts[s]) // n for s, n in plan.items())
        if number > total:
            raise ValueError("This mock is not available yet.")
        ids = []
        for sub, n in plan.items():
            ids.extend(parts[sub][(number - 1) * n:number * n])
        return ids
    rows, size, _, _ = parse(key, exam_key)
    order = ordered(version, exam_key, key)
    if number > count_for(len(order), size):
        raise ValueError("This test is not available yet.")
    return list(order[(number - 1) * size:number * size])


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

def catalogue(exam_key):
    """Everything the app shows (names and test counts), without question ids."""
    exam = engine.exam_of(exam_key)
    version, data = index()
    chapters, topics, by_chapter = data["chapters"], data["topics"], data["by_chapter"]
    topic_names = defaultdict(list)
    for sid, (cid, name) in topics.items():
        topic_names[cid].append((name, sid))
    subjects, total = [], 0
    for subject in exam["subjects"]:
        rows = [(cid, ch) for cid, ch in chapters.items() if ch["s"] == subject and by_chapter[cid]]
        rows.sort(key=lambda x: (x[1]["l"], x[1]["n"].casefold()))
        qs = [r for cid, _ in rows for r in by_chapter[cid]]
        if not qs:
            continue
        series = []

        def add(key, title, line, n, size, icon, theme, group):
            c = count_for(n, size)
            if c:
                series.append({"key": key, "title": title, "line": line, "tests": c, "size": size, "icon": icon, "theme": theme, "group": group})
            return c

        label = engine.SUBJECT_LABEL[subject]
        add(f"subject:{subject}", f"{label} full tests", "Whole syllabus mix", len(qs), SIZE["subject"], "📚", "violet", "full")
        for lvl in (11, 12):
            n = sum(len(by_chapter[cid]) for cid, ch in rows if ch["l"] == lvl)
            add(f"class:{subject}:{lvl}", f"Class {lvl} tests", f"Only Class {lvl} chapters", n, SIZE["class"], "🎒", "ocean", "full")
        for d, lvl in enumerate(LEVELS):
            add(f"level:{subject}:{lvl}", f"{LEVEL_LABEL[lvl]} ladder", ("Warm up", "Exam level", "Topper level")[d],
                sum(1 for r in qs if r[2] == d), SIZE["level"], ("🟢", "🟡", "🔴")[d], ("emerald", "gold", "sunset")[d], "level")
        for k, kind in enumerate(TYPE_KEYS):
            if kind != "mcq":
                add(f"type:{subject}:{kind}", KIND_LABEL[kind], "Practise this format", sum(1 for r in qs if r[3] == k),
                    SIZE["type"], {"numerical": "🔢", "assertion-reason": "⚖️", "statement": "📝", "matching": "🔗", "diagram": "🖼️"}[kind], "rose", "type")
        add(f"speed:{subject}", "Speed drills", "10 questions · beat the clock", sum(1 for r in qs if r[2] < 2), SIZE["speed"], "⚡", "gold", "speed")
        chapter_rows = []
        for cid, ch in rows:
            items = by_chapter[cid]
            per = [sum(1 for r in items if r[2] == d) for d in range(3)]
            tops = []
            counts = defaultdict(int)
            for r in items:
                counts[r[1]] += 1
            for name, sid in sorted(topic_names[cid], key=lambda x: x[0].casefold()):
                t = count_for(counts[sid], SIZE["topic"])
                if t:
                    tops.append({"id": sid, "name": name, "tests": t, "questions": counts[sid]})
            tests = {"mix": count_for(len(items), SIZE["chapter"]), **{lvl: count_for(per[d], SIZE["chapter-level"]) for d, lvl in enumerate(LEVELS)}}
            chapter_rows.append({"id": cid, "name": ch["n"], "level": ch["l"], "questions": len(items), "tests": tests, "topics": tops})
        n_tests = sum(s["tests"] for s in series) + sum(sum(c["tests"].values()) + sum(t["tests"] for t in c["topics"]) for c in chapter_rows)
        total += n_tests
        subjects.append({"key": subject, "label": label, "questions": len(qs), "tests": n_tests, "series": series, "chapters": chapter_rows})
    mocks = []
    if exam["mock"]:
        have = {s["key"]: s["questions"] for s in subjects}
        n = min((have.get(s, 0) // c for s, c in exam["mock"].items()), default=0)
        if n:
            mocks.append({"key": "mock", "title": f"{exam['label']} full mocks", "tests": n, "size": sum(exam["mock"].values()), "minutes": exam["mock_minutes"]})
    else:
        for s in subjects:
            n = s["questions"] // 60
            if n:
                mocks.append({"key": "mock:" + s["key"], "title": f"KCET {s['label']} mocks", "tests": n, "size": 60, "minutes": exam["mock_minutes"]})
    total += sum(m["tests"] for m in mocks)
    return {"version": version, "exam": exam_key, "label": exam["label"], "seconds": exam["seconds"],
            "marking": {"right": exam["right"], "wrong": exam["wrong"]}, "total": total,
            "questions": sum(s["questions"] for s in subjects), "mocks": mocks, "subjects": subjects}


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
