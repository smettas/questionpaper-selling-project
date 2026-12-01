"""Regression coverage for the bearer-authenticated internal workflow."""
import base64
import hashlib
import json
from datetime import date
from io import BytesIO
from zipfile import ZipFile
from django.contrib.auth import get_user_model
from django.core import signing
from django.test import Client, TestCase
from native_api.views import AUTH_SALT
from question_bank.models import Chapter, Subtopic, Question
from .models import Assignment, FacultyAccess, GeneratedPaper, PaperRequest, SectionDraft
from .patterns import sections


class NativeStudioTests(TestCase):
    def setUp(self):
        U=get_user_model()
        self.admin=U.objects.create_superuser(username='native-internal-admin',password='Example-Strong-Password-123')
        self.faculty=U.objects.create_user(username='native-internal-faculty')
        self.other=U.objects.create_user(username='native-internal-other')
        self.public=U.objects.create_user(username='native-internal-public')
        for u in (self.faculty,self.other):
            FacultyAccess.objects.create(user=u,physics=True,chemistry=True,biology=True,mathematics=True)
        self.paper=PaperRequest.objects.create(template='odt_pcb',test_number=75,batch='PUC 1',exam_date=date(2026,12,2),duration=30,created_by=self.admin)
        spec=sections('odt_pcb')[0]
        self.a=Assignment.objects.create(paper=self.paper,faculty=self.faculty,section=spec['key'],subject=spec['subject'],start_number=spec['start'],count=spec['count'],pattern=spec['pattern'],chapters='Motion',topics='Full chapter')
        self.a.count=1;self.a.pattern=['standard'];self.a.save()
        self.chapter=Chapter.objects.create(subject='physics',level=11,name='Motion test')
        self.topic=Subtopic.objects.create(chapter=self.chapter,name='Velocity test')
        self.q=Question.objects.create(subtopic=self.topic,difficulty='easy',correct_option=1,artwork='',structured={'stem':'A test question with four options.','options':['One','Two','Three','Four'],'hint':'A verified solution.','diagrams':[]},fingerprint='native-test-physics',active=True)
        self.bio=Chapter.objects.create(subject='biology',level=12,name='Biology test')
        self.biotype=Subtopic.objects.create(chapter=self.bio,name='Biology topic')
        self.bioq=Question.objects.create(subtopic=self.biotype,difficulty='easy',correct_option=2,artwork='',structured=self.q.structured,fingerprint='native-test-bio',active=True)
        self.c=Client(enforce_csrf_checks=True)

    def call(self, action, user=None, data=None, query=None):
        url='/api/mobile/v1/internal-studio/'+action+'/'
        auth={}
        if user is not None:auth['HTTP_AUTHORIZATION']='Bearer '+signing.dumps({'uid':user.pk,'auth':user.get_session_auth_hash()},salt=AUTH_SALT)
        return self.c.get(url,query or {},**auth) if data is None else self.c.post(url,json.dumps(data),content_type='application/json',**auth)

    def test_bearer_only_and_isolation(self):
        self.assertEqual(self.call('home').status_code,401)
        self.c.force_login(self.admin)
        self.assertEqual(self.call('home').status_code,401)
        self.assertEqual(self.call('home',self.public).status_code,403)
        self.assertEqual(self.call('home',self.other).json()['assignments'],[])
        self.assertEqual(self.call('workspace',self.other,query={'id':self.a.pk}).status_code,403)
        self.assertEqual(self.call('setup',self.faculty).status_code,403)
        self.assertEqual(self.call('completed',self.faculty).status_code,403)
        self.assertEqual(self.call('generate',self.faculty,data={'id':self.paper.pk}).status_code,403)
        self.assertEqual(self.call('home',self.faculty).json()['assignments'][0]['id'],self.a.pk)
        FacultyAccess.objects.filter(user=self.faculty).update(enabled=False)
        self.assertEqual(self.call('workspace',self.faculty,query={'id':self.a.pk}).status_code,403)

    def test_catalog_question_filter_and_usage(self):
        Chapter.objects.create(subject='physics',level=12,name='Empty physics chapter')
        r=self.call('workspace',self.faculty,query={'id':self.a.pk})
        self.assertEqual(r.status_code,200)
        self.assertEqual({x['total'] for x in r.json()['chapters']},{0,1})
        GeneratedPaper.objects.create(paper=self.paper,generated_by=self.admin,fingerprint='u'*64,archive=b'',archive_sha256=hashlib.sha256(b'').hexdigest(),metadata={'question_ids':[self.q.pk]})
        query={'id':self.a.pk,'chapter':[self.chapter.pk,self.bio.pk],'topic':[self.topic.pk,self.biotype.pk]}
        r=self.call('questions',self.faculty,query=query)
        self.assertEqual(r.status_code,200)
        self.assertEqual([x['id'] for x in r.json()['questions']],[self.q.pk])
        self.assertTrue(r.json()['questions'][0]['recently_used'])
        self.assertEqual(self.call('questions',self.faculty,query={**query,'difficulty':'invalid'}).status_code,400)

    def test_save_submit_snapshot_review(self):
        def save(user,revision,action='save',qid=None):
            return self.call('save',user,data={'id':self.a.pk,'revision':revision,'action':action,'selections':[{'slot':0,'id':qid or self.q.pk}]})
        self.assertEqual(save(self.faculty,0,qid=self.bioq.pk).status_code,400)
        self.assertEqual(save(self.faculty,0).status_code,200)
        self.assertEqual(save(self.faculty,0).status_code,409)
        self.assertEqual(save(self.faculty,1,'submit').status_code,200)
        self.assertEqual(save(self.faculty,2).status_code,400)
        q=self.call('selected',self.admin,query={'id':self.a.pk,'slot':'0'}).json()['question']
        self.assertEqual(q['answer'],1)
        self.assertEqual(len(q['options']),4)
        decision={'id':self.a.pk,'revision':2,'action':'approve','comment':''}
        self.assertEqual(self.call('decision',self.faculty,data=decision).status_code,403)
        self.assertEqual(self.call('decision',self.admin,data=decision).status_code,200)
        self.assertEqual(SectionDraft.objects.get(assignment=self.a).status,'approved')
        self.assertTrue(any('approve' in n['text'] for n in self.call('notifications',self.faculty).json()['notifications']))
        self.assertEqual(self.call('selected',self.other,query={'id':self.a.pk,'slot':'0'}).status_code,403)

    def test_create_and_reassign(self):
        payload={'template':'odt_pcm','test_number':99,'batch':'PUC 1','exam_date':'2026-12-03','deadline':'','instructions':'','parts':{s['key']:{'faculty':str(self.faculty.pk),'chapters':'Free text chapters','topics':'Free text topics'} for s in sections('odt_pcm')}}
        self.assertEqual(self.call('create',self.faculty,data=payload).status_code,403)
        r=self.call('create',self.admin,data=payload);self.assertEqual(r.status_code,200)
        p=PaperRequest.objects.get(pk=r.json()['paper']);self.assertEqual(p.duration,30);self.assertEqual(p.assignments.count(),3)
        self.assertEqual(p.assignments.first().topics,'Free text topics')
        reassign={'id':self.a.pk,'faculty':self.other.pk,'mode':'keep','reason':'Faculty unavailable','original':self.faculty.pk,'revision':0}
        self.assertEqual(self.call('reassign',self.admin,data=reassign).status_code,200)
        self.assertEqual(self.call('workspace',self.faculty,query={'id':self.a.pk}).status_code,403)
        self.assertEqual(self.call('workspace',self.other,query={'id':self.a.pk}).status_code,200)

    def test_download_privacy_and_integrity(self):
        f=BytesIO()
        with ZipFile(f,'w') as z:z.writestr('Answer_Key.pdf',b'%PDF-test')
        raw=f.getvalue();v=GeneratedPaper.objects.create(paper=self.paper,generated_by=self.admin,fingerprint='d'*64,archive=raw,archive_sha256=hashlib.sha256(raw).hexdigest(),metadata={'title':'Test'})
        query={'id':v.pk,'name':'Answer_Key.pdf'}
        self.assertEqual(self.call('download',self.faculty,query=query).status_code,403)
        self.assertEqual(base64.b64decode(self.call('download',self.admin,query=query).json()['files'][0]['data']),b'%PDF-test')
        self.assertEqual(self.call('download',self.admin,query={**query,'name':'../secret'}).status_code,400)
        v.archive_sha256='x'*64;v.save(update_fields=['archive_sha256'])
        self.assertEqual(self.call('download',self.admin,query=query).status_code,409)
