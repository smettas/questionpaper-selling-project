import json
from base64 import b64encode
from io import BytesIO

from django import forms
from django.db.models import Exists, OuterRef
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST
from PIL import Image

from question_bank.models import Chapter, Question, Subtopic
from question_bank.question_types import QUESTION_TYPES

from .pdf import build_pdf
from .structured import MATH, SCRIPT, equation_svg, normalize_math
from .word import build_word


class PaperDetails(forms.Form):
    option_layout = forms.ChoiceField(choices=[(v, v) for v in ("one", "two", "four")], required=False)
    page_columns = forms.ChoiceField(choices=[(v, v) for v in ("one", "two")], required=False)
    arrangement = forms.ChoiceField(choices=[(v, v) for v in ("separate", "combined", "paired")], required=False)
    output_format = forms.ChoiceField(choices=[(v, v) for v in ("pdf", "docx", "both")], required=False)
    watermark = forms.CharField(max_length=80, required=False)
    institution = forms.CharField(max_length=120, required=False)
    title = forms.CharField(max_length=120, required=False)
    date = forms.DateField(input_formats=["%Y-%m-%d"], required=False)
    start_number = forms.IntegerField(min_value=1, max_value=9999, required=False)
    end_number = forms.IntegerField(min_value=1, max_value=9999, required=False)
    marks = forms.IntegerField(min_value=1, max_value=10000, required=False)
    duration = forms.IntegerField(min_value=1, max_value=1440, required=False)
    sets = forms.IntegerField(min_value=1, max_value=4, required=False)
    shuffle_options = forms.BooleanField(required=False)
    instructions = forms.CharField(max_length=1500, required=False)
    omr = forms.BooleanField(required=False)
    answer_grid = forms.BooleanField(required=False)


@never_cache
@require_GET
def builder(request):
    published = Question.objects.filter(active=True)
    chapters = list(Chapter.objects.filter(
        Exists(published.filter(subtopic__chapter_id=OuterRef("pk"))), track=""
    ).values("id", "subject", "level", "name"))
    from question_bank.chapter_order import order_chapters
    chapters = order_chapters(chapters)
    topics = list(Subtopic.objects.filter(
        Exists(published.filter(subtopic_id=OuterRef("pk"))), chapter__track=""
    ).values("id", "chapter_id", "name"))
    return render(request, "paper_builder/index.html", {
        "question_types": QUESTION_TYPES,
        "catalog": {"chapters": chapters, "topics": topics},
    })


def preview_tokens(value):
    tokens = []
    for part in MATH.split(normalize_math(value)):
        if MATH.fullmatch(part):
            tokens.append(["math", b64encode(equation_svg(part[2:-2])).decode("ascii"), part[2:-2]])
            continue
        for chunk in SCRIPT.split(part):
            for tag in ("sub", "sup"):
                if chunk.startswith(f"<{tag}>") and chunk.endswith(f"</{tag}>"):
                    tokens.append([tag, chunk[len(tag) + 2:-len(tag) - 3]])
                    break
            else:
                if chunk:
                    tokens.append(["text", chunk])
    return tokens


def inline_preview(content):
    if not content:
        return None
    from .table_rows import content_rows
    result = {
        "stem": preview_tokens(content["stem"]),
        "options": [preview_tokens(option) for option in content["options"]],
        "hint": preview_tokens(content["hint"]),
        "diagrams": content["diagrams"],
    }
    for field in ("stem", "hint"):
        parts = list(content_rows(content[field]))
        if any(isinstance(part, list) for part in parts):
            result[field + "_rows"] = [
                {"type": "table", "rows": [[preview_tokens(cell) for cell in row] for row in part]}
                if isinstance(part, list) else {"type": "paragraph", "tokens": preview_tokens(part)}
                for part in parts
            ]
    return result


@require_GET
def browse_questions(request):
    subjects = dict(Chapter.Subject.choices)
    subject = request.GET.get("subject", "")
    difficulty = request.GET.get("difficulty", "")
    if subject not in subjects or difficulty not in ("", *Question.Difficulty.values):
        return JsonResponse({"error": "Choose a subject and difficulty."}, status=400)
    query = Question.objects.filter(active=True, subtopic__chapter__subject=subject)
    if difficulty:
        query = query.filter(difficulty=difficulty)
    for key, field in (("chapter", "subtopic__chapter_id"), ("topic", "subtopic_id")):
        value = request.GET.get(key)
        if value:
            if not value.isascii() or not value.isdecimal() or len(value) > 18:
                return JsonResponse({"error": "Invalid filter."}, status=400)
            query = query.filter(**{field: int(value)})
    question_type = request.GET.get("question_type", "")
    from question_bank.question_types import ACCEPTED_TYPES, type_filter
    if question_type and question_type not in ACCEPTED_TYPES:
        return JsonResponse({"error": "Invalid question type."}, status=400)
    if question_type:
        query = query.filter(type_filter(question_type))
    from question_bank.browse import diverse_page
    try:
        page, raw_count = diverse_page(query, request, 12)
    except ValueError as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    paginator = page.paginator
    return JsonResponse({
        "count": paginator.count, "raw_count": raw_count, "page": page.number, "pages": paginator.num_pages,
        "questions": [{
            "id": row.pk, "subject": subjects[subject], "answer": row.correct_option,
            "preview": inline_preview(row.structured),
            "image": reverse("question-asset", args=[row.pk, "question"]),
            "hint": reverse("question-asset", args=[row.pk, "hint"]) if row.hint or row.structured else None,
        } for row in page],
    })


