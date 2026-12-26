"""Reclassify OJAS Originals questions as Easy / Moderate / Hard by the rubric.

The rubric (question_bank/difficulty_rubric.py) estimates the solving time of
an average, adequately prepared student. By default this command only reports
what would change; pass --apply to write. Each question keeps the label it had
before in original_difficulty, so --undo restores the old labels exactly.

Only the OJAS Originals bank (chapters with no track) is reclassified; the
PUC / KCET / NEET / JEE level banks keep the levels they were uploaded with.
Every question gets its solve_seconds estimate. Incomplete questions are
flagged in review_flag and keep their difficulty. Works in batches of 1000
to keep memory low.
"""
from collections import Counter

from django.core.management.base import BaseCommand
from django.db import transaction

from question_bank.bank_stats import invalidate
from question_bank.difficulty_rubric import analyse
from question_bank.models import Question


class Command(BaseCommand):
    help = "Classify OJAS Originals difficulty by estimated solving time (dry run unless --apply)."

    def add_arguments(self, parser):
        parser.add_argument("--apply", action="store_true", help="Write the new labels.")
        parser.add_argument("--undo", action="store_true", help="Restore the labels from before the rubric.")
        parser.add_argument("--batch", type=int, default=1000)

    def handle(self, *args, apply, undo, batch, **options):
        if undo:
            return self.undo(apply)
        before, after, moved, flags = Counter(), Counter(), Counter(), Counter()
        last = done = 0
        while True:
            rows = list(Question.objects.filter(pk__gt=last).order_by("pk")
                        .values_list("pk", "structured", "question_kind", "question_visual",
                                     "subtopic__chapter__subject", "subtopic__chapter__track",
                                     "difficulty", "original_difficulty", "solve_seconds", "review_flag")[:batch])
            if not rows:
                break
            updates = []
            for pk, structured, kind, visual, subject, track, level, original, seconds, flag in rows:
                result = analyse(structured, kind, visual, subject)
                new_level = level
                if not track and result["level"]:
                    new_level = result["level"]
                    before[subject, level] += 1
                    after[subject, new_level] += 1
                    moved[level, new_level] += 1
                flags[result["flag"]] += bool(result["flag"])
                changed = (new_level, result["seconds"], result["flag"]) != (level, seconds, flag)
                if changed:
                    updates.append(Question(pk=pk, difficulty=new_level, solve_seconds=result["seconds"],
                                            review_flag=result["flag"],
                                            original_difficulty=original or (level if new_level != level else "")))
            if apply and updates:
                with transaction.atomic():
                    Question.objects.bulk_update(updates, ["difficulty", "solve_seconds", "review_flag",
                                                           "original_difficulty"], batch_size=batch)
            done += len(rows)
            last = rows[-1][0]
        if apply:
            invalidate()
        self.report(done, before, after, moved, flags, apply)

    def report(self, done, before, after, moved, flags, apply):
        out = self.stdout.write
        out(f"{'Applied' if apply else 'Dry run (nothing written)'}: {done} questions read.")
        for subject in sorted({s for s, _ in after}):
            old = " / ".join(f"{before[subject, d]}" for d in ("easy", "moderate", "hard"))
            new = " / ".join(f"{after[subject, d]}" for d in ("easy", "moderate", "hard"))
            out(f"  {subject:12} easy/moderate/hard  before {old}   after {new}")
        out("  Unchanged: " + str(sum(n for (a, b), n in moved.items() if a == b)) + "   Changed: "
            + str(sum(n for (a, b), n in moved.items() if a != b)))
        out("  Flagged for review: " + (", ".join(f"{k} {n}" for k, n in flags.items() if k) or "none"))
        if not apply:
            out("Run again with --apply to write these labels.")

    def undo(self, apply):
        rows = Question.objects.exclude(original_difficulty="")
        count = rows.count()
        if apply:
            last = 0
            while True:
                chunk = list(rows.filter(pk__gt=last).order_by("pk").values_list("pk", "original_difficulty")[:1000])
                if not chunk:
                    break
                Question.objects.bulk_update([Question(pk=pk, difficulty=old, original_difficulty="")
                                              for pk, old in chunk], ["difficulty", "original_difficulty"])
                last = chunk[-1][0]
            invalidate()
        self.stdout.write(f"{'Restored' if apply else 'Would restore'} the earlier label of {count} questions.")
