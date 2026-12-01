from django.test import Client
from django.urls import reverse
from . import test_native_studio as native_tests
from .models import Assignment, SectionDraft, SectionEvent


class SubmissionHistoryTests(native_tests.NativeStudioTests):
    def test_submission_history_return_and_resubmit_only_one_subject(self):
        other=Assignment.objects.create(paper=self.paper,faculty=self.other,section='chemistry',subject='chemistry',start_number=11,count=1,pattern=['standard'],chapters='Other',topics='Other')
        other_d=SectionDraft.objects.create(assignment=other,status='approved',revision=7,selections=[],updated_by=self.admin)
        def lists():
            r=self.call('home',self.faculty).json()
            return [a['id'] for a in r['assignments']],[a['id'] for a in r['history']]
        self.assertEqual(lists(),([self.a.pk],[]))
        def submit(revision):
            return self.call('save',self.faculty,data={'id':self.a.pk,'revision':revision,'action':'submit','selections':[{'slot':0,'id':self.q.pk}]})
        self.assertEqual(submit(0).status_code,200)
        self.assertEqual(lists(),([],[self.a.pk]))
        self.assertEqual(self.call('home',self.other).json()['history'][0]['id'],other.pk)
        self.assertEqual(self.call('review',self.faculty,query={'id':self.a.pk,'offset':'0'}).json()['questions'][0]['question']['answer'],1)
        self.assertEqual(self.call('review',self.other,query={'id':self.a.pk,'offset':'0'}).status_code,403)
        self.assertEqual(self.call('replace',self.faculty,data={'id':self.a.pk,'revision':1,'slot':0,'chapter':[self.chapter.pk],'topic':[self.topic.pk]}).status_code,400)
        c=Client();c.force_login(self.faculty)
        self.assertContains(c.get(reverse('internal_papers:home')),'View submitted questions and answers')
        decision={'id':self.a.pk,'revision':1,'action':'return','comment':'Review question 1'}
        self.assertEqual(self.call('decision',self.faculty,data=decision).status_code,403)
        self.assertEqual(self.call('decision',self.admin,data=decision).status_code,200)
        self.assertEqual(lists(),([self.a.pk],[]))
        d=SectionDraft.objects.get(assignment=self.a)
        self.assertEqual(d.status,'returned');self.assertEqual(d.comment,'Review question 1');self.assertEqual(d.selections[0]['id'],self.q.pk)
        self.assertEqual(submit(2).status_code,200)
        self.assertEqual(lists(),([],[self.a.pk]))
        other_d.refresh_from_db();self.assertEqual((other_d.status,other_d.revision),('approved',7))
        self.assertEqual(list(SectionEvent.objects.filter(assignment=self.a).order_by('pk').values_list('action',flat=True)),['submit','return','submit'])

    def test_approved_subject_can_be_returned_replaced_and_approved_again(self):
        from question_bank.models import Question
        alternative=Question.objects.create(subtopic=self.topic,difficulty='easy',correct_option=2,artwork='',structured={'stem':'Another valid test question.','options':['One','Two','Three','Four'],'hint':'Option two is correct.','diagrams':[]},fingerprint='history-alternative',active=True)
        def submit(revision,qid):
            return self.call('save',self.faculty,data={'id':self.a.pk,'revision':revision,'action':'submit','selections':[{'slot':0,'id':qid}]})
        def decide(revision,action,comment=''):
            return self.call('decision',self.admin,data={'id':self.a.pk,'revision':revision,'action':action,'comment':comment})
        self.assertEqual(submit(0,self.q.pk).status_code,200)
        self.assertEqual(decide(1,'approve').status_code,200)
        self.assertEqual(decide(2,'return').status_code,400)
        self.assertEqual(decide(2,'return','Replace this question').status_code,200)
        self.assertEqual(decide(2,'return','Stale').status_code,409)
        r=self.call('replace',self.faculty,data={'id':self.a.pk,'revision':3,'slot':0,'chapter':[self.chapter.pk],'topic':[self.topic.pk]})
        self.assertEqual(r.status_code,200,r.content)
        self.assertEqual(r.json()['changed'],1)
        self.assertEqual(r.json()['selections'][0]['id'],alternative.pk)
        self.assertEqual(submit(4,alternative.pk).status_code,200)
        self.assertEqual(decide(5,'approve').status_code,200)
        d=SectionDraft.objects.get(assignment=self.a)
        self.assertEqual((d.status,d.revision,d.selections[0]['id']),('approved',6,alternative.pk))
        self.assertEqual(self.call('home',self.faculty).json()['assignments'],[])
        self.assertEqual(self.call('home',self.faculty).json()['history'][0]['status'],'approved')
