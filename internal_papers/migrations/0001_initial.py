from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion as deletion

class Migration(migrations.Migration):
    initial=True
    dependencies=[migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name='FacultyAccess',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('enabled',models.BooleanField(default=True)),('physics',models.BooleanField(default=False)),('chemistry',models.BooleanField(default=False)),('biology',models.BooleanField(default=False)),('mathematics',models.BooleanField(default=False)),('user',models.OneToOneField(on_delete=deletion.CASCADE,related_name='internal_paper_access',to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name='PaperRequest',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('template',models.CharField(choices=[('odt_pcb','ODT PCB'),('odt_pcm','ODT PCM'),('sit','SIT'),('nmt','NMT'),('oct','OCT')],max_length=12)),('test_number',models.PositiveIntegerField()),('batch',models.CharField(max_length=80)),('exam_date',models.DateField()),('deadline',models.DateTimeField(blank=True,null=True)),('instructions',models.TextField(blank=True)),('duration',models.PositiveSmallIntegerField()),('created_at',models.DateTimeField(auto_now_add=True)),('created_by',models.ForeignKey(on_delete=deletion.PROTECT,to=settings.AUTH_USER_MODEL))],options={'ordering':['-exam_date','-pk']}),
        migrations.CreateModel(name='Assignment',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('section',models.CharField(max_length=16)),('subject',models.CharField(max_length=16)),('start_number',models.PositiveSmallIntegerField()),('count',models.PositiveSmallIntegerField()),('pattern',models.JSONField(default=list)),('chapters',models.TextField(help_text='Free text: chapter names as communicated in the exam syllabus.')),('topics',models.TextField(blank=True,help_text='Free text: topics, exclusions and syllabus instructions.')),('faculty',models.ForeignKey(on_delete=deletion.PROTECT,related_name='internal_assignments',to=settings.AUTH_USER_MODEL)),('paper',models.ForeignKey(on_delete=deletion.PROTECT,related_name='assignments',to='internal_papers.paperrequest'))],options={'ordering':['start_number']}),
        migrations.AddConstraint(model_name='paperrequest',constraint=models.UniqueConstraint(fields=('template','test_number','batch','exam_date'),name='internal_unique_exam')),
        migrations.AddConstraint(model_name='assignment',constraint=models.UniqueConstraint(fields=('paper','section'),name='internal_unique_section')),
    ]
