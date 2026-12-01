import json
from django.urls import reverse
from .test_workspace import WorkspaceTests
from .models import SectionDraft, SectionEvent
from question_bank.models import Question

class WorkflowTests(WorkspaceTests):
    def test_save_submit_review_and_return(self):
        self.a.count=1;self.a.pattern=['standard'];self.a.save()
        q=Question.objects.get(subtopic=self.topics[0]);self.client.force_login(self.faculty)
        url=reverse('internal_papers:save',args=[self.a.pk]);review=reverse('internal_papers:review',args=[self.a.pk]);decision=reverse('internal_papers:decision',args=[self.a.pk])
        def post(action,revision,entries):return self.client.post(url,json.dumps({'action':action,'revision':revision,'selections':entries}),content_type='application/json')
        entries=[{'slot':0,'id':q.pk,'visual_checked':True}]
        self.assertEqual(post('save',0,entries).status_code,200)
        self.assertEqual(post('save',0,entries).status_code,409)
        self.assertEqual(post('submit',1,[]).status_code,400)
        self.assertEqual(post('submit',1,entries).status_code,200)
        self.assertEqual(post('save',2,entries).status_code,400)
        self.assertEqual(self.client.get(review).status_code,403)
        self.client.force_login(self.other);self.assertEqual(post('save',2,entries).status_code,403)
        self.client.force_login(self.admin);self.assertEqual(self.client.get(review).status_code,200)
        self.assertEqual(self.client.post(decision,{'action':'approve','revision':2}).status_code,302)
        self.assertEqual(self.client.post(decision,{'action':'return','revision':3,'comment':'Check syllabus'}).status_code,302)
        self.assertEqual(SectionDraft.objects.get(assignment=self.a).status,'returned')
        self.assertEqual(SectionEvent.objects.filter(assignment=self.a).count(),4)
    def test_wrong_subject_and_unconfirmed_visual(self):
        self.client.force_login(self.faculty);url=reverse('internal_papers:save',args=[self.a.pk])
        for topic in (self.topics[0],self.topics[1]):
            q=Question.objects.get(subtopic=topic)
            r=self.client.post(url,json.dumps({'action':'save','revision':0,'selections':[{'slot':0,'id':q.pk}]}),content_type='application/json')
            self.assertEqual(r.status_code,400)
        self.assertFalse(SectionDraft.objects.exists())
