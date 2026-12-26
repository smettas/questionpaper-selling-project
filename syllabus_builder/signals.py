from django.db.models.signals import pre_save
from django.dispatch import receiver
from question_bank.models import Question
from question_bank.question_types import classify_question

@receiver(pre_save, sender=Question, dispatch_uid="ojas_syllabus_classify")
def classify_saved_question(sender, instance, update_fields=None, **kwargs):
    # Normal imports already set these. Also keep manual admin edits in sync.
    if update_fields is not None and "structured" not in update_fields:
        return
    if instance.structured:
        subject = ""
        if instance.subtopic_id:
            from question_bank.models import Subtopic
            subject = Subtopic.objects.filter(pk=instance.subtopic_id).values_list("chapter__subject", flat=True).first() or ""
        kind, visual = classify_question(instance.structured, instance.structured.get("type", ""), subject)
        instance.question_kind, instance.question_visual = kind, visual
        # The stored selection keys and the time estimate depend on the kind
        # and visual: recompute them.
        instance.refresh_keys()
        instance.refresh_estimate()

from django.db.models.signals import post_save

@receiver(post_save, sender=Question, dispatch_uid="ojas_syllabus_classify_partial")
def persist_partial_classification(sender, instance, update_fields=None, **kwargs):
    if update_fields is not None and "structured" in update_fields and instance.structured:
        missing = {"question_kind", "question_visual"} - set(update_fields)
        if missing:
            sender.objects.filter(pk=instance.pk).update(**{key: getattr(instance, key) for key in missing})


# Counts shown in the app come from one cached table; drop it when the bank changes.
from django.db.models.signals import post_delete
from question_bank.bank_stats import invalidate as _drop_bank_stats
from question_bank.models import Chapter, Subtopic
for _model in (Question, Subtopic, Chapter):
    post_save.connect(_drop_bank_stats, sender=_model, dispatch_uid="ojas_bank_stats_save_" + _model.__name__)
    post_delete.connect(_drop_bank_stats, sender=_model, dispatch_uid="ojas_bank_stats_delete_" + _model.__name__)
