"""Update existing foundation-stage weekly assignment patterns only."""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from internal_papers.models import Assignment
from internal_papers.patterns import sections, WEEKLY_PC, WEEKLY_BIO

class Command(BaseCommand):
    help = 'Preview or apply fixed mixed NMT/OCT patterns to existing assignments.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true', help='Persist changes (default is preview only).')

    @transaction.atomic
    def handle(self, *args, **options):
        # The original foundation stores the pattern as a JSON snapshot.
        rows = Assignment.objects.select_for_update().filter(paper__template__in=('nmt','oct')).select_related('paper').order_by('pk')
        changes = []
        unchanged = 0
        for row in rows:
            spec = next((s for s in sections(row.paper.template) if s['key']==row.section), None)
            if spec is None or (row.subject,row.start_number,row.count)!=(spec['subject'],spec['start'],spec['count']):
                raise CommandError(f'Unexpected section configuration for assignment {row.pk}; no changes committed.')
            if row.pattern == spec['pattern']:
                unchanged += 1
                continue
            legacy = WEEKLY_BIO if row.section in ('botany','zoology') else WEEKLY_PC
            if row.pattern != legacy:
                raise CommandError(f'Custom or unexpected pattern on assignment {row.pk}; no changes committed.')
            changes.append((row,spec['pattern']))
        for row, pattern in changes:
            self.stdout.write(f'{row.paper} / {row.section}: {row.start_number}-{row.start_number+row.count-1} -> mixed')
            if options['apply']:
                row.pattern=pattern
                row.save(update_fields=['pattern'])
        self.stdout.write(self.style.SUCCESS(f'{"UPDATED" if options["apply"] else "PREVIEW"}: {len(changes)} weekly assignments; already mixed: {unchanged}. Daily assignments untouched.'))
