from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import FacultyAccess,PaperRequest,Assignment
from .patterns import sections,TEMPLATES

class InternalTests(TestCase):
    def setUp(self):
        U=get_user_model()
        self.admin=U.objects.create_superuser(username='internal-admin',password='example-only-password')
        self.faculty=U.objects.create_user(username='internal-faculty',password='example-only-password')
        self.other=U.objects.create_user(username='internal-other',password='example-only-password')
        FacultyAccess.objects.create(user=self.faculty,physics=True,chemistry=True,biology=True,mathematics=True)
        FacultyAccess.objects.create(user=self.other,physics=True)
    def payload(self):
        data={'template':'odt_pcb','test_number':75,'batch':'PUC 1','exam_date':'2026-12-02','instructions':'Instructions'}
        for s in sections('odt_pcb'):
            data.update({s['key']+'-faculty':self.faculty.pk,s['key']+'-chapters':'Chapter typed manually',s['key']+'-topics':'Only selected portions; not a dropdown'})
        return data
    def test_patterns(self):
        for key,total in [('odt_pcb',40),('odt_pcm',30),('sit',40),('nmt',180),('oct',180)]:
            nums=[n for s in sections(key) for n in range(s['start'],s['start']+s['count'])]
            self.assertEqual(nums,list(range(1,total+1)))
        self.assertEqual([s['subject'] for s in sections('nmt')],['physics','chemistry','biology','biology'])
    def test_request_and_isolation(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse('internal_papers:create'),self.payload()).status_code,302)
        self.assertEqual(Assignment.objects.count(),3)
        self.client.force_login(self.faculty)
        self.assertContains(self.client.get(reverse('internal_papers:home')),'Chapter typed manually')
        self.assertEqual(self.client.get(reverse('internal_papers:create')).status_code,403)
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(reverse('internal_papers:home')),'Chapter typed manually')
        FacultyAccess.objects.filter(user=self.other).update(enabled=False)
        self.assertEqual(self.client.get(reverse('internal_papers:home')).status_code,403)
    def test_wrong_subject_rejected(self):
        self.client.force_login(self.admin)
        d=self.payload();d['chemistry-faculty']=self.other.pk
        self.assertEqual(self.client.post(reverse('internal_papers:create'),d).status_code,200)
        self.assertEqual(PaperRequest.objects.count(),0)
