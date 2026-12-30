"""Test building, scoring and analysis for students. Uses the OJAS Originals bank (track "")."""
import random
from collections import defaultdict
from datetime import timedelta

from django.core.cache import cache
from django.db.models import Q
from django.utils import timezone

from question_bank.models import Question
from question_bank.question_types import TYPE_KEYS, type_filter

EXAMS = {
    "neet": {"label": "NEET", "subjects": ["physics", "chemistry", "biology"], "right": 4, "wrong": -1,
             "seconds": 67, "mock": {"physics": 45, "chemistry": 45, "biology": 90}, "mock_minutes": 200},
    "jee": {"label": "JEE Main", "subjects": ["physics", "chemistry", "mathematics"], "right": 4, "wrong": -1,
            "seconds": 144, "mock": {"physics": 25, "chemistry": 25, "mathematics": 25}, "mock_minutes": 180},
    "kcet": {"label": "KCET", "subjects": ["physics", "chemistry", "mathematics", "biology"], "right": 1, "wrong": 0,
             "seconds": 80, "mock": None, "mock_minutes": 80},
}
SUBJECT_LABEL = {"physics": "Physics", "chemistry": "Chemistry", "biology": "Biology", "mathematics": "Mathematics"}
LEVELS = ("easy", "moderate", "hard")
MAX_QUESTIONS = 180


def exam_of(value):
    if value not in EXAMS:
        raise ValueError("Choose NEET, JEE Main or KCET.")
    return EXAMS[value]


def originals():
    return Question.objects.filter(active=True, subtopic__chapter__track="")


def recent_ids(user, attempts=40):
    """Questions this student saw in recent tests: new tests prefer unseen ones."""
    seen = set()
    for ids in user.attempts.order_by("-created_at").values_list("question_ids", flat=True)[:attempts]:
        seen.update(ids)
    return seen


def spread(rows, count, avoid=(), rng=random):
    """rows: [(id, group)]. Round-robin over shuffled groups so a test covers many topics."""
    groups = defaultdict(list)
    fallback = []
    for pk, group in rows:
        (fallback if pk in avoid else groups[group]).append(pk)
    for items in groups.values():
        rng.shuffle(items)
    order = list(groups)
    rng.shuffle(order)
    chosen = []
    while len(chosen) < count and order:
        for g in list(order):
            if groups[g]:
                chosen.append(groups[g].pop())
                if len(chosen) == count:
                    break
            else:
                order.remove(g)
    if len(chosen) < count:  # Not enough unseen questions: reuse seen ones.
        rng.shuffle(fallback)
        chosen.extend(fallback[:count - len(chosen)])
    return chosen


def filtered(subject, chapters=(), topics=(), kinds=(), levels=()):
    query = originals().filter(subtopic__chapter__subject=subject)
    if topics:
        query = query.filter(subtopic_id__in=topics)
    elif chapters:
        query = query.filter(subtopic__chapter_id__in=chapters)
    if kinds:
        rule = Q()
        for kind in kinds:
            rule |= type_filter(kind)
        query = query.filter(rule)
    if levels:
        query = query.filter(difficulty__in=levels)
    return query


def clean_list(value, allowed=None, label="selection", limit=2000, numeric=False):
    if value in (None, ""):
        return []
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError(f"Invalid {label}.")
    out = []
    for item in value:
        if numeric:
            if isinstance(item, str) and item.isdecimal():
                item = int(item)
            if type(item) is not int or not 0 < item < 2**63:
                raise ValueError(f"Invalid {label}.")
        elif allowed is not None and item not in allowed:
            raise ValueError(f"Invalid {label}.")
        out.append(item)
    return out


