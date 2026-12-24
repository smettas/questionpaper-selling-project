"""Move value-answer Physics, Chemistry and Biology MCQs into the Numericals section.

Only rows stored as plain "mcq" can move; assertion–reason, statement and
matching questions keep their format. Reversing returns them to "mcq".
"""
from django.db import migrations

from question_bank.question_types import NUMERICAL_SUBJECTS, is_numerical


def mark_numericals(apps, schema_editor):
    question = apps.get_model("question_bank", "Question")
    rows = question.objects.using(schema_editor.connection.alias).filter(
        question_kind="mcq", subtopic__chapter__subject__in=NUMERICAL_SUBJECTS).exclude(structured={})
    # Read only the options (never the stored diagram images) so the update
    # stays small in memory on a large bank.
    last_pk = 0
    while True:
        batch = list(rows.filter(pk__gt=last_pk).order_by("pk").values_list("pk", "structured__options")[:2000])
        if not batch:
            break
        last_pk = batch[-1][0]
        found = [pk for pk, options in batch if isinstance(options, list) and is_numerical({"options": options})]
        if found:
            question.objects.using(schema_editor.connection.alias).filter(pk__in=found).update(question_kind="numerical")


def unmark_numericals(apps, schema_editor):
    question = apps.get_model("question_bank", "Question")
    question.objects.using(schema_editor.connection.alias).filter(question_kind="numerical").update(question_kind="mcq")


class Migration(migrations.Migration):
    dependencies = [("question_bank", "0005_mathematics_subject")]

    operations = [migrations.RunPython(mark_numericals, unmark_numericals)]
