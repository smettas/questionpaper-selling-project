"""Mobile endpoints for students: /api/mobile/v1/student-<action>/."""
import hashlib
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core import signing
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Sum
from django.http import JsonResponse
from django.utils import timezone

from . import engine, series
from .models import Attempt, Enquiry, GrandTest, Promo, StudentProfile

PAGE = 10


def fail(message, status=400):
    return JsonResponse({"error": str(message)}, status=status)


def is_student(user):
    return StudentProfile.objects.filter(user_id=user.pk).exists()


def role_of(user):
    return "student" if is_student(user) else "teacher"


def limited(request, label, limit, seconds=900):
    key = "student-rate:" + hashlib.sha256((label + request.META.get("REMOTE_ADDR", "")).encode()).hexdigest()
    n = cache.get(key, 0)
    if n >= limit:
        raise ValueError("Too many requests. Please wait a few minutes.")
    cache.set(key, n + 1, seconds)


def register(request, data):
    from native_api.views import AUTH_SALT, MAX_AGE
    from django.core.validators import validate_email
    from django.contrib.auth.validators import UnicodeUsernameValidator
    limited(request, "register", 10)
    fields = {k: data.get(k, "") for k in ("name", "username", "password", "email", "exam", "phone")}
    fields["exam"] = fields["exam"] or "neet"
    if not all(isinstance(v, str) for v in fields.values()):
        raise ValueError("Fill in every field.")
    name, username, email = fields["name"].strip(), fields["username"].strip(), fields["email"].strip().casefold()
    phone = re.sub(r"[^\d+]", "", fields["phone"])[:15]
    if not 2 <= len(name) <= 150:
        raise ValueError("Enter your full name.")
    if not 3 <= len(username) <= 150:
        raise ValueError("Choose a username of at least 3 characters.")
    if len(fields["password"]) < 8 or len(fields["password"]) > 128:
        raise ValueError("Use a password with at least 8 characters.")
    engine.exam_of(fields["exam"])
    try:
        UnicodeUsernameValidator()(username)
        if not email:
            raise ValueError("Email is required.")
        validate_email(email)
        user = get_user_model()(username=username, first_name=name, email=email)
        validate_password(fields["password"], user)
    except ValidationError as exc:
        raise ValueError(" ".join(exc.messages))
    try:
        with transaction.atomic():
            model = get_user_model()
            if model.objects.filter(email__iexact=email).exists():
                raise ValueError("This email already has an account. Sign in instead.")
            if model.objects.filter(username__iexact=username).exists():
                raise ValueError("That username is taken. Try another.")
            user.set_password(fields["password"])
            user.save()
            StudentProfile.objects.create(user=user, exam=fields["exam"], phone=phone)
    except IntegrityError:
        raise ValueError("That username or email is already registered.")
    token = signing.dumps({"uid": user.pk, "auth": user.get_session_auth_hash()}, salt=AUTH_SALT)
    return JsonResponse({"token": token, "expires_in": MAX_AGE, "name": name, "account_id": user.pk, "role": "student"})


def profile_for(user):
    profile = StudentProfile.objects.filter(user=user).first()
    if profile is None:
        raise PermissionError("This is a teacher account. Open the Teacher dashboard.")
    return profile


def grand_lists(user, exam):
    now = timezone.now()
    tests = list(GrandTest.objects.filter(published=True, exam=exam).exclude(question_ids=[])
                 .annotate(joined=Count("attempts")).order_by("starts_at")[:60])
    mine = {a.grand_id: a for a in Attempt.objects.filter(owner=user, grand_id__in=[t.pk for t in tests])}
    out = {"live": [], "upcoming": [], "finished": []}
    for t in tests:
        a = mine.get(t.pk)
        row = {"id": t.pk, "title": t.title, "subject": engine.SUBJECT_LABEL.get(t.subject, ""),
               "starts_at": t.starts_at.isoformat(), "ends_at": t.ends_at.isoformat(),
               "minutes": t.duration_minutes, "count": len(t.question_ids),
               "participants": t.joined,
               "attempt": str(a.pk) if a else None, "submitted": bool(a and a.submitted)}
        state = "upcoming" if now < t.starts_at else "live" if now < t.ends_at else "finished"
        out[state].append(row)
    out["finished"].reverse()
    return out


