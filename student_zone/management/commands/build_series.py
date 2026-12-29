from django.core.management.base import BaseCommand

from student_zone import series


class Command(BaseCommand):
    help = "Rebuild the student test series index from the OJAS Originals bank (run after uploading questions)."

    def handle(self, *args, **options):
        version, n = series.build_index()
        self.stdout.write(self.style.SUCCESS(f"Test series rebuilt from {n} questions (version {version})."))
