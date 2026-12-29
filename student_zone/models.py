"""Student side of the OJAS app: accounts, tests, grand tests and promotions."""
import uuid

from django.conf import settings
from django.db import models

EXAM_CHOICES = [("neet", "NEET"), ("jee", "JEE Main"), ("kcet", "KCET")]


class StudentProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student")
    exam = models.CharField(max_length=8, choices=EXAM_CHOICES, default="neet")
    phone = models.CharField(max_length=15, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user.get_username()


class GrandTest(models.Model):
    title = models.CharField(max_length=150)
    exam = models.CharField(max_length=8, choices=EXAM_CHOICES)
    subject = models.CharField(max_length=16, blank=True, help_text="KCET only: one subject per paper. Leave empty for NEET and JEE.")
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField(help_text="After this time nobody can start; results and ranks open.")
    duration_minutes = models.PositiveSmallIntegerField(default=180)
    question_ids = models.JSONField(default=list, blank=True, help_text="Filled by the admin action 'Fill with exam-pattern questions'.")
    published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-starts_at"]

    def __str__(self):
        return self.title


class Attempt(models.Model):
    KINDS = [("custom", "Custom test"), ("mock", "Full mock"), ("daily", "Daily challenge"),
             ("weak", "Weak points"), ("replay", "Mistake replay"), ("grand", "Grand test"), ("series", "Test series")]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attempts")
    kind = models.CharField(max_length=8, choices=KINDS, default="custom")
    exam = models.CharField(max_length=8, choices=EXAM_CHOICES)
    title = models.CharField(max_length=150)
    grand = models.ForeignKey(GrandTest, null=True, blank=True, on_delete=models.SET_NULL, related_name="attempts")
    spec = models.JSONField(default=dict, blank=True)
    question_ids = models.JSONField()
    answer_key = models.JSONField()
    # {question id: [subject, chapter]} so analysis never re-reads the bank.
    labels = models.JSONField(default=dict)
    answers = models.JSONField(default=dict, blank=True)
    times = models.JSONField(default=dict, blank=True)
    time_limit = models.PositiveIntegerField(default=0, help_text="Seconds; 0 means untimed.")
    submitted = models.BooleanField(default=False)
    correct = models.PositiveSmallIntegerField(default=0)
    wrong = models.PositiveSmallIntegerField(default=0)
    score = models.IntegerField(default=0)
    max_score = models.PositiveIntegerField(default=0)
    seconds = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=["owner", "-created_at"]), models.Index(fields=["grand", "-score"])]
        constraints = [models.UniqueConstraint(fields=["owner", "grand"], name="one_attempt_per_grand_test")]


class Promo(models.Model):
    AUDIENCE = [("student", "Students"), ("teacher", "Teachers"), ("all", "Everyone")]
    KIND = [("academy", "Academy programme"), ("store", "Books & materials"), ("news", "Announcement")]
    THEMES = [("violet", "Violet"), ("sunset", "Sunset"), ("ocean", "Ocean"), ("emerald", "Emerald"), ("rose", "Rose"), ("gold", "Gold")]
    audience = models.CharField(max_length=8, choices=AUDIENCE, default="student")
    kind = models.CharField(max_length=8, choices=KIND, default="academy")
    title = models.CharField(max_length=80)
    subtitle = models.CharField(max_length=200, blank=True)
    badge = models.CharField(max_length=24, blank=True, help_text="Short highlight such as NEW or ADMISSIONS OPEN.")
    points = models.CharField(max_length=300, blank=True, help_text="Up to 3 short highlights separated by |")
    theme = models.CharField(max_length=8, choices=THEMES, default="violet")
    cta = models.CharField(max_length=24, default="Enquire now")
    link = models.URLField(blank=True, help_text="Optional web link. Empty: the button collects an enquiry.")
    order = models.PositiveSmallIntegerField(default=10)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title


class Enquiry(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    promo = models.ForeignKey(Promo, null=True, on_delete=models.SET_NULL)
    phone = models.CharField(max_length=15)
    message = models.CharField(max_length=300, blank=True)
    handled = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"


class SeriesIndex(models.Model):
    """Saved list of question ids with topic, level and type: test series are cut from it, so the bank is not scanned."""
    key = models.CharField(max_length=24, unique=True)
    version = models.CharField(max_length=20)
    questions = models.PositiveIntegerField(default=0)
    data = models.JSONField(default=dict)
    blob = models.BinaryField(default=b"", editable=False)
    built_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "test series index"
        verbose_name_plural = "test series index"

    def __str__(self):
        return f"{self.questions} questions · built {self.version}"