def build_custom(user, data):
    exam_key = data.get("exam")
    exam = exam_of(exam_key)
    subject = data.get("subject")
    if subject not in exam["subjects"]:
        raise ValueError("Choose a subject of this exam.")
    chapters = clean_list(data.get("chapters"), label="chapter", limit=150, numeric=True)
    topics = clean_list(data.get("topics"), label="topic", numeric=True)
    kinds = clean_list(data.get("kinds"), allowed=TYPE_KEYS, label="question type", limit=6)
    levels = clean_list(data.get("levels"), allowed=LEVELS, label="difficulty", limit=3)
    count = data.get("count")
    if type(count) is not int or not 5 <= count <= MAX_QUESTIONS:
        raise ValueError(f"Choose 5 to {MAX_QUESTIONS} questions.")
    if not chapters and not topics:
        raise ValueError("Choose at least one chapter.")
    rows = list(filtered(subject, chapters, topics, kinds, levels).values_list("pk", "subtopic_id")[:60000])
    if not rows:
        raise ValueError("No questions match these choices. Add chapters or allow more question types.")
    chosen = spread(rows, count, recent_ids(user))
    names = data.get("title") if isinstance(data.get("title"), str) else ""
    title = names.strip()[:150] or SUBJECT_LABEL[subject] + " practice"
    timed = data.get("timed", True) is not False
    return {"kind": "custom", "exam": exam_key, "title": title, "ids": chosen,
            "time_limit": len(chosen) * exam["seconds"] if timed else 0,
            "spec": {"subject": subject, "chapters": chapters, "topics": topics, "kinds": kinds, "levels": levels}}


def mock_ids(exam_key, subject=None, rng=random, avoid=()):
    exam = exam_of(exam_key)
    plan = exam["mock"] or {subject: 60}
    if exam_key == "kcet" and subject not in exam["subjects"]:
        raise ValueError("Choose the KCET subject for this mock.")
    chosen = []
    for sub, n in plan.items():
        rows = list(filtered(sub).values_list("pk", "subtopic__chapter_id"))
        if len(rows) < n:
            raise ValueError(f"Not enough {SUBJECT_LABEL[sub]} questions for a full mock yet.")
        chosen.extend(spread(rows, n, avoid, rng))
    return chosen


def build_mock(user, data):
    exam_key = data.get("exam")
    exam = exam_of(exam_key)
    subject = data.get("subject") if exam_key == "kcet" else None
    chosen = mock_ids(exam_key, subject, avoid=recent_ids(user))
    title = exam["label"] + " full mock" + (" · " + SUBJECT_LABEL[subject] if subject else "")
    return {"kind": "mock", "exam": exam_key, "title": title, "ids": chosen,
            "time_limit": exam["mock_minutes"] * 60, "spec": {"subject": subject}}


