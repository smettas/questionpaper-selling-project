"""Premium builder helpers for the native app: recent-paper memory.

Every exported paper is remembered per teacher (PaperUsage). The app can then
ask for "fresh questions only" (skip what this teacher used recently) and can
reopen a past paper as a new draft. Nothing here changes the question bank.
"""
import json
from datetime import timedelta

from django.http import JsonResponse
from django.utils import timezone

from question_bank.models import Question
from syllabus_builder.models import PaperUsage

RECENT_DAYS = 120
RECENT_PAPERS = 20
RECENT_CAP = 6000


def recent_ids(user):
    """Question IDs from this teacher's recent papers, newest first."""
    since = timezone.now() - timedelta(days=RECENT_DAYS)
    seen = {}
    for ids in PaperUsage.objects.filter(owner=user, created_at__gte=since).values_list("question_ids", flat=True)[:RECENT_PAPERS]:
        for pk in ids or ():
            if type(pk) is int:
                seen.setdefault(pk, None)
        if len(seen) >= RECENT_CAP:
            break
    return list(seen)[:RECENT_CAP]


def with_fresh(data, user, key):
    """Copy of `data` with recent IDs added under `key`, or None if nothing to add."""
    if not data.pop("avoid_recent", False):
        return None
    recent = recent_ids(user)
    if not recent:
        return None
    fresh = dict(data)
    current = fresh.get(key) if isinstance(fresh.get(key), list) else []
    fresh[key] = list(dict.fromkeys([*current, *recent]))[:10000]
    return fresh


def run_fresh(request, data, key, call):
    """Try with recent questions skipped; if the syllabus is too small, fall
    back to the ordinary request and tell the app some questions repeat."""
    fresh = with_fresh(data, request.user, key)
    if fresh is not None:
        response = call(fresh)
        if response.status_code == 200:
            payload = json.loads(response.content)
            payload["fresh"] = "all"
            return JsonResponse(payload)
        response = call(data)
        if response.status_code == 200:
            payload = json.loads(response.content)
            payload["fresh"] = "partial"
            payload["fresh_note"] = "Not enough unused questions in this syllabus, so some come from your recent papers."
            return JsonResponse(payload)
        return response
    return call(data)


def record(user, post, ids, sets=1):
    """Remember an exported paper. Failures never block the export."""
    try:
        subjects = sorted(set(Question.objects.filter(pk__in=ids).values_list("subtopic__chapter__subject", flat=True)))
        PaperUsage.objects.create(owner=user, title=(post.get("title") or "")[:120],
                                  institution=(post.get("institution") or "")[:120],
                                  question_ids=list(ids), subjects=subjects, sets=sets)
    except Exception:  # history is a convenience; the files are already built
        pass


def history(user):
    rows = PaperUsage.objects.filter(owner=user)[:30]
    return JsonResponse({"papers": [{
        "id": row.pk, "title": row.title, "institution": row.institution, "total": len(row.question_ids),
        "subjects": row.subjects, "sets": row.sets, "created": row.created_at.isoformat(),
    } for row in rows], "recent_questions": len(recent_ids(user))})


def reuse(user, pk):
    row = PaperUsage.objects.filter(owner=user, pk=pk).first()
    if row is None:
        raise ValueError("This paper is no longer in your history.")
    found = Question.objects.filter(active=True, pk__in=row.question_ids).select_related("subtopic__chapter").in_bulk()
    questions = []
    for qid in row.question_ids:
        q = found.get(qid)
        if q is None:
            continue
        ch = q.subtopic.chapter
        questions.append({"id": q.pk, "subject": ch.get_subject_display(), "chapter": ch.name, "chapter_id": ch.pk,
                          "level": ch.level, "subtopic": q.subtopic.name, "topic_id": q.subtopic_id,
                          "difficulty": q.difficulty, "kind": q.question_kind, "visual": q.question_visual,
                          "solve_seconds": q.solve_seconds})
    return JsonResponse({"title": row.title, "institution": row.institution, "questions": questions,
                         "missing": len(row.question_ids) - len(questions)})
