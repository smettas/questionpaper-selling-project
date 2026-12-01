from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from internal_papers.models import ProtectedSuperuser

class Command(BaseCommand):
    help = 'Designate an existing active superuser as the protected primary account (one time).'
    def add_arguments(self, parser):
        parser.add_argument('--username', required=True)
        parser.add_argument('--apply', action='store_true')
    def handle(self, *args, **options):
        with transaction.atomic():
            user = get_user_model().objects.filter(username=options['username'],is_active=True,is_staff=True,is_superuser=True).first()
            if not user:
                raise CommandError('No active superuser with that username. Create it first.')
            old = ProtectedSuperuser.objects.select_for_update().filter(pk=1).first()
            if old and old.user_id != user.pk:
                raise CommandError('A different primary account is already protected. No changes made.')
            if options['apply']:
                ProtectedSuperuser.objects.get_or_create(pk=1,defaults={'user':user})
            self.stdout.write(self.style.SUCCESS(('PROTECTED: ' if options['apply'] else 'PREVIEW: ')+user.get_username()))
