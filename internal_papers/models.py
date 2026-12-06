from django.conf import settings
from django.db import models
from .patterns import TEMPLATES

class FacultyAccess(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='internal_paper_access')
    enabled = models.BooleanField(default=True)
    physics = models.BooleanField(default=False)
    chemistry = models.BooleanField(default=False)
    biology = models.BooleanField(default=False)
    mathematics = models.BooleanField(default=False)
    def __str__(self): return str(self.user)

class PaperRequest(models.Model):
    template = models.CharField(max_length=12,choices=[(k,v[0]) for k,v in TEMPLATES.items()])
    test_number = models.PositiveIntegerField()
    batch = models.CharField(max_length=80)
    exam_date = models.DateField()
    deadline = models.DateTimeField(null=True,blank=True)
    instructions = models.TextField(blank=True)
    duration = models.PositiveSmallIntegerField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-exam_date','-pk']
        constraints = [models.UniqueConstraint(fields=['template','test_number','batch','exam_date'],name='internal_unique_exam')]
    def get_template_display(self):
        return 'OJAS COMPETITIVE TEST (OCT)' if self.template == 'oct' else TEMPLATES.get(self.template, (self.template,))[0]
    def __str__(self): return f'{self.get_template_display()} – {self.test_number}'

class Assignment(models.Model):
    paper = models.ForeignKey(PaperRequest,on_delete=models.PROTECT,related_name='assignments')
    faculty = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT,related_name='internal_assignments')
    section = models.CharField(max_length=16)
    subject = models.CharField(max_length=16)
    start_number = models.PositiveSmallIntegerField()
    count = models.PositiveSmallIntegerField()
    pattern = models.JSONField(default=list)
    chapters = models.TextField(help_text='Free text: chapter names as communicated in the exam syllabus.')
    topics = models.TextField(blank=True,help_text='Free text: topics, exclusions and syllabus instructions.')
    class Meta:
        ordering = ['start_number']
        constraints = [models.UniqueConstraint(fields=['paper','section'],name='internal_unique_section')]
    def __str__(self): return f'{self.paper} / {self.section}'

class SectionDraft(models.Model):
    assignment = models.OneToOneField(Assignment, on_delete=models.PROTECT, related_name='draft')
    selections = models.JSONField(default=list)
    status = models.CharField(max_length=12, default='draft')
    revision = models.PositiveIntegerField(default=0)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    updated_at = models.DateTimeField(auto_now=True)
    comment = models.TextField(blank=True)

class SectionEvent(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.PROTECT, related_name='events')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    action = models.CharField(max_length=20)
    revision = models.PositiveIntegerField()
    selections = models.JSONField(default=list)
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

class GeneratedPaper(models.Model):
    paper = models.ForeignKey(PaperRequest,on_delete=models.PROTECT,related_name='generated_versions')
    generated_by = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.PROTECT)
    fingerprint = models.CharField(max_length=64)
    archive = models.BinaryField(editable=False)
    archive_sha256 = models.CharField(max_length=64)
    metadata = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at','-pk']
        constraints = [models.UniqueConstraint(fields=['paper','fingerprint'],name='internal_unique_generated_revision')]


class ProtectedSuperuser(models.Model):
    """One designated primary account; foreign key prevents ORM deletion."""
    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='internal_primary_protection')
    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name='internal_one_primary_account')]
