"""Auto-filled papers, exact patterns, safe replacement and creation UX."""
import base64
import json
from io import BytesIO
from PIL import Image
from django.test import Client
from django.urls import reverse
from question_bank.models import Question
from . import test_native_studio as native_tests
from .models import SectionDraft, SectionEvent
from .patterns import sections
from .workflow import matches


class AutoPrepareTests(native_tests.NativeStudioTests):
    def payload(self, revision=0, **extra):
        return {'id':self.a.pk,'revision':revision,'chapter':[self.chapter.pk],'topic':[self.topic.pk],'difficulty':'',**extra}

    def add_questions(self, count, kind='mcq', visual=''):
        buf=BytesIO(); Image.new('RGB',(32,24),'white').save(buf,'PNG')
        image=base64.b64encode(buf.getvalue()).decode('ascii')
        for i in range(count):
            index=Question.objects.count()
            stem=f'Question {index}: choose the correct response.'
            if visual == 'graph': stem=f'Question {index}: interpret the graph and choose the correct response.'
            elif visual == 'diagram': stem=f'Question {index}: interpret the diagram and choose the correct response.'
            q=Question.objects.create(subtopic=self.topic,difficulty='hard',correct_option=2,artwork='',fingerprint='auto-test-'+str(index),question_kind=kind,question_visual=visual,structured={'stem':stem,'type':kind,'options':['One','Two','Three','Four'],'hint':'Option two is the worked solution.','diagrams':[{'placement':'question','png':image}] if visual else []})
            q.refresh_from_db()
            self.assertEqual((q.question_kind,q.question_visual),(kind,visual),'Fixture must survive normal bank classification.')

    def full_weekly_bank(self):
        self.paper.template='nmt';self.paper.duration=180;self.paper.save()
        self.a.count=45;self.a.pattern=sections('nmt')[0]['pattern'];self.a.save()
        self.add_questions(36)
        self.add_questions(6,'assertion-reason')
        self.add_questions(7,'statement')
        self.add_questions(5,'matching')
        self.add_questions(6,'mcq','graph')

    def test_full_45_exact_pattern_and_review(self):
        self.full_weekly_bank()
        r=self.call('auto_fill',self.faculty,data=self.payload())
        self.assertEqual(r.status_code,200,r.content)
        self.assertEqual(r.json()['count'],45,r.json());self.assertEqual(r.json()['missing'],[])
        self.assertEqual(r.json()['fallback_slots'],[])
        d=SectionDraft.objects.get(assignment=self.a)
        self.assertEqual(d.revision,1);self.assertEqual(d.status,'draft')
        self.assertEqual([e['slot'] for e in d.selections],list(range(45)))
        self.assertEqual(len({e['id'] for e in d.selections}),45)
        for e in d.selections:
            q=Question.objects.get(pk=e['id'])
            self.assertTrue(matches(self.a.pattern[e['slot']],q))
            self.assertEqual(q.subtopic,self.topic)
            self.assertFalse(e['fallback'])
            self.assertFalse(e['application_checked'])
            self.assertFalse(e['visual_checked'])
        pages=[];offset=0
        while offset is not None:
            r=self.call('review',self.faculty,query={'id':self.a.pk,'offset':str(offset)})
            self.assertEqual(r.status_code,200,r.content)
            self.assertEqual(r.json()['revision'],1)
            pages.extend(r.json()['questions']);offset=r.json()['next']
        self.assertEqual(len(pages),45)
        self.assertTrue(all(q['question']['answer'] in (1,2,3,4) and q['question']['hint_blocks'] for q in pages))
        # Auto-filled paper is not silently treated as visually/application reviewed.
        submit={'id':self.a.pk,'action':'submit','revision':1,'require_reviewed_snapshot':True,'selections':d.selections}
        self.assertEqual(self.call('save',self.faculty,data=submit).status_code,400)
        submit['selections']=[{**e,'visual_checked':True,'application_checked':True} for e in d.selections]
        self.assertEqual(self.call('save',self.faculty,data=submit).status_code,200)
        self.assertEqual(self.call('replace',self.faculty,data=self.payload(2,slot=0)).status_code,400)

    def test_existing_partial_draft_and_single_replacement(self):
        self.a.count=3;self.a.pattern=['standard']*3;self.a.save()
        self.add_questions(5)
        self.assertEqual(self.call('save',self.faculty,data={'id':self.a.pk,'action':'save','revision':0,'selections':[{'slot':0,'id':self.q.pk}]}).status_code,200)
        r=self.call('auto_fill',self.faculty,data=self.payload(1));self.assertEqual(r.status_code,200,r.content)
        d=SectionDraft.objects.get(assignment=self.a);before={e['slot']:e for e in d.selections}
        self.assertEqual(before[0]['id'],self.q.pk);self.assertEqual(len(before),3)
        self.assertEqual(self.call('auto_fill',self.faculty,data=self.payload(2)).json()['changed'],0)
        r=self.call('replace',self.faculty,data=self.payload(2,slot=1));self.assertEqual(r.status_code,200,r.content);self.assertEqual(r.json()['changed'],1)
        d.refresh_from_db();after={e['slot']:e for e in d.selections}
        self.assertNotEqual(before[1]['id'],after[1]['id'])
        self.assertEqual(before[0],after[0]);self.assertEqual(before[2],after[2]);self.assertEqual(d.revision,3)
        self.assertEqual(SectionEvent.objects.filter(assignment=self.a,action='replace').count(),1)
        self.assertEqual(self.call('replace',self.faculty,data=self.payload(2,slot=1)).status_code,400)

    def test_shortage_explicit_fallback_and_wrong_scope(self):
        self.a.count=2;self.a.pattern=['standard','graph'];self.a.save()
        self.add_questions(3)
        self.assertEqual(self.call('auto_fill',self.other,data=self.payload()).status_code,403)
        self.assertEqual(self.call('auto_fill',self.faculty,data=self.payload(chapter=[self.bio.pk],topic=[self.biotype.pk])).json()['count'],0)
        r=self.call('auto_fill',self.faculty,data=self.payload());self.assertEqual(r.status_code,200,r.content)
        self.assertEqual(r.json()['count'],1);self.assertEqual(r.json()['missing'],[{'slot':1,'pattern':'graph'}])
        r=self.call('auto_fill',self.faculty,data=self.payload(1,allow_fallback=True));self.assertEqual(r.json()['count'],2);self.assertEqual(r.json()['fallback_slots'],[1])
        d=SectionDraft.objects.get(assignment=self.a);old=d.selections[1]
        r=self.call('replace',self.faculty,data=self.payload(2,slot=1,difficulty='hard'));self.assertEqual(r.json()['changed'],1)
        d.refresh_from_db();self.assertNotEqual(d.selections[1]['id'],old['id']);self.assertTrue(d.selections[1]['fallback'])

    def test_review_snapshot_must_match_bank_at_submission(self):
        self.call('auto_fill',self.faculty,data=self.payload())
        d=SectionDraft.objects.get(assignment=self.a)
        self.q.correct_option=3;self.q.save(update_fields=['correct_option'])
        r=self.call('save',self.faculty,data={'id':self.a.pk,'action':'submit','revision':d.revision,'require_reviewed_snapshot':True,'selections':d.selections})
        self.assertEqual(r.status_code,400);self.assertIn('content changed',r.json()['error'])

    def test_web_preparation_and_two_stage_creation(self):
        url=reverse('internal_papers:create');c=Client();c.force_login(self.admin)
        r=c.get(url);self.assertContains(r,'Choose examination');self.assertNotContains(r,'Send paper request')
        r=c.get(url,{'template':'nmt'});self.assertContains(r,'45 questions',count=4);self.assertContains(r,'Long Term');self.assertContains(r,'PUC 1')
        r=c.get(url,{'template':'odt_pcm'});self.assertContains(r,'10 questions',count=3)
        c.force_login(self.faculty);endpoint=reverse('internal_papers:auto_prepare',args=[self.a.pk,'auto_fill'])
        r=c.post(endpoint,json.dumps(self.payload()),content_type='application/json');self.assertEqual(r.status_code,200,r.content);self.assertEqual(r.json()['count'],1)
        review=reverse('internal_papers:auto_prepare',args=[self.a.pk,'review']);self.assertEqual(c.get(review).json()['revision'],1)
        c.force_login(self.other);self.assertEqual(c.get(review).status_code,403)
        secure=Client(enforce_csrf_checks=True);secure.force_login(self.faculty)
        self.assertEqual(secure.post(endpoint,json.dumps(self.payload(1)),content_type='application/json').status_code,403)


    def test_replacement_never_recycles_saved_history(self):
        self.add_questions(5)
        # Explicit difficulty keeps the whole eligible pool available.
        Question.objects.filter(pk=self.q.pk).update(difficulty='hard')
        r=self.call('auto_fill',self.faculty,data=self.payload(difficulty='hard'))
        self.assertEqual(r.status_code,200,r.content)
        seen=set()
        for revision in range(1,7):
            d=SectionDraft.objects.get(assignment=self.a)
            self.assertNotIn(d.selections[0]['id'],seen)
            seen.add(d.selections[0]['id'])
            r=self.call('replace',self.faculty,data=self.payload(revision,slot=0,difficulty='hard'))
            self.assertEqual(r.status_code,200,r.content)
            self.assertEqual(r.json()['changed'],1 if revision<6 else 0)
        self.assertEqual(len(seen),6)

    def test_fallback_stays_within_selected_topic(self):
        from question_bank.models import Subtopic
        other=Subtopic.objects.create(chapter=self.chapter,name='Excluded topic')
        self.add_questions(5)
        Question.objects.create(subtopic=other,difficulty='hard',correct_option=1,active=True,
            fingerprint='out-of-scope',structured={'stem':'Excluded concept','options':['One','Two','Three','Four'],'hint':'Explanation','diagrams':[]})
        self.a.count=4;self.a.pattern=['standard','graph','matching','assertion_reason'];self.a.save()
        r=self.call('auto_fill',self.faculty,data=self.payload(allow_fallback=True))
        self.assertEqual(r.status_code,200,r.content)
        self.assertEqual(r.json()['count'],4)
        self.assertEqual(len(r.json()['fallback_slots']),3)
        d=SectionDraft.objects.get(assignment=self.a)
        self.assertEqual({e['topic'] for e in d.selections},{self.topic.name})

    def test_reset_keeps_history_and_rejects_stale_revision(self):
        self.add_questions(5)
        r=self.call('auto_fill',self.faculty,data=self.payload()); self.assertEqual(r.status_code,200,r.content)
        old=SectionDraft.objects.get(assignment=self.a).selections[0]['id']
        r=self.call('auto_fill',self.faculty,data={'id':self.a.pk,'revision':1,'reset':True}); self.assertEqual(r.status_code,200,r.content)
        self.assertEqual(r.json()['count'],0)
        self.assertEqual(self.call('auto_fill',self.faculty,data={'id':self.a.pk,'revision':1,'reset':True}).status_code,400)
        r=self.call('auto_fill',self.faculty,data=self.payload(2)); self.assertEqual(r.status_code,200,r.content)
        self.assertNotEqual(SectionDraft.objects.get(assignment=self.a).selections[0]['id'],old)

    def test_changed_scope_drops_old_questions_even_when_partial(self):
        from question_bank.models import Subtopic
        other=Subtopic.objects.create(chapter=self.chapter,name='New scope')
        self.a.count=2;self.a.pattern=['standard','graph'];self.a.save()
        self.add_questions(3)
        r=self.call('auto_fill',self.faculty,data=self.payload(allow_fallback=True));self.assertEqual(r.json()['count'],2)
        q=Question.objects.create(subtopic=other,difficulty='hard',correct_option=1,active=True,fingerprint='changed-scope-v3',structured={'stem':'A wholly different concept','options':['One','Two','Three','Four'],'hint':'Explanation','diagrams':[]})
        r=self.call('auto_fill',self.faculty,data=self.payload(1,topic=[other.pk]));self.assertEqual(r.status_code,200,r.content)
        self.assertEqual(r.json()['count'],1);self.assertEqual(r.json()['missing'],[{'slot':1,'pattern':'graph'}])
        self.assertEqual(SectionDraft.objects.get(assignment=self.a).selections[0]['id'],q.pk)