def home(user, profile):
    exam = profile.exam
    recent = [engine.summary(a) for a in user.attempts.filter(submitted=True).order_by("-submitted_at")[:5]]
    sums = user.attempts.filter(submitted=True).aggregate(tests=Count("pk"), correct=Sum("correct"), wrong=Sum("wrong"), seconds=Sum("seconds"))
    totals = {"tests": sums["tests"], "answered": (sums["correct"] or 0) + (sums["wrong"] or 0),
              "correct": sums["correct"] or 0, "seconds": sums["seconds"] or 0}
    rows = engine.recent_rows(user)
    stats = engine.chapter_stats(user, rows=rows)
    strong = sorted(((c / a, a, sub, ch) for (sub, ch), (c, a) in stats.items() if a >= 4), reverse=True)[:3]
    today = timezone.localdate().isoformat()
    daily = user.attempts.filter(kind="daily", exam=exam, spec__date=today).first()
    grand = grand_lists(user, exam)
    promos = [{"id": p.pk, "kind": p.kind, "title": p.title, "subtitle": p.subtitle, "badge": p.badge,
               "points": [x.strip() for x in p.points.split("|") if x.strip()][:3], "theme": p.theme,
               "cta": p.cta, "link": p.link}
              for p in Promo.objects.filter(active=True, audience__in=["student", "all"])[:12]]
    return JsonResponse({
        "name": user.get_full_name() or user.get_username(), "exam": exam, "phone": profile.phone,
        "exams": {k: {"label": v["label"], "subjects": v["subjects"], "right": v["right"], "wrong": v["wrong"]} for k, v in engine.EXAMS.items()},
        "totals": {**totals, "accuracy": round(100 * totals["correct"] / totals["answered"]) if totals["answered"] else 0},
        "streak": engine.streak(user), "recent": recent,
        "weak": engine.weak_chapters(user, exam, stats=stats),
        "strong": [{"subject": s, "chapter": ch, "accuracy": round(acc * 100)} for acc, a, s, ch in strong],
        "mistakes": len(engine.wrong_ids(user, 200, rows=rows)),
        "daily": engine.summary(daily) if daily else None,
        "grand": {"live": grand["live"][:3], "upcoming": grand["upcoming"][:3], "live_count": len(grand["live"]), "upcoming_count": len(grand["upcoming"])},
        "promos": promos,
    })


def attempt_for(user, value):
    try:
        attempt = Attempt.objects.filter(pk=value, owner=user).select_related("grand").first()
    except (ValueError, ValidationError):
        attempt = None
    if attempt is None:
        raise LookupError("Test not found.")
    return attempt


def questions(attempt, start, with_answers):
    from native_api.views import serialize
    from question_bank.models import Question
    if type(start) is not int or start < 0:
        raise ValueError("Invalid position.")
    wanted = attempt.question_ids[start:start + PAGE]
    rows = Question.objects.filter(pk__in=wanted).select_related("subtopic__chapter").in_bulk()
    out = []
    for i, pk in enumerate(wanted):
        row = rows.get(pk)
        if row is None:
            out.append({"id": pk, "missing": True, "position": start + i})
            continue
        try:
            item = serialize(row)
        except (ValueError, KeyError, TypeError, RuntimeError):
            out.append({"id": pk, "missing": True, "position": start + i})
            continue
        item["position"] = start + i
        if not with_answers:
            item.pop("answer", None)
            item.pop("hint_blocks", None)
            item["diagrams"] = [d for d in item["diagrams"] if d["placement"] == "question"]
        else:
            item["answer"] = attempt.answer_key.get(str(pk))
            item["chosen"] = attempt.answers.get(str(pk))
        out.append(item)
    return out


