from django.db import models


class Chapter(models.Model):
    class Subject(models.TextChoices):
        PHYSICS = "physics", "Physics"
        CHEMISTRY = "chemistry", "Chemistry"
        BIOLOGY = "biology", "Biology"
        MATHEMATICS = "mathematics", "Mathematics"

    subject = models.CharField(max_length=16, choices=Subject.choices)
    level = models.PositiveSmallIntegerField(choices=[(11, "Class 11"), (12, "Class 12")])
    name = models.CharField(max_length=150)
    # Exam-level sections (PUC, KCET, NEET, JEE) are separate chapters with
    # their own questions; the regular bank is track "".
    class Track(models.TextChoices):
        BANK = "", "Question bank"
        PUC = "puc", "PUC level"
        KCET = "kcet", "KCET level"
        NEET = "neet", "NEET level"
        JEE = "jee", "JEE Main level"

    track = models.CharField(max_length=8, blank=True, default="", choices=Track.choices, db_index=True)

    class Meta:
        ordering = ["subject", "level", "name"]
        unique_together = [("subject", "level", "track", "name")]

    def __str__(self):
        label = f"{self.get_subject_display()} · Class {self.level} · {self.name}"
        return f"{label} · {self.get_track_display()}" if self.track else label


class Subtopic(models.Model):
    chapter = models.ForeignKey(Chapter, on_delete=models.PROTECT)
    name = models.CharField(max_length=150)

    class Meta:
        ordering = ["name"]
        unique_together = [("chapter", "name")]

    def __str__(self):
        return self.name


class Question(models.Model):
    class Difficulty(models.TextChoices):
        EASY = "easy", "Easy"
        MODERATE = "moderate", "Moderate"
        HARD = "hard", "Hard"

    subtopic = models.ForeignKey(Subtopic, on_delete=models.PROTECT)
    difficulty = models.CharField(max_length=8, choices=Difficulty.choices)
    correct_option = models.PositiveSmallIntegerField(choices=[(i, str(i)) for i in range(1, 5)])
    artwork = models.ImageField(upload_to="questions/")
    hint = models.ImageField(upload_to="hints/", blank=True)
    structured = models.JSONField(default=dict, blank=True)
    question_kind = models.CharField(max_length=16, default="mcq", db_index=True)
    question_visual = models.CharField(max_length=8, blank=True, default="", db_index=True)
    fingerprint = models.CharField(max_length=64, unique=True)
    active = models.BooleanField(default=True)
    # Selection keys computed once from the stem, so building a paper never has
    # to read the large `structured` JSON of every candidate. NULL = not yet
    # computed (the readers then fall back to the stem); "" = unique question.
    family = models.CharField(max_length=64, null=True, blank=True, editable=False)
    wording = models.CharField(max_length=32, blank=True, default="", editable=False)
    # Difficulty rubric (question_bank/difficulty_rubric.py): estimated seconds an
    # average, adequately prepared student needs; NULL = not estimated or flagged.
    solve_seconds = models.PositiveSmallIntegerField(null=True, blank=True, editable=False)
    # The label the question had before the rubric reclassified it ("" = never
    # reclassified), so a reclassification can always be undone.
    original_difficulty = models.CharField(max_length=8, blank=True, default="", editable=False)
    # Set when the rubric found the question incomplete (no stem, missing or
    # repeated options) and left its difficulty as it was.
    review_flag = models.CharField(max_length=24, blank=True, default="")

    class Meta:
        indexes = [
            # Counts and paper picking read only these columns of active
            # questions: answered from this index, not the 1.9 GB table.
            models.Index(fields=["subtopic", "question_kind", "question_visual", "difficulty"],
                         include=["family", "wording"], condition=models.Q(active=True),
                         name="question_pick_idx"),
        ]

    def refresh_keys(self):
        from .diversity import stored_keys
        stem = self.structured.get("stem") if isinstance(self.structured, dict) else None
        self.family, self.wording = stored_keys(self.subtopic.chapter.subject, stem, self.question_visual)

    def refresh_estimate(self):
        from .difficulty_rubric import analyse
        result = analyse(self.structured, self.question_kind, self.question_visual, self.subtopic.chapter.subject)
        self.solve_seconds = result["seconds"]

    def save(self, *args, **kwargs):
        self.refresh_keys()
        self.refresh_estimate()
        fields = kwargs.get("update_fields")
        if fields is not None:
            kwargs["update_fields"] = {*fields, "family", "wording", "solve_seconds"}
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Question {self.pk} · {self.subtopic}"
