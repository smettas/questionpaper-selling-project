from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from question_bank.models import Chapter, Subtopic, Question
from .models import FacultyAccess, PaperRequest, Assignment
from .patterns import sections

class WorkspaceTests(TestCase):
    def setUp(self):
        U=get_user_model()
        self.admin=U.objects.create_superuser(username='workspace-admin',password='test-only-password')
        self.faculty=U.objects.create_user(username='workspace-faculty')
        self.other=U.objects.create_user(username='workspace-other')
        self.grant=FacultyAccess.objects.create(user=self.faculty,biology=True)
        FacultyAccess.objects.create(user=self.other,biology=True)
        p=PaperRequest.objects.create(template='nmt',test_number=20,batch='LT',exam_date='2026-12-06',duration=180,created_by=self.admin)
        s=sections('nmt')[2]
        self.a=Assignment.objects.create(paper=p,faculty=self.faculty,section=s['key'],subject=s['subject'],start_number=s['start'],count=s['count'],pattern=s['pattern'],chapters='Full chapters',topics='Read syllabus')
        self.url=reverse('internal_papers:prepare',args=[self.a.pk]);self.api=reverse('internal_papers:questions',args=[self.a.pk])
        self.topics=[]
        for i,(subject,active) in enumerate([('biology',True),('physics',True),('biology',False),('biology',True)]):
            c=Chapter.objects.create(subject=subject,level=11 if i<3 else 12,name='Chapter '+str(i))
            t=Subtopic.objects.create(chapter=c,name='Topic '+str(i));self.topics.append(t)
            Question.objects.create(subtopic=t,difficulty='easy',correct_option=1,artwork='questions/sample.webp',fingerprint=str(i),active=active)
    def test_access_and_subject_catalog(self):
        self.client.force_login(self.faculty)
        r=self.client.get(self.url);self.assertEqual(r.status_code,200)
        self.assertEqual({x['id'] for x in r.context['catalog']['chapters']},{self.topics[0].chapter_id,self.topics[2].chapter_id,self.topics[3].chapter_id})
        self.assertEqual(r.context['catalog']['pattern'],self.a.pattern)
        self.assertContains(r,'Read syllabus')
        self.client.force_login(self.other)
        for url in (self.url,self.api):self.assertEqual(self.client.get(url).status_code,403)
        self.client.force_login(self.faculty);self.grant.enabled=False;self.grant.save()
        self.assertEqual(self.client.get(self.api).status_code,403)
    def test_filters_and_post_denied(self):
        self.client.force_login(self.faculty)
        r=self.client.get(self.api,{'chapter':[t.chapter_id for t in self.topics],'topic':[t.pk for t in self.topics]})
        self.assertEqual(len(r.json()['questions']),2)
        self.assertEqual(self.client.get(self.api,{'chapter':'bad'}).status_code,400)
        self.assertEqual(self.client.get(self.api).json()['questions'],[])
        self.assertEqual(self.client.post(self.api,{}).status_code,405)
    def test_admin_can_preview(self):
        self.client.force_login(self.admin);self.assertEqual(self.client.get(self.url).status_code,200)
