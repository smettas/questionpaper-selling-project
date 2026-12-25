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

    def __str__(self):
        return f"Question {self.pk} · {self.subtopic}"
