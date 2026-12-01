from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion as deletion

class Migration(migrations.Migration):
    dependencies=[('internal_papers','0002_section_workflow'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[migrations.CreateModel(name='GeneratedPaper',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('fingerprint',models.CharField(max_length=64)),('archive',models.BinaryField(editable=False)),('archive_sha256',models.CharField(max_length=64)),('metadata',models.JSONField(default=dict)),('created_at',models.DateTimeField(auto_now_add=True)),('paper',models.ForeignKey(on_delete=deletion.PROTECT,related_name='generated_versions',to='internal_papers.paperrequest')),('generated_by',models.ForeignKey(on_delete=deletion.PROTECT,to=settings.AUTH_USER_MODEL))],options={'ordering':['-created_at','-pk'],'constraints':[models.UniqueConstraint(fields=['paper','fingerprint'],name='internal_unique_generated_revision')]})]
