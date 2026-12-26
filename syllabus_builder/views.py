"""Syllabus-scoped sampling. Existing bank questions and exports stay untouched."""
import json
from itertools import islice
from collections import defaultdict
from datetime import timedelta
from random import SystemRandom

from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse
from django.utils import timezone
from django.utils.crypto import salted_hmac
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST

from question_bank.models import Chapter, Question, Subtopic
from question_bank.question_types import QUESTION_TYPES, ACCEPTED_TYPES, type_filter, bucket as type_bucket
from question_bank.diversity import candidate_rows, excluded_families, balanced, unique_candidates, match_slots
from .models import CorrectionReport
from question_bank.mixed_difficulty import difficulty_counts, allocate_mixed

TYPES = dict(QUESTION_TYPES)
DIFFICULTIES = ("easy", "moderate", "hard")
MAX_QUESTIONS = 300
MAX_IDS = 10000
_rng = SystemRandom()


def error(message, status=400, **extra):
    return JsonResponse({"error": message, **extra}, status=status)


def json_body(request):
    if len(request.body) > 150000:
        raise ValueError("This request is too large. Start a new candidate batch.")
    try:
        data = json.loads(request.body)
    except (ValueError, UnicodeDecodeError, RecursionError) as exc:
        raise ValueError("Send valid JSON.") from exc
    if not isinstance(data, dict):
        raise ValueError("Send an object.")
    return data


def ids(value, label, limit):
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError(f"Invalid {label} selection.")
    result = []
    for item in value:
        if isinstance(item, str) and item.isascii() and item.isdecimal() and len(item) <= 18:
            item = int(item)
        if type(item) is not int or not 0 < item < 2**63:
            raise ValueError(f"Invalid {label} selection.")
        result.append(item)
    return list(dict.fromkeys(result))


def number(value, label, lower=1, upper=MAX_QUESTIONS):
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError(f"{label} must be between {lower} and {upper}.")
    return value


def query_for(data):
    subject = data.get("subject")
    difficulty = data.get("difficulty", "")
    kind = data.get("question_type", "")
    if subject not in Chapter.Subject.values or difficulty not in ("", "mixed", *DIFFICULTIES) or kind not in ("", *ACCEPTED_TYPES):
        raise ValueError("Choose a valid subject, difficulty and question type.")
    chapters = ids(data.get("chapters", []), "chapter", 150)
    topics = ids(data.get("topics", []), "topic", 2000)
    if not chapters:
        raise ValueError("Select at least one chapter.")
    if Chapter.objects.filter(pk__in=chapters, subject=subject).count() != len(chapters):
        raise ValueError("A chapter does not belong to this subject.")
    if Subtopic.objects.filter(pk__in=topics, chapter_id__in=chapters).count() != len(topics):
        raise ValueError("A topic does not belong to the selected chapters.")
    # An empty topic list means none, never an accidental whole-subject query.
    query = Question.objects.filter(active=True, subtopic_id__in=topics,
                                    subtopic__chapter_id__in=chapters,
                                    subtopic__chapter__subject=subject)
    if difficulty and difficulty != "mixed":
        query = query.filter(difficulty=difficulty)
    if kind:
        query = query.filter(type_filter(kind))
    return query


bucket_filter = type_filter
bucket = type_bucket
COUNTED = tuple(TYPES)


def summary(query):
    counters = query.aggregate(total=Count("pk"), **{
        key.replace("-", "_"): Count("pk", filter=type_filter(key)) for key in COUNTED
    })
    return {
        "total": counters.pop("total"),
        "buckets": {key: counters[key.replace("-", "_")] for key in COUNTED},
        "difficulty": {k: v for k, v in query.order_by().values_list("difficulty").annotate(n=Count("pk"))},
    }


def topic_breakdown(query):
    """Per topic: how many questions of each format and difficulty."""
    result = {}
    rows = query.order_by().values_list("subtopic_id", "question_kind", "question_visual", "difficulty").annotate(n=Count("pk"))
    for topic, kind, visual, difficulty, n in rows:
        item = result.setdefault(str(topic), {"total": 0, "types": {}, "difficulty": {}})
        key = type_bucket(kind, visual)
        item["total"] += n
        item["types"][key] = item["types"].get(key, 0) + n
        item["difficulty"][difficulty] = item["difficulty"].get(difficulty, 0) + n
    return result


