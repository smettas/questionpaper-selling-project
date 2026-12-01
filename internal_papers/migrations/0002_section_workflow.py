from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion as deletion

class Migration(migrations.Migration):
    dependencies=[('internal_papers','0001_initial'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations=[
        migrations.CreateModel(name='SectionDraft',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('selections',models.JSONField(default=list)),('status',models.CharField(default='draft',max_length=12)),('revision',models.PositiveIntegerField(default=0)),('updated_at',models.DateTimeField(auto_now=True)),('comment',models.TextField(blank=True)),('assignment',models.OneToOneField(on_delete=deletion.PROTECT,related_name='draft',to='internal_papers.assignment')),('updated_by',models.ForeignKey(on_delete=deletion.PROTECT,to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name='SectionEvent',fields=[('id',models.BigAutoField(auto_created=True,primary_key=True,serialize=False,verbose_name='ID')),('action',models.CharField(max_length=20)),('revision',models.PositiveIntegerField()),('selections',models.JSONField(default=list)),('comment',models.TextField(blank=True)),('created_at',models.DateTimeField(auto_now_add=True)),('assignment',models.ForeignKey(on_delete=deletion.PROTECT,related_name='events',to='internal_papers.assignment')),('actor',models.ForeignKey(on_delete=deletion.PROTECT,to=settings.AUTH_USER_MODEL))]),
    ]
