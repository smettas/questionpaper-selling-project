from datetime import date
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError
from django.test import TestCase
from .models import PaperRequest, Assignment, SectionDraft, SectionEvent
from .patterns import sections

class OCTCorrectionTests(TestCase):
    def test_dry_run_and_targeted_reset(self):
        user=get_user_model().objects.create_superuser(username='oct-admin',password='test')
        papers=[]; drafts=[]
        for template in ('oct','nmt'):
            p=PaperRequest.objects.create(template=template,test_number=19 if template=='oct' else 20,batch='PUC 1',exam_date=date(2026,12,6),duration=180,created_by=user)
            papers.append(p)
            for spec in sections(template):
                a=Assignment.objects.create(paper=p,faculty=user,section=spec['key'],subject=spec['subject'],start_number=spec['start'],count=spec['count'],pattern=spec['pattern'],chapters='Test')
                drafts.append(SectionDraft.objects.create(assignment=a,selections=[{'slot':i,'id':i+1} for i in range(45)],status='submitted',revision=3,updated_by=user))
        p=papers[0]; target=drafts[1]; stream=StringIO()
        call_command('correct_oct20',paper_id=p.pk,stdout=stream)
        token=stream.getvalue().split('TOKEN=')[1].splitlines()[0]
        p.refresh_from_db(); self.assertEqual(p.test_number,19)
        with TemporaryDirectory() as tmp:
            backup=Path(tmp)/'backup.json'
            with self.assertRaises(CommandError):
                call_command('correct_oct20',paper_id=p.pk,apply=True,token='bad',actor=user.username,backup=backup)
            self.assertFalse(backup.exists())
            call_command('correct_oct20',paper_id=p.pk,apply=True,token=token,actor=user.username,backup=backup)
            self.assertTrue(backup.exists())
        p.refresh_from_db(); self.assertEqual(p.test_number,20)
        self.assertIn('OJAS COMPETITIVE TEST',str(p))
        for d in drafts:
            d.refresh_from_db()
            self.assertEqual((d.status,len(d.selections),d.revision),('draft',0,4) if d.pk==target.pk else ('submitted',45,3))
        self.assertEqual(SectionEvent.objects.filter(assignment=target.assignment).count(),2)
        with self.assertRaises(CommandError): call_command('correct_oct20',paper_id=p.pk)
