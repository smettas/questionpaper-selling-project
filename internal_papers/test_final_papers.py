from datetime import date
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import Assignment, PaperRequest, FacultyAccess, SectionDraft, GeneratedPaper
from .patterns import sections, TEMPLATES
from .final_papers import collect
from .rendering import FILES, render_archive

class FinalPaperTests(TestCase):
    def setUp(self):
        U=get_user_model();self.admin=U.objects.create_superuser(username='final-admin',password='test-only-password');self.faculty=U.objects.create_user(username='final-faculty')
        FacultyAccess.objects.create(user=self.faculty,physics=True,chemistry=True,biology=True,mathematics=True)
        self.paper=PaperRequest.objects.create(template='odt_pcm',test_number=901,batch='PUC 1',exam_date=date(2026,12,2),duration=30,created_by=self.admin)
        self.drafts=[]
        for spec in sections('odt_pcm'):
            a=Assignment.objects.create(paper=self.paper,faculty=self.faculty,section=spec['key'],subject=spec['subject'],start_number=spec['start'],count=spec['count'],pattern=spec['pattern'],chapters='Test')
            choices=[]
            for i in range(a.count):
                n=a.start_number+i
                choices.append({'slot':i,'id':n,'answer':(n-1)%4+1,'structured':{'stem':f'Example question {n}: choose the correct value.', 'options':['One','Two','Three','Four'],'hint':f'Example solution {n}.','diagrams':[]},'artwork':'','hint':'','visual':''})
            self.drafts.append(SectionDraft.objects.create(assignment=a,selections=choices,status='approved',updated_by=self.admin,revision=2))
        self.url=reverse('internal_papers:generate',args=[self.paper.pk]);self.final=reverse('internal_papers:final',args=[self.paper.pk])

    def fake_archive(self):
        buf=BytesIO()
        with ZipFile(buf,'w') as z:
            for name in FILES: z.writestr(name,b'test bytes')
        return buf.getvalue(),{'font':'test','marks':120,'missing_solutions':[]}

    def test_permissions_and_incomplete(self):
        self.client.force_login(self.faculty)
        self.assertEqual(self.client.get(self.final).status_code,403);self.assertEqual(self.client.post(self.url).status_code,403)
        self.assertEqual(self.client.get(reverse('internal_papers:completed')).status_code,403)
        self.client.force_login(self.admin);self.assertEqual(self.client.get(self.url).status_code,405)
        self.drafts[0].status='submitted';self.drafts[0].save()
        with patch('internal_papers.final_papers.render_archive') as render:
            self.assertEqual(self.client.post(self.url).status_code,400);render.assert_not_called()
        self.assertFalse(GeneratedPaper.objects.exists())

    def test_exact_merge_and_duplicate(self):
        data,digest=collect(self.paper);self.assertEqual([s['start'] for s in data],[1,11,21]);self.assertEqual([e['id'] for s in data for e in s['selections']],list(range(1,31)))
        self.drafts[1].selections[0]['id']=1;self.drafts[1].save()
        with self.assertRaisesRegex(ValueError,'Duplicate'): collect(self.paper)

    def test_saved_versions_and_private_downloads(self):
        self.client.force_login(self.admin)
        with patch('internal_papers.final_papers.render_archive',return_value=self.fake_archive()) as render:
            self.assertEqual(self.client.post(self.url).status_code,302);self.assertEqual(self.client.post(self.url).status_code,302);self.assertEqual(render.call_count,1)
            original=GeneratedPaper.objects.get();self.assertEqual(self.client.get(self.final).status_code,200)
            self.drafts[0].revision+=1;self.drafts[0].save();self.assertEqual(self.client.post(self.url).status_code,302);self.assertEqual(GeneratedPaper.objects.count(),2)
        url=reverse('internal_papers:download_generated',args=[original.pk]);self.assertEqual(self.client.get(url).content,bytes(original.archive))
        item=reverse('internal_papers:download_generated_file',args=[original.pk,'Answer_Key.pdf']);self.assertEqual(self.client.get(item).content,b'test bytes')
        self.client.force_login(self.faculty);self.assertEqual(self.client.get(url).status_code,403);self.assertEqual(self.client.get(item).status_code,403)

    def test_changed_revision_blocks_render_commit(self):
        self.client.force_login(self.admin)
        def change(*args):
            self.drafts[0].revision+=1;self.drafts[0].save();return self.fake_archive()
        with patch('internal_papers.final_papers.render_archive',side_effect=change):self.assertEqual(self.client.post(self.url).status_code,400)
        self.assertFalse(GeneratedPaper.objects.exists())

    @override_settings(INTERNAL_ALLOW_FONT_FALLBACK=True)
    def test_real_six_document_render(self):
        from docx import Document
        from docx.oxml.ns import qn
        data,_=collect(self.paper)
        data[0]['selections'][0]['structured']['stem']=r'Find the value of \(\frac{1}{2}\).'
        archive,metadata=render_archive(self.paper,data)
        self.assertEqual(metadata['marks'],120)
        with ZipFile(BytesIO(archive)) as z:
            self.assertIsNone(z.testzip());self.assertEqual(set(z.namelist()),set(FILES))
            for f in FILES:
                raw=z.read(f)
                if f.endswith('.pdf'): self.assertTrue(raw.startswith(b'%PDF'))
                else:
                    doc=Document(BytesIO(raw));self.assertEqual(doc.styles['Normal'].font.name,'Bookman Old Style');self.assertEqual(doc.styles['Normal'].font.size.pt,11)
            doc=Document(BytesIO(z.read('Question_Paper.docx')))
            self.assertTrue(any(s._sectPr.find(qn('w:cols')).get(qn('w:num'))=='2' for s in doc.sections))
            self.assertEqual(len(doc.element.xpath('.//m:oMath')),1)
            self.assertNotIn('Example solution',doc.element.xml)
            key=Document(BytesIO(z.read('Answer_Key.docx')));text=' '.join(c.text for table in key.tables for row in table.rows for c in row.cells)
            for s in data:
                for e in s['selections']:self.assertIn(f"{s['start']+e['slot']}. ({e['answer']})",text)