def handle(request, action, data):
    """Called by native_api.views.endpoint with request.user set (except register)."""
    user = request.user
    method = request.method
    if action == "register":
        return register(request, data)
    profile = profile_for(user)
    if action == "home" and method == "GET":
        return home(user, profile)
    if action == "profile" and method == "POST":
        if "exam" in data:
            engine.exam_of(data["exam"])
            profile.exam = data["exam"]
        if isinstance(data.get("phone"), str):
            profile.phone = re.sub(r"[^\d+]", "", data["phone"])[:15]
        if isinstance(data.get("name"), str) and 2 <= len(data["name"].strip()) <= 150:
            user.first_name, user.last_name = data["name"].strip(), ""
            user.save(update_fields=["first_name", "last_name"])
        profile.save()
        return JsonResponse({"ok": True, "exam": profile.exam})
    if action == "start" and method == "POST":
        limited(request, "start:" + str(user.pk), 60, 3600)
        mode = data.get("mode")
        exam = data.get("exam") or profile.exam
        if mode == "daily":
            today = timezone.localdate().isoformat()
            existing = user.attempts.filter(kind="daily", exam=exam, spec__date=today).first()
            if existing:
                return JsonResponse(engine.summary(existing))
            built = engine.build_daily(user, exam)
        elif mode == "mock":
            built = engine.build_mock(user, {**data, "exam": exam})
        elif mode == "weak":
            built = engine.build_weak(user, exam)
        elif mode == "replay":
            built = engine.build_replay(user, exam)
        elif mode == "series":
            key, number = data.get("key"), data.get("n")
            if not isinstance(key, str) or type(number) is not int:
                raise ValueError("Choose a test.")
            mine = [a for a in user.attempts.filter(kind="series", exam=exam).order_by("-created_at")[:400]
                    if a.spec.get("series") == key and a.spec.get("n") == number]
            if mine and (not mine[0].submitted or not data.get("retake")):
                return JsonResponse(engine.summary(mine[0]))
            built = series.build(exam, key, number)
        elif mode == "custom":
            built = engine.build_custom(user, {**data, "exam": exam})
        else:
            raise ValueError("Choose a test type.")
        return JsonResponse(engine.summary(engine.create_attempt(user, built)), status=201)
    if action == "series" and method == "GET":
        exam = request.GET.get("exam") or profile.exam
        engine.exam_of(exam)
        version = series.public_version(series.index()[0])
        body = {"version": version, "progress": series.progress(user, exam)}
        if request.GET.get("v") != version + ":" + exam:
            body["catalogue"] = series.catalogue(exam)
        return JsonResponse(body)
    if action == "outline" and method == "GET":
        exam = request.GET.get("exam") or profile.exam
        engine.exam_of(exam)
        first = request.GET.get("from", "1")
        version = series.public_version(series.index()[0])
        return JsonResponse({"version": version, "tests": series.outline(exam, request.GET.get("key", ""), int(first) if first.isdecimal() else 1)})
    if action == "questions" and method == "GET":
        attempt = attempt_for(user, request.GET.get("id"))
        start = int(request.GET.get("start", "0")) if request.GET.get("start", "0").isdecimal() else -1
        review = request.GET.get("review") == "1"
        if review and not attempt.submitted:
            raise ValueError("Submit the test to see answers.")
        if attempt.grand_id and review and timezone.now() < attempt.grand.ends_at:
            raise ValueError("Solutions open when the grand test closes.")
        return JsonResponse({"questions": questions(attempt, start, review), "count": len(attempt.question_ids)})
    if action == "submit" and method == "POST":
        with transaction.atomic():
            attempt = Attempt.objects.select_for_update().filter(pk=data.get("id"), owner=user).first()
            if attempt is None:
                raise LookupError("Test not found.")
            if not attempt.submitted:
                engine.score(attempt, data.get("answers", {}), data.get("times", {}), data.get("seconds", 0))
        return JsonResponse(engine.result(attempt))
    if action == "result" and method == "GET":
        attempt = attempt_for(user, request.GET.get("id"))
        if not attempt.submitted:
            return JsonResponse(engine.summary(attempt))
        return JsonResponse(engine.result(attempt))
    if action == "attempts" and method == "GET":
        page = request.GET.get("page", "0")
        page = int(page) if page.isdecimal() else 0
        rows = user.attempts.order_by("-created_at")[page * 20:page * 20 + 21]
        rows = list(rows)
        return JsonResponse({"attempts": [engine.summary(a) for a in rows[:20]], "more": len(rows) > 20})
    if action == "grand" and method == "GET":
        exam = request.GET.get("exam") or profile.exam
        engine.exam_of(exam)
        return JsonResponse(grand_lists(user, exam))
    if action == "grand-start" and method == "POST":
        test = GrandTest.objects.filter(pk=data.get("id") if type(data.get("id")) is int else 0, published=True).first()
        if test is None:
            raise LookupError("Grand test not found.")
        now = timezone.now()
        existing = Attempt.objects.filter(owner=user, grand=test).first()
        if existing:
            return JsonResponse(engine.summary(existing))
        if now < test.starts_at:
            raise ValueError("This grand test has not started yet.")
        if now >= test.ends_at:
            raise ValueError("This grand test has closed. You can see the toppers in Finished.")
        remaining = int((test.ends_at - now).total_seconds())
        built = {"kind": "grand", "exam": test.exam, "title": test.title, "ids": test.question_ids,
                 "time_limit": min(test.duration_minutes * 60, remaining), "spec": {"grand": test.pk}}
        try:
            attempt = engine.create_attempt(user, built, grand=test)
        except IntegrityError:
            attempt = Attempt.objects.get(owner=user, grand=test)
        return JsonResponse(engine.summary(attempt), status=201)
    if action == "leaders" and method == "GET":
        test = GrandTest.objects.filter(pk=request.GET.get("id") if str(request.GET.get("id", "")).isdecimal() else 0, published=True).first()
        if test is None:
            raise LookupError("Grand test not found.")
        if timezone.now() < test.ends_at:
            raise ValueError("Ranks open when the grand test closes.")
        top = test.attempts.filter(submitted=True).order_by("-score", "seconds").select_related("owner")[:20]
        return JsonResponse({"leaders": [{"rank": i + 1, "name": (a.owner.get_full_name() or a.owner.get_username())[:40],
                                          "score": a.score, "max_score": a.max_score, "me": a.owner_id == user.pk}
                                         for i, a in enumerate(top)]})
    if action == "enquire" and method == "POST":
        limited(request, "enquire:" + str(user.pk), 10, 3600)
        phone = re.sub(r"[^\d+]", "", str(data.get("phone", "")))[:15]
        if len(phone.lstrip("+")) < 10:
            raise ValueError("Enter a 10-digit mobile number.")
        promo = Promo.objects.filter(pk=data.get("promo") if type(data.get("promo")) is int else 0).first()
        message = data.get("message", "")
        Enquiry.objects.create(user=user, promo=promo, phone=phone, message=message.strip()[:300] if isinstance(message, str) else "")
        if not profile.phone:
            profile.phone = phone
            profile.save(update_fields=["phone"])
        return JsonResponse({"ok": True, "message": "Thank you! Our team will call you soon."}, status=201)
    return fail("Unknown student action.", 404)


def endpoint(request, action, data):
    try:
        return handle(request, action, data)
    except PermissionError as exc:
        return fail(exc, 403)
    except LookupError as exc:
        return fail(exc, 404)
    except (ValueError, TypeError) as exc:
        return fail(exc)
