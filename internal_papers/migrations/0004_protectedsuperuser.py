from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('internal_papers', '0003_generatedpaper'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [migrations.CreateModel(name='ProtectedSuperuser', fields=[
        ('id', models.PositiveSmallIntegerField(default=1, editable=False, primary_key=True, serialize=False)),
        ('user', models.OneToOneField(on_delete=django.db.models.deletion.PROTECT, related_name='internal_primary_protection', to=settings.AUTH_USER_MODEL)),
    ], options={'constraints': [models.CheckConstraint(condition=models.Q(id=1), name='internal_one_primary_account')]})]
