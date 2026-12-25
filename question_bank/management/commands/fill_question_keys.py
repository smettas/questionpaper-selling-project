"""Compute the stored family/wording keys for questions that have none yet.

Runs before each deploy; after the first run only new or bulk-written rows
are left, so it finishes at once. Works in small batches to keep memory low.
"""
from django.core.management.base import BaseCommand
from django.db.models.fields.json import KeyTextTransform

from question_bank.diversity import stored_keys
from question_bank.models import Question


class Command(BaseCommand):
    help = "Fill Question.family / Question.wording where they are missing."

    def add_arguments(self, parser):
        parser.add_argument("--batch", type=int, default=1000)

    def handle(self, *args, batch, **options):
        done, last = 0, 0
        while True:
            rows = list(Question.objects.filter(family__isnull=True, pk__gt=last).order_by("pk")
                        .annotate(_stem=KeyTextTransform("stem", "structured"))
                        .values_list("pk", "subtopic__chapter__subject", "question_visual", "_stem")[:batch])
            if not rows:
                break
            updates = []
            for pk, subject, visual, stem in rows:
                family, wording = stored_keys(subject, stem, visual)
                updates.append(Question(pk=pk, family=family, wording=wording))
            Question.objects.bulk_update(updates, ["family", "wording"], batch_size=batch)
            done += len(rows)
            last = rows[-1][0]
        self.stdout.write(self.style.SUCCESS(f"Question keys filled for {done} questions."))