def build_daily(user, exam_key):
    exam = exam_of(exam_key)
    today = timezone.localdate()
    key = f"student-daily:{exam_key}:{today.isoformat()}"
    chosen = cache.get(key)
    if not chosen:
        rng = random.Random(key)
        chosen = []
        subjects = exam["subjects"][:3] if exam_key != "kcet" else exam["subjects"]
        share = [10 // len(subjects) + (1 if i < 10 % len(subjects) else 0) for i in range(len(subjects))]
        for sub, n in zip(subjects, share):
            rows = list(filtered(sub).order_by("pk").values_list("pk", "subtopic__chapter_id"))
            chosen.extend(spread(rows, n, rng=rng))
        cache.set(key, chosen, 26 * 3600)
    return {"kind": "daily", "exam": exam_key, "title": "Daily challenge · " + today.strftime("%d %b"),
            "ids": chosen, "time_limit": 10 * exam["seconds"], "spec": {"date": today.isoformat()}}


def recent_rows(user, limit=60):
    """(answers, answer_key, labels) of the latest submitted tests: read once, used by several summaries."""
    return list(user.attempts.filter(submitted=True).order_by("-submitted_at").values_list("answers", "answer_key", "labels")[:limit])


def chapter_stats(user, limit=60, rows=None):
    """{(subject, chapter): [correct, attempted]} over recent submitted tests."""
    stats = defaultdict(lambda: [0, 0])
    if rows is None:
        rows = recent_rows(user, limit)
    for answers, key, labels in rows:
        for pk, chosen in answers.items():
            label = labels.get(pk)
            if not label or not chosen:
                continue
            item = stats[tuple(label)]
            item[1] += 1
            item[0] += int(chosen == key.get(pk))
    return stats


def weak_chapters(user, exam_key, n=5, stats=None):
    subjects = set(exam_of(exam_key)["subjects"])
    stats = chapter_stats(user) if stats is None else stats
    rows = [(c / a, a, sub, ch) for (sub, ch), (c, a) in stats.items() if a >= 4 and sub in subjects]
    rows.sort()
    return [{"subject": sub, "chapter": ch, "accuracy": round(acc * 100), "attempted": a} for acc, a, sub, ch in rows[:n] if acc < .75]


def build_weak(user, exam_key):
    exam = exam_of(exam_key)
    weak = weak_chapters(user, exam_key, 4)
    if not weak:
        raise ValueError("Take a few tests first. Your weak chapters appear after about 20 answered questions.")
    from question_bank.models import Chapter
    chosen, avoid = [], recent_ids(user, 10)
    for w in weak:
        ids = list(Chapter.objects.filter(track="", subject=w["subject"], name=w["chapter"]).values_list("pk", flat=True))
        rows = list(filtered(w["subject"], chapters=ids).values_list("pk", "subtopic_id"))
        chosen.extend(spread(rows, 20 // len(weak), avoid))
    return {"kind": "weak", "exam": exam_key, "title": "Weak points test", "ids": chosen,
            "time_limit": len(chosen) * exam["seconds"], "spec": {"chapters": [w["chapter"] for w in weak]}}


def wrong_ids(user, limit=20, rows=None):
    """Questions answered wrong and not answered right later, newest first."""
    later_right, wrong = set(), []
    if rows is None:
        rows = recent_rows(user)
    for answers, key, _labels in rows:
        for pk, chosen in answers.items():
            if not chosen:
                continue
            if chosen == key.get(pk):
                later_right.add(pk)
            elif pk not in later_right and pk not in wrong:
                wrong.append(pk)
    return [int(pk) for pk in wrong[:limit]]


def build_replay(user, exam_key):
    exam = exam_of(exam_key)
    ids = wrong_ids(user)
    alive = set(originals().filter(pk__in=ids).values_list("pk", flat=True))
    ids = [pk for pk in ids if pk in alive]
    if len(ids) < 3:
        raise ValueError("No mistakes to replay yet. Questions you get wrong come back here.")
    return {"kind": "replay", "exam": exam_key, "title": "Mistake replay", "ids": ids,
            "time_limit": len(ids) * exam["seconds"], "spec": {}}


def create_attempt(user, built, grand=None):
    from .models import Attempt
    rows = {q.pk: q for q in Question.objects.filter(pk__in=built["ids"], active=True).select_related("subtopic__chapter")}
    ids = [pk for pk in built["ids"] if pk in rows]
    if not ids:
        raise ValueError("These questions are not available. Try other choices.")
    exam = exam_of(built["exam"])
    return Attempt.objects.create(
        owner=user, kind=built["kind"], exam=built["exam"], title=built["title"], grand=grand, spec=built["spec"],
        question_ids=ids, answer_key={str(pk): rows[pk].correct_option for pk in ids},
        labels={str(pk): [rows[pk].subtopic.chapter.subject, rows[pk].subtopic.chapter.name] for pk in ids},
        time_limit=built["time_limit"], max_score=len(ids) * exam["right"])


def score(attempt, answers, times, seconds):
    exam = exam_of(attempt.exam)
    valid = {str(pk) for pk in attempt.question_ids}
    if not isinstance(answers, dict) or not isinstance(times, dict):
        raise ValueError("Send answers as an object.")
    clean, spent = {}, {}
    for pk, value in answers.items():
        if pk in valid and type(value) is int and 1 <= value <= 4:
            clean[pk] = value
    for pk, value in times.items():
        if pk in valid and type(value) in (int, float) and 0 <= value <= 36000:
            spent[pk] = int(value)
    right = sum(1 for pk, v in clean.items() if attempt.answer_key.get(pk) == v)
    wrong = len(clean) - right
    attempt.answers, attempt.times = clean, spent
    attempt.correct, attempt.wrong = right, wrong
    attempt.score = right * exam["right"] + wrong * exam["wrong"]
    limit = attempt.time_limit or 10**6
    attempt.seconds = int(min(max(0, seconds if type(seconds) in (int, float) else 0), limit + 120))
    attempt.submitted, attempt.submitted_at = True, timezone.now()
    attempt.save()
    return attempt


def summary(attempt):
    data = {"id": str(attempt.pk), "kind": attempt.kind, "exam": attempt.exam, "title": attempt.title,
            "count": len(attempt.question_ids), "submitted": attempt.submitted, "time_limit": attempt.time_limit,
            "created_at": attempt.created_at.isoformat(), "now": timezone.now().isoformat()}
    if attempt.kind == "series":
        data["series"] = {"key": attempt.spec.get("series"), "n": attempt.spec.get("n")}
    if attempt.submitted:
        n = len(attempt.question_ids)
        answered = attempt.correct + attempt.wrong
        data.update({"correct": attempt.correct, "wrong": attempt.wrong, "skipped": n - answered,
                     "score": attempt.score, "max_score": attempt.max_score, "seconds": attempt.seconds,
                     "accuracy": round(100 * attempt.correct / answered) if answered else 0,
                     "percent": round(100 * max(0, attempt.score) / attempt.max_score) if attempt.max_score else 0,
                     "submitted_at": attempt.submitted_at.isoformat()})
    return data


def result(attempt):
    data = summary(attempt)
    exam = exam_of(attempt.exam)
    subjects, chapters = defaultdict(lambda: [0, 0, 0]), defaultdict(lambda: [0, 0, 0])
    rows = []
    for pk in attempt.question_ids:
        k = str(pk)
        sub, ch = attempt.labels.get(k, ["", ""])
        chosen = attempt.answers.get(k)
        state = "skipped" if not chosen else "correct" if chosen == attempt.answer_key.get(k) else "wrong"
        for bucket in (subjects[sub], chapters[(sub, ch)]):
            bucket[2] += 1
            if state == "correct":
                bucket[0] += 1
            elif state == "wrong":
                bucket[1] += 1
        rows.append({"id": pk, "state": state, "chosen": chosen, "answer": attempt.answer_key.get(k),
                     "seconds": attempt.times.get(k, 0), "subject": SUBJECT_LABEL.get(sub, sub), "chapter": ch})
    data["questions"] = rows
    data["subjects"] = [{"subject": SUBJECT_LABEL.get(s, s), "correct": c, "wrong": w, "total": t,
                         "score": c * exam["right"] + w * exam["wrong"]} for s, (c, w, t) in subjects.items()]
    data["chapters"] = sorted(({"subject": SUBJECT_LABEL.get(s, s), "chapter": ch, "correct": c, "wrong": w, "total": t}
                               for (s, ch), (c, w, t) in chapters.items()), key=lambda r: (r["correct"] / r["total"], -r["total"]))
    timed = [r["seconds"] for r in rows if r["state"] != "skipped" and r["seconds"]]
    data["avg_seconds"] = round(sum(timed) / len(timed)) if timed else 0
    data["target_seconds"] = exam["seconds"]
    data["marking"] = {"right": exam["right"], "wrong": exam["wrong"]}
    if attempt.grand_id:
        g = attempt.grand
        others = g.attempts.filter(submitted=True)
        data["grand"] = {"rank": others.filter(score__gt=attempt.score).count() + 1, "participants": others.count(),
                         "closed": timezone.now() >= g.ends_at}
    return data


def streak(user):
    days = set()
    since = timezone.now() - timedelta(days=120)
    for when in user.attempts.filter(submitted=True, submitted_at__gte=since).values_list("submitted_at", flat=True):
        days.add(timezone.localtime(when).date())
    today = timezone.localdate()
    day = today if today in days else today - timedelta(days=1)
    n = 0
    while day in days:
        n += 1
        day -= timedelta(days=1)
    return {"days": n, "today": today in days,
            "week": [(today - timedelta(days=i)) in days for i in range(6, -1, -1)]}
