"""Import exam-level questions (PUC / KCET / NEET / JEE) from a JSON file.

    python manage.py import_level_bank file.json --dry-run
    python manage.py import_level_bank file.json --publish

File shape:
    {"subject": "chemistry", "class": 11, "track": "kcet",
     "chapter": "Some Basic Concepts of Chemistry",
     "questions": [{"topic": "Mole concept", "type": "mcq", "stem": "...",
                    "options": ["...", "...", "...", "..."], "answer": 2, "hint": "..."}]}

Every question is checked before anything is saved: four distinct options,
an answer from 1 to 4, a worked hint, valid maths, and no repeated or
reworded question within the level chapter.

Version 2 files ("version": 2, the OJAS ONE four-level brief) also give, for
every question: "subtopic", "kp" (key-point ids from the chapter map file),
"cognitive", "difficulty", "seconds" (estimated solving time of an average
student), "steps" (reasoning steps) and "key_point" (the learning point,
shown after the explanation). All questions are original practice questions
("source": "original"); no previous-year reference is claimed.

    python manage.py import_level_bank file.json --publish --update
refreshes the explanation and metadata of questions already imported.
"""
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from paper_builder.structured import validate_content
from question_bank.models import Chapter, Question, Subtopic
from question_bank.question_types import classify_question
from question_bank.similarity import Guard
from .import_paper import reuse_named_entry

TRACKS = ("puc", "kcet", "neet", "jee")
DIFFICULTY = {"puc": "easy", "kcet": "moderate", "neet": "hard", "jee": "hard"}
TYPES = ("mcq", "numerical", "statement", "assertion-reason", "matching")
COGNITIVE = ("recall", "understanding", "application", "analysis", "problem-solving")
LEVELS = ("easy", "moderate", "hard")


def check_v2(q):
    """Metadata the four-level brief asks for on every question."""
    for key in ("subtopic", "key_point"):
        if not isinstance(q.get(key), str) or len(q[key].strip()) < 3:
            raise ValueError(f"missing {key}")
    if not isinstance(q.get("kp"), list) or not q["kp"] or not all(isinstance(k, str) and k for k in q["kp"]):
        raise ValueError("kp must list key-point ids")
    if q.get("cognitive") not in COGNITIVE:
        raise ValueError(f"cognitive must be one of {', '.join(COGNITIVE)}")
    if q.get("difficulty") not in LEVELS:
        raise ValueError("difficulty must be easy, moderate or hard")
    if type(q.get("seconds")) is not int or not 10 <= q["seconds"] <= 600:
        raise ValueError("seconds must be a whole number from 10 to 600")
    if type(q.get("steps")) is not int or not 1 <= q["steps"] <= 12:
        raise ValueError("steps must be a whole number from 1 to 12")


def norm(text):
    return " ".join(str(text).split()).casefold()


def check(data):
    if not isinstance(data, dict):
        raise ValueError("The file must hold one object.")
    subject, level, track = data.get("subject"), data.get("class"), data.get("track")
    if subject not in Chapter.Subject.values or level not in (11, 12) or track not in TRACKS:
        raise ValueError("Give subject, class (11 or 12) and track (puc, kcet, neet or jee).")
    chapter = data.get("chapter")
    if not isinstance(chapter, str) or not chapter.strip():
        raise ValueError("Give the chapter name.")
    rows = data.get("questions")
    if not isinstance(rows, list) or not rows:
        raise ValueError("Give at least one question.")
    problems = []
    for i, q in enumerate(rows, 1):
        where = f"Q{i}"
        try:
            if not isinstance(q, dict):
                raise ValueError("not an object")
            if q.get("type") not in TYPES:
                raise ValueError(f"type must be one of {', '.join(TYPES)}")
            for key in ("topic", "stem", "hint"):
                if not isinstance(q.get(key), str) or len(q[key].strip()) < (3 if key == "topic" else 12):
                    raise ValueError(f"missing or too short {key}")
            options = q.get("options")
            if not isinstance(options, list) or len(options) != 4 or not all(isinstance(o, str) and o.strip() for o in options):
                raise ValueError("needs exactly four options")
            if len({norm(o) for o in options}) != 4:
                raise ValueError("options repeat")
            if type(q.get("answer")) is not int or not 1 <= q["answer"] <= 4:
                raise ValueError("answer must be 1 to 4")
            validate_content({"stem": q["stem"], "options": options, "hint": q["hint"]})
            if data.get("version") == 2:
                check_v2(q)
        except (ValueError, RuntimeError) as exc:
            problems.append(f"{where}: {exc}")
    if problems:
        raise ValueError("\n".join(problems[:40]))
    return subject, level, track, " ".join(chapter.split()), rows


def fingerprint_of(subject, level, track, q):
    return sha256(f"level-v1:{subject}:{level}:{track}:{norm(q['stem'])}".encode()).hexdigest()