@never_cache
@require_GET
def counts(request):
    try:
        data = {key: request.GET.get(key, "") for key in ("subject", "difficulty", "question_type")}
        data["chapters"] = request.GET.getlist("chapters")
        data["topics"] = request.GET.getlist("topics")
        query = query_for(data)
        if data["question_type"] == "graph":  # legacy graph-only filter: not in the shared table
            result = summary(query)
            untyped = query_for({**data, "question_type": ""})
            facets = untyped.aggregate(all=Count("pk"), **{
                kind.replace("-", "_"): Count("pk", filter=type_filter(kind)) for kind in COUNTED
            })
            result["type_counts"] = {kind: facets[kind.replace("-", "_")] for kind in COUNTED}
            result["scope_total"] = facets["all"]
            result["topics"] = {str(k): v for k, v in query.order_by().values_list("subtopic_id").annotate(n=Count("pk"))}
            result["topic_breakdown"] = topic_breakdown(untyped)
        else:
            # query_for validated the scope; the sums come from the shared table.
            from question_bank.bank_stats import scope_counts
            result = scope_counts(ids(data["topics"], "topic", 2000), data["question_type"], data["difficulty"])
        result["formats"] = [{"key": key, "label": label} for key, label in QUESTION_TYPES]
        return JsonResponse(result)
    except ValueError as exc:
        return error(str(exc))


def draw(pool, count):
    """Rotate chapters, then topics, redistributing automatically if a pool empties."""
    chapters = defaultdict(dict)
    for (chapter, topic), rows in pool.items():
        if rows:
            _rng.shuffle(rows)
            chapters[chapter][topic] = rows
    chapter_order = list(chapters)
    _rng.shuffle(chapter_order)
    topic_order = {chapter: list(chapters[chapter]) for chapter in chapter_order}
    for rows in topic_order.values():
        _rng.shuffle(rows)
    positions = defaultdict(int)
    picked = []
    while chapter_order and len(picked) < count:
        for chapter in chapter_order[:]:
            if len(picked) >= count:
                break
            topics = topic_order[chapter]
            if not topics:
                chapter_order.remove(chapter)
                continue
            index = positions[chapter] % len(topics)
            topic = topics[index]
            rows = chapters[chapter][topic]
            picked.append(rows.pop())
            if not rows:
                topics.pop(index)
            else:
                index += 1
            positions[chapter] = index
    return picked


@never_cache
@require_POST
def sample(request):
    try:
        data = json_body(request)
        count = number(data.get("count"), "Candidate count")
        mix = difficulty_counts(data, count)
        query = query_for(data)
        excluded = ids(data.get("exclude", []), "excluded question", MAX_IDS)
        if excluded:
            query = query.exclude(pk__in=excluded)
        quotas = data.get("quotas")
        if quotas is not None:
            legacy = isinstance(quotas, dict) and "graph" in quotas
            keys = (*(k for k in TYPES if k != "numerical"), "graph") if legacy else tuple(TYPES)
            if not isinstance(quotas, dict) or set(quotas) - set(keys):
                raise ValueError("Invalid question-type allocation.")
            quotas = {key: number(quotas.get(key, 0), "Type count", 0) for key in keys}
            # Older apps know no Numericals section: they stay with Standard MCQs.
            # Apps from before this release keep their old split exactly: graphs
            # apart from diagrams, and numericals inside Standard MCQs.
            group_of = (lambda k, v: v if v in ("diagram", "graph") else "mcq" if k == "numerical" else type_bucket(k, v)) if legacy else type_bucket
            if sum(quotas.values()) != count:
                raise ValueError("The question-type counts must add up to the candidate count.")
        # Keep only metadata/signatures; never load image blobs. Allocate by
        # family across all quotas, not merely by ID or a truncated reservoir.
        blocked = excluded_families(excluded)
        grouped = defaultdict(list)
        for row, family in candidate_rows(query):
            group = group_of(row[4], row[5]) if quotas is not None else "all"
            if family not in blocked and (quotas is None or quotas[group]):
                grouped[group].append((row, family))
        needed = quotas if quotas is not None else {"all": count}
        if data.get("difficulty") == "mixed":
            jobs = [group for group, n in needed.items() for _ in range(n)]
            picked = allocate_mixed(jobs, mix, {g:list(balanced(grouped[g])) for g in set(jobs)})
        else:
            pools = {group: list(islice(unique_candidates(balanced(grouped[group])), count))
                     for group, n in needed.items() if n}
            shortages = {group: {"requested": n, "available": len(pools[group])}
                         for group, n in needed.items() if n and len(pools[group]) < n}
            if shortages:
                names = {"all": "questions", "mcq": "Standard MCQs", "numerical": "Numericals", "assertion-reason": "Assertion–reason",
                         "statement": "Statement questions", "matching": "Match the following", "diagram": "Diagram questions", "graph": "Graph questions"}
                parts = [f"only {v['available']} different {names.get(g, g)} are available ({v['requested']} asked)" for g, v in shortages.items()]
                return error("For this selection " + "; ".join(parts) + ". Lower that count or add more chapters. "
                             "Questions that differ only in their numbers count once.", status=409, shortages=shortages)
            jobs = [group for group, n in needed.items() for _ in range(n)]
            chosen, failed = match_slots(jobs, pools)
            if chosen is None:
                return error("Not enough distinct question templates across the requested formats. Widen the syllabus or adjust the quotas.", status=409)
            picked = [chosen[i] for i in range(len(jobs))]
        # Reworded repeats: swap for a same-format, same-level alternative.
        from question_bank.similarity import guard_for, spread
        from question_bank.diversity import LazyStems
        stems = LazyStems().prefetch([row[0] for row in picked])
        group_for = (lambda row: group_of(row[4], row[5])) if quotas is not None else (lambda row: "all")
        families = {row[0]: family for rows in grouped.values() for row, family in rows}
        alternatives = lambda: [pair for rows in grouped.values() for pair in balanced(rows)]
        picked = spread(picked, alternatives, stems, guard_for(excluded), families,
                        same=lambda old, new: group_for(old) == group_for(new) and old[3] == new[3])
        _rng.shuffle(picked)
        chapter_ids = {row[1] for row in picked}
        topic_ids = {row[2] for row in picked}
        chapter_map = {x.pk: x for x in Chapter.objects.filter(pk__in=chapter_ids)}
        topic_map = dict(Subtopic.objects.filter(pk__in=topic_ids).values_list("id", "name"))
        # Small heap column only: never touches the large structured JSON.
        seconds = dict(Question.objects.filter(pk__in=[row[0] for row in picked]).values_list("pk", "solve_seconds"))
        questions = []
        for pk, chapter, topic, difficulty, kind, visual in picked:
            ch = chapter_map[chapter]
            questions.append({"id": pk, "subject": ch.get_subject_display(), "chapter": ch.name,
                              "chapter_id": chapter, "level": ch.level, "subtopic": topic_map[topic],
                              "topic_id": topic, "difficulty": difficulty, "kind": kind, "visual": visual,
                              "solve_seconds": seconds.get(pk)})
        return JsonResponse({"questions": questions, "count": len(questions)})
    except ValueError as exc:
        return error(str(exc))


