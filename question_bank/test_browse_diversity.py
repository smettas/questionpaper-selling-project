"""V2 regression checks, including both actual browsing HTTP endpoints."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.core import signing
from question_bank.models import Chapter, Subtopic, Question
from question_bank.diversity import family_key
from native_api.views import AUTH_SALT

class BrowseDiversityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user('browse-v2', password='test-password-long')
        cls.chapter = Chapter.objects.create(subject='mathematics',level=11,name='Statistics')
        cls.topic = Subtopic.objects.create(chapter=cls.chapter,name='Measures of Central Tendency')
        cls.means = set()
        for i in range(18):
            stem = 'The arithmetic mean of the observations ' + ', '.join(str(i+n) for n in range(4+i%6)) + ' is'
            cls.means.add(cls.make(i,stem).pk)
        # 13 additional genuinely distinct models (not numerical variants).
        for i, concept in enumerate(('median','mode','harmonic mean','geometric mean','range','variance','standard deviation','quartile deviation','mean deviation','coefficient of variation','interquartile range','sum','product'),100):
            cls.make(i,f'Find the {concept} of the observations 2, 3, 4, 5.')
        cls.hidden = cls.make(999,'Find the maximum of the observations 2, 3, 4, 5.',active=False)
        cls.hard = cls.make(998,'Find the minimum of the observations 2, 3, 4, 5.',difficulty='hard')
    @classmethod
    def make(cls,i,stem,active=True,difficulty='easy'):
        return Question.objects.create(subtopic=cls.topic,active=active,difficulty=difficulty,correct_option=1,fingerprint=f'browse-v2-{i}',structured={'stem':stem,'options':['1','2','3','4'],'hint':'Solution','diagrams':[]})
    def test_native_diverse_stable_pages_and_filter(self):
        token=signing.dumps({'uid':self.user.pk,'auth':self.user.get_session_auth_hash()},salt=AUTH_SALT)
        params={'subject':'mathematics','chapters':[self.chapter.pk],'topics':[self.topic.pk],'difficulty':'easy','page_size':'6','shuffle':'abc123'}
        def request(n):
            r=self.client.get('/api/mobile/v1/browse/',{**params,'page':n},HTTP_AUTHORIZATION='Bearer '+token)
            self.assertEqual(r.status_code,200,r.content);return r.json()
        pages=[request(n) for n in range(1,4)]
        self.assertEqual(pages[0]['count'],14);self.assertEqual(pages[0]['raw_count'],31)
        self.assertEqual(pages[0]['pages'],3);self.assertEqual(pages[0],request(1))
        ids=[q['id'] for page in pages for q in page['questions']]
        self.assertEqual(len(ids),14);self.assertEqual(len(set(ids)),14)
        self.assertEqual(len(set(ids)&self.means),1)
        self.assertNotIn(self.hidden.pk,ids);self.assertNotIn(self.hard.pk,ids)
        self.assertEqual(Question.objects.count(),33)
    def test_website_endpoint_uses_same_family_policy(self):
        from django.test import RequestFactory
        from paper_builder.views import browse_questions
        import json
        request=RequestFactory().get('/browse/',{'subject':'mathematics','chapter':self.chapter.pk,'topic':self.topic.pk,'difficulty':'easy','shuffle':'abc123'})
        request.user=self.user
        r=browse_questions(request);self.assertEqual(r.status_code,200,r.content)
        data=json.loads(r.content);self.assertEqual(data['count'],14);self.assertEqual(data['raw_count'],31)
        self.assertLessEqual(len({q['id'] for q in data['questions']}&self.means),1)
    def test_arithmetic_mean_different_list_length(self):
        self.assertEqual(family_key(1,'mathematics','The arithmetic mean of the observations 1, 2, 3, 4 is'),family_key(2,'mathematics','The arithmetic mean of the observations 5, 6, 7, 8, 9 is'))
