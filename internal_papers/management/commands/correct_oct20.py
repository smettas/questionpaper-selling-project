"""Explicit, revision-checked one-exam correction. Dry run by default."""
import hashlib
import json
import os
from pathlib import Path
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.core import serializers
from internal_papers.models import PaperRequest, Assignment, SectionDraft, SectionEvent
from internal_papers.workflow import event

class Command(BaseCommand):
    help = 'List OCT-19 candidates or safely rename one and reopen Chemistry only.'

    def add_arguments(self, parser):
        parser.add_argument('--paper-id', type=int)
        parser.add_argument('--actor', help='Active superuser username')
        parser.add_argument('--apply', action='store_true')
        parser.add_argument('--token')
        parser.add_argument('--backup', type=Path)

    def handle(self, *args, **o):
        if not o['paper_id']:
            if o['apply']:
                raise CommandError('Explicit paper ID required.')
            for p in PaperRequest.objects.filter(template='oct', test_number__in=(19,20)):
                self.stdout.write(f'ID={p.pk} OCT-{p.test_number} | {p.batch} | {p.exam_date}')
                for a in p.assignments.filter(section='chemistry'):
                    d=SectionDraft.objects.filter(assignment=a).first()
                    self.stdout.write(f'  Chemistry assignment={a.pk} faculty={a.faculty.get_username()} status={d.status if d else "missing"} selected={len(d.selections) if d else 0}')
            return
        with transaction.atomic():
            # Shared lock protocol with save/review/finalization.
            p=PaperRequest.objects.select_for_update().filter(pk=o['paper_id'],template='oct',test_number=19).first()
            if not p:
                raise CommandError('Target must be an existing OCT-19. No changes made.')
            if PaperRequest.objects.filter(template='oct',test_number=20,batch=p.batch,exam_date=p.exam_date).exists():
                raise CommandError('Conflicting OCT-20 exists for this batch/date.')
            a=Assignment.objects.select_for_update().filter(paper=p,section='chemistry',subject='chemistry',count=45).first()
            if not a:
                raise CommandError('Expected 45-question Chemistry assignment missing.')
            d=SectionDraft.objects.select_for_update().filter(assignment=a,status__in=['submitted','approved']).first()
            if not d or len(d.selections)!=45:
                raise CommandError('Expected submitted or approved Chemistry with 45 selections.')
            if p.generated_versions.exists():
                raise CommandError('OCT already has generated versions; manual review required. No changes made.')
            raw=serializers.serialize('json',[p,a,d])
            token=hashlib.sha256(raw.encode()).hexdigest()
            self.stdout.write(f'ID={p.pk} OCT-19 -> OCT-20 | {p.batch} | {p.exam_date}; date unchanged')
            self.stdout.write(f'Chemistry assignment={a.pk} faculty={a.faculty.get_username()} revision={d.revision} status={d.status} selections=45 -> 0')
            self.stdout.write('TOKEN='+token)
            if not o['apply']:
                self.stdout.write('DRY RUN: no changes made.'); return
            if o['token']!=token or not o['backup'] or not o['actor']:
                raise CommandError('Matching dry-run token, backup path and actor are required.')
            actor=get_user_model().objects.filter(username=o['actor'],is_active=True,is_superuser=True).first()
            if not actor:
                raise CommandError('Actor must be an active superuser.')
            backup=o['backup'].resolve()
            data={'target':p.pk,'token':token,'objects':json.loads(raw),'events':json.loads(serializers.serialize('json',SectionEvent.objects.filter(assignment=a).order_by('pk')))}
            # Exclusive creation, never overwrite a prior backup.
            try:
                fd=os.open(backup,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                with os.fdopen(fd,'w',encoding='utf-8') as f:
                    json.dump(data,f,ensure_ascii=False); f.flush(); os.fsync(f.fileno())
            except OSError as exc:
                raise CommandError(f'Backup could not be written: {exc}') from exc
            event(a,d,actor,'oct20_before')
            p.test_number=20; p.save(update_fields=['test_number'])
            d.selections=[]; d.status='draft'; d.revision+=1; d.updated_by=actor
            d.comment='OCT-20: incorrect Chemistry selection cleared for fresh preparation.'
            d.save(); event(a,d,actor,'oct20_reset')
            self.stdout.write(self.style.SUCCESS(f'UPDATED OCT-20; Chemistry reopened; backup: {backup}'))
