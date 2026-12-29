"""Starter promotion cards. Edit or switch them off in the admin (Student zone → Promos)."""
from django.db import migrations

STARTER = [
    ("academy", "NEET Long Term", "Full-year NEET coaching with OJAS faculty", "ADMISSIONS OPEN", "Classroom teaching|Weekly tests|Doubt sessions", "violet", 1),
    ("academy", "NEET Crash Course", "Fast revision of the full syllabus before the exam", "LIMITED SEATS", "Full syllabus revision|Daily mock tests|Exam strategy", "sunset", 2),
    ("academy", "Repeater Programme", "A focused second attempt for a better rank", "NEW BATCH", "Weak-topic focus|Grand tests|Personal mentoring", "ocean", 3),
    ("academy", "NEET Counselling", "Guidance for choice filling and college selection", "GUIDANCE", "Choice filling help|College selection|Document checklist", "emerald", 4),
    ("store", "Books & study materials", "Order OJAS books from the OJAS ONE StudentStore", "SHOP", "Books|Study materials|Doorstep delivery", "rose", 5),
    ("store", "OMR & rough sheets", "Practise like the real exam with OMR and rough sheets", "SHOP", "OMR sheets|Rough sheets|Exam-day kit", "gold", 6),
]


def add(apps, schema_editor):
    Promo = apps.get_model("student_zone", "Promo")
    if Promo.objects.exists():
        return
    for kind, title, subtitle, badge, points, theme, order in STARTER:
        Promo.objects.create(kind=kind, title=title, subtitle=subtitle, badge=badge, points=points,
                             theme=theme, order=order, audience="student")


class Migration(migrations.Migration):
    dependencies = [("student_zone", "0001_initial")]
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