def serialize(row):
    from paper_builder.views import inline_preview
    return {"id": row.pk, "subject": row.subtopic.chapter.get_subject_display(),
            "chapter": row.subtopic.chapter.name, "level": row.subtopic.chapter.level,
            "subtopic": row.subtopic.name, "difficulty": row.difficulty,
            "kind": row.question_kind, "visual": row.question_visual, "solve_seconds": getattr(row, "solve_seconds", None),
            "answer": row.correct_option, "preview": inline_preview(row.structured),
            "image": reverse("question-asset", args=[row.pk, "question"]),
            "hint": reverse("question-asset", args=[row.pk, "hint"]) if row.hint or row.structured else None}


@never_cache
@require_GET
def details(request):
    try:
        wanted = ids(request.GET.getlist("ids"), "question", 12)
        if not wanted:
            raise ValueError("Choose questions to preview.")
        rows = Question.objects.filter(pk__in=wanted, active=True).select_related("subtopic__chapter").in_bulk()
        questions, failed = [], []
        for pk in wanted:
            if pk not in rows:
                failed.append({"id": pk, "error": "This question is no longer published."})
                continue
            try:
                questions.append(serialize(rows[pk]))
            except (ValueError, KeyError, TypeError, RuntimeError) as exc:
                failed.append({"id": pk, "error": "The preview could not render. Please report this question."})
        return JsonResponse({"questions": questions, "failed": failed})
    except ValueError as exc:
        return error(str(exc))


@never_cache
@require_POST
def report(request):
    try:
        data = json_body(request)
        question_id = number(data.get("question_id"), "Question ID", 1, 2**63 - 1)
        category = data.get("category")
        if category not in dict(CorrectionReport._meta.get_field("category").choices):
            raise ValueError("Select what needs correction.")
        note = data.get("note")
        if not isinstance(note, str) or not 10 <= len(note.strip()) <= 2000:
            raise ValueError("Describe the correction in 10–2,000 characters.")
        row = get_object_or_404(Question.objects.select_related("subtopic__chapter"), pk=question_id, active=True)
        if not request.session.session_key:
            request.session.create()
        key = salted_hmac("ojas.correction-report", request.session.session_key).hexdigest()
        recent = CorrectionReport.objects.filter(session_key=key, created_at__gte=timezone.now() - timedelta(hours=1))
        if recent.count() >= 20:
            return error("You have sent 20 reports this hour. Please try again later.", 429)
        duplicate = recent.filter(question=row, category=category, note=note.strip()).first()
        if duplicate:
            return JsonResponse({"id": duplicate.pk, "message": "This correction has already been recorded."})
        content = row.structured if isinstance(row.structured, dict) else {}
        options = content.get("options", [])
        options = options if isinstance(options, list) else []
        snapshot = {"subject": row.subtopic.chapter.get_subject_display(), "chapter": row.subtopic.chapter.name,
                    "subtopic": row.subtopic.name, "answer": row.correct_option,
                    "stem": str(content.get("stem", ""))[:20000],
                    "options": [str(option)[:5000] for option in options[:4]], "hint": str(content.get("hint", ""))[:20000]}
        item = CorrectionReport.objects.create(question=row, category=category, note=note.strip(), snapshot=snapshot,
                                               session_key=key, reporter=request.user if request.user.is_authenticated else None)
        return JsonResponse({"id": item.pk, "message": "Correction sent for review. The bank question has not been changed."}, status=201)
    except ValueError as exc:
        return error(str(exc))