@require_GET
def question_asset(request, pk, kind):
    question = get_object_or_404(Question, pk=pk, active=True)
    if question.structured and kind in ("question", "hint"):
        details = dict(title="", institution="", logo=None, date=None, marks=None, duration=None, start_number=1)
        return HttpResponse(build_pdf(details, [("Preview", [question])], answer_key=kind == "hint", preview=True),
                            content_type="application/pdf")
    asset = {"question": question.artwork, "hint": question.hint}.get(kind)
    if not asset:
        raise Http404
    return FileResponse(asset.open("rb"), content_type="image/webp")


# OJAS_FACULTY_EXPORT
from faculty_studio.exporting import meter_export

@require_POST
@meter_export
def download(request):
    form = PaperDetails(request.POST)
    if not form.is_valid():
        return HttpResponse(" ".join(f"{field.replace('_', ' ').capitalize()}: {' '.join(errors)}"
                                     for field, errors in form.errors.items()),
                            status=400, content_type="text/plain")
    details = {**form.cleaned_data, "logo": None}
    details["start_number"] = details["start_number"] or 1
    try:
        ids = json.loads(request.POST.get("question_ids", "[]"))
        if (not isinstance(ids, list) or not 1 <= len(ids) <= 300
                or any(type(pk) is not int or not 1 <= pk < 2**63 for pk in ids)
                or len(set(ids)) != len(ids)):
            raise ValueError("Pick between 1 and 300 distinct questions.")
        logo = request.FILES.get("logo")
        if logo:
            if logo.size > 2_000_000:
                raise ValueError("Logo must be under 2 MB.")
            try:
                with Image.open(logo) as image:
                    if image.format not in ("PNG", "JPEG", "WEBP") or max(image.size) > 4096:
                        raise ValueError("Use a PNG, JPEG or WebP logo up to 4096 pixels per side.")
                    image.thumbnail((600, 300))
                    buffer = BytesIO()
                    image.convert("RGBA").save(buffer, "PNG")
                    details["logo"] = buffer.getvalue()
            except (OSError, Image.DecompressionBombError) as exc:
                raise ValueError("The logo could not be opened.") from exc

        rows = Question.objects.filter(active=True).select_related("subtopic__chapter").in_bulk(ids)
        if len(rows) != len(ids):
            raise ValueError("A selected question is no longer available. Refresh and pick again.")
        total = len(ids)
        last_number = details["start_number"] + total - 1
        if last_number > 9999:
            raise ValueError("The last question number must be 9999 or lower.")
        if not request.POST.get("studio_draft_id") and details["end_number"] is not None and details["end_number"] != last_number:
            raise ValueError(f"{total} questions starting at {details['start_number']} must end at {last_number}.")
        by_subject = {subject: [] for subject in Chapter.Subject.values}
        for pk in ids:
            question = rows[pk]
            by_subject[question.subtopic.chapter.subject].append(question)
        selected = [(label, by_subject[subject]) for subject, label in Chapter.Subject.choices
                    if by_subject[subject]]
        # OJAS_TEST_PATTERN_EXPORT
        from test_patterns.exporting import prepare_export
        details, selected = prepare_export(request, details, ids, rows, selected)
        from faculty_studio.exporting import prepare_sections
        details, selected = prepare_sections(request, details, ids, rows, selected)
    except (ValueError, TypeError) as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain")

    arrangement = details["arrangement"] or "separate"
    output_format = details["output_format"] or "pdf"
    modes = [("question", "Question Paper"), ("answer", "Answer Key")] if arrangement == "separate" else [
        (arrangement, "Question Paper and Answers" if arrangement == "combined" else "Questions with Answers")]
    files = []
    # OJAS_PAPER_SETS: one paper, up to four shuffled versions (A-D).
    from .paper_sets import build_sets, instruction_lines
    count = details.get("sets") or 1
    versions = build_sets(selected, count, bool(details.get("shuffle_options"))) if count > 1 else [("", selected)]
    lines = instruction_lines(details.get("instructions"))
    try:
        for letter, chosen in versions:
            version = {**details, "instruction_lines": lines}
            if letter:
                version["title"] = f"{details['title'] or 'Question Paper'} · Set {letter}"[:160]
            for mode, title in modes:
                current = {**version, "instruction_lines": []} if mode == "answer" else version
                name = f"Set {letter} - {title}" if letter else title
                if output_format in ("pdf", "both"):
                    files.append({"name": f"{name}.pdf", "type": "application/pdf",
                                  "data": b64encode(build_pdf(current, chosen, mode=mode)).decode("ascii")})
                if output_format in ("docx", "both"):
                    files.append({"name": f"{name}.docx",
                                  "type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                                  "data": b64encode(build_word(current, chosen, mode)).decode("ascii")})
            # OJAS_OMR: a bubble sheet for students and a filled grid for the teacher.
            from .omr import build_omr
            prefix = f"Set {letter} - " if letter else ""
            if details.get("omr"):
                files.append({"name": f"{prefix}OMR Sheet.pdf", "type": "application/pdf",
                              "data": b64encode(build_omr(version, chosen)).decode("ascii")})
            if details.get("answer_grid"):
                files.append({"name": f"{prefix}Answer Grid.pdf", "type": "application/pdf",
                              "data": b64encode(build_omr(version, chosen, answers=True)).decode("ascii")})
    except ValueError as exc:
        return HttpResponse(str(exc), status=400, content_type="text/plain")
    response = JsonResponse({"files": files})
    response["Cache-Control"] = "no-store"
    return response