class Command(BaseCommand):
    help = "Validate or import exam-level questions from a JSON file."

    def add_arguments(self, parser):
        parser.add_argument("file", type=Path)
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--publish", action="store_true")
        parser.add_argument("--update", action="store_true",
                            help="Refresh explanation, difficulty and metadata of questions already imported.")
        parser.add_argument("--replace", action="store_true",
                            help="Make this file the chapter's whole set: refresh questions already imported and "
                                 "hide (not delete) the chapter's other questions, so saved papers keep them.")

    def handle(self, *args, **options):
        try:
            data = json.loads(options["file"].read_text(encoding="utf-8"))
            subject, level, track, chapter_name, rows = check(data)
        except (OSError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        existing = Question.objects.filter(subtopic__chapter__subject=subject, subtopic__chapter__level=level,
                                           subtopic__chapter__track=track, subtopic__chapter__name=chapter_name)
        prints = [fingerprint_of(subject, level, track, q) for q in rows]
        retired = existing.none()
        if options["replace"]:
            options["update"] = True
            # Questions this file replaces leave the bank, so new ones are not compared with them.
            retired = existing.exclude(fingerprint__in=prints)
            existing = existing.filter(fingerprint__in=prints)
        if options["update"]:
            # Questions already imported are refreshed, not compared with themselves.
            existing = existing.exclude(fingerprint__in=prints)
        stems = [q.structured.get("stem", "") for q in existing.only("structured") if isinstance(q.structured, dict)]
        seen = {norm(s) for s in stems}
        guard = Guard(stems)
        # A paper never takes two questions that differ only in their numbers,
        # so such twins would show in the counts but could not both be used.
        from question_bank.diversity import family_key
        families = {family_key(("old", n), subject, stem) for n, stem in enumerate(stems)}
        repeats = []
        for i, q in enumerate(rows, 1):
            key = norm(q["stem"])
            family = family_key(("new", i), subject, q["stem"])
            if key in seen:
                repeats.append(f"Q{i}: repeats an earlier question")
            elif guard.clashes(q["stem"]):
                repeats.append(f"Q{i}: reworded copy of an earlier question")
            elif family in families:
                repeats.append(f"Q{i}: same question as an earlier one with only the numbers changed")
            seen.add(key)
            families.add(family)
            guard.add(q["stem"])
        if repeats:
            raise CommandError("Questions must be unique:\n" + "\n".join(repeats[:40]))
        answers = Counter(q["answer"] for q in rows)
        kinds = Counter(q["type"] for q in rows)
        self.stdout.write(f"{subject} · class {level} · {track.upper()} · {chapter_name}: {len(rows)} questions valid")
        self.stdout.write("Formats: " + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())))
        self.stdout.write("Answer key spread: " + ", ".join(f"({k}) {answers[k]}" for k in range(1, 5)))
        for topic, n in sorted(Counter(q["topic"] for q in rows).items()):
            self.stdout.write(f"  {topic}: {n}")
        if options["replace"]:
            self.stdout.write(f"Replaces {retired.filter(active=True).count()} published questions of this chapter.")
        if options["dry_run"]:
            return
        created = updated = 0
        with transaction.atomic():
            chapter = reuse_named_entry(Chapter, chapter_name, subject=subject, level=level, track=track)
            topics = {}
            for q in rows:
                name = " ".join(q["topic"].split())
                if name not in topics:
                    topics[name] = reuse_named_entry(Subtopic, name, chapter=chapter)
                hint = q["hint"].strip()
                if not hint.startswith(f"({q['answer']})"):
                    hint = f"({q['answer']}) {q['options'][q['answer'] - 1]}. {hint}"
                if q.get("key_point"):
                    hint = f"{hint} Key point: {q['key_point'].strip()}"
                content = {"stem": q["stem"].strip(), "options": [o.strip() for o in q["options"]], "hint": hint,
                           "diagrams": [], "type": q["type"]}
                if data.get("version") == 2:
                    content["meta"] = {"subtopic": " ".join(q["subtopic"].split()), "kp": q["kp"],
                                       "cognitive": q["cognitive"], "steps": q["steps"],
                                       "seconds": q["seconds"], "source": "original"}
                kind, visual = classify_question(content, q["type"], subject)
                difficulty = q.get("difficulty") or DIFFICULTY[track]
                fingerprint = fingerprint_of(subject, level, track, q)
                row, new = Question.objects.get_or_create(fingerprint=fingerprint, defaults=dict(
                    subtopic=topics[name], difficulty=difficulty, question_kind=kind,
                    question_visual=visual, correct_option=q["answer"], structured=content,
                    active=options["publish"]))
                if not new and options["update"]:
                    row.subtopic, row.difficulty, row.correct_option = topics[name], difficulty, q["answer"]
                    row.structured, row.question_kind, row.question_visual = content, kind, visual
                    row.save()
                    updated += 1
                if q.get("seconds"):
                    # The setter's estimate, not the generic rubric's, for these questions.
                    Question.objects.filter(pk=row.pk).update(solve_seconds=q["seconds"])
                created += new
            hidden = retired.filter(active=True).update(active=False)
        if updated:
            self.stdout.write(f"Refreshed {updated} questions already imported.")
        if options["replace"]:
            self.stdout.write(f"Hid {hidden} questions this file replaces.")
        self.stdout.write(self.style.SUCCESS(f"Imported {created} new questions into {chapter}"
                                             f" ({'published' if options['publish'] else 'not published'})."))
