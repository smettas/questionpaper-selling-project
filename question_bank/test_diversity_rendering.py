"""Regression checks for numeric diversity and native/export math rendering."""
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from question_bank.models import Chapter, Subtopic, Question
from question_bank.diversity import family_key, candidate_rows, excluded_families, replacement_id
from paper_builder.table_rows import content_rows
from native_api.views import blocks
from faculty_studio.core import allocate
from test_patterns.core import choose_section

PROBABILITY = "For two events A and B, P(A) = 2/3, P(B) = 2/5 and P(A ∪ B) = 14/15. Then P(A′ | B′) is"
VARIANT = "For two events A and B, P(A) = 5/8, P(B) = 1/3 and P(A ∩ B) = 1/4. Then P(A | B′) is"

class RenderingRegression(SimpleTestCase):
    def test_reported_question_and_multiline_math_not_tables(self):
        for text in (PROBABILITY, "Find |x| if x = -4.", "Find |A|.", "Statement I: |A| = 0.\nStatement II: |B| = 1.", "P(A | B) = 1/2\nP(B | A) = 1/3"):
            with self.subTest(text=text):
                self.assertTrue(all(isinstance(row,str) for row in content_rows(text)))
                self.assertTrue(all(row['type']=='paragraph' for row in blocks(text)))
        self.assertEqual(blocks(PROBABILITY)[0]['tokens'][0]['value'],PROBABILITY)
    def test_real_matching_with_math_inside_cells(self):
        text="List I | List II\n(A) |x| + 2 | (1) P(A | B)\n(B) 4 | (2) Four\nFind P(A | B)."
        rows=list(content_rows(text));self.assertEqual(rows[0][1],['(A) |x| + 2','(1) P(A | B)']);self.assertIsInstance(rows[1],str)
        result=blocks(text);self.assertEqual(result[0]['type'],'table');self.assertEqual(len(result[0]['rows'][1]),2);self.assertEqual(result[1]['type'],'paragraph')
    def test_binary_operation_grid(self):
        text='The operation is given by the table:\n∗ | 0 | 1 | 2\n0 | 0 | 1 | 2\n1 | 1 | 1 | 2\n2 | 2 | 2 | 2\nThe operation is'
        self.assertEqual(len(list(content_rows(text))[1][0]),4)
        self.assertEqual(len(blocks(text)[1]['rows'][1]),4)
    def test_numeric_family_and_distinct_concepts(self):
        self.assertEqual(family_key(1,'mathematics',PROBABILITY),family_key(2,'mathematics',VARIANT))
        self.assertEqual(family_key(3,'mathematics','Find the roots of x² − 5x + 6 = 0.'),family_key(4,'mathematics','Find the roots of x² − 7x + 10 = 0.'))
        self.assertNotEqual(family_key(3,'mathematics','Find the roots of x² − 5x + 6 = 0.'),family_key(4,'mathematics','Find the sum of roots of x² − 7x + 10 = 0.'))

class SelectionRegression(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.chapter=Chapter.objects.create(subject='mathematics',level=12,name='Probability')
        cls.topic=Subtopic.objects.create(chapter=cls.chapter,name='Conditional Probability')
        cls.rows=[]
        stems=[PROBABILITY,VARIANT,"A bag contains 4 red and 5 blue balls. Find the probability of drawing a blue ball.","A fair coin is tossed 3 times. Find the probability of exactly 2 heads."]
        for i,stem in enumerate(stems):
            cls.rows.append(Question.objects.create(subtopic=cls.topic,difficulty='easy',correct_option=1,active=True,fingerprint='diversity-test-'+str(i),structured={'stem':stem,'options':['1/9','2/9','1/3','2/3'],'hint':'Worked solution.','diagrams':[]}))
    def test_database_stem_projection_and_exclusion(self):
        rows=dict((row[0],key) for row,key in candidate_rows(Question.objects.all()))
        self.assertEqual(rows[self.rows[0].pk],rows[self.rows[1].pk]);self.assertEqual(len(set(rows.values())),3)
        blocked=excluded_families([self.rows[0].pk]);self.assertIn(rows[self.rows[1].pk],blocked)
        self.assertIn(replacement_id(Question.objects.all(),[self.rows[0].pk]),[q.pk for q in self.rows[2:]])
    def test_faculty_exact_slots_and_shortage(self):
        section={'label':'Mathematics','subject':'mathematics','chapters':[self.chapter.pk],'topics':[self.topic.pk],'difficulty':'easy','slots':['mcq']*3}
        picked=allocate({'sections':[section],'total':3});self.assertEqual(len(picked),3)
        self.assertEqual(len(set(picked)&{q.pk for q in self.rows[:2]}),1)
        with self.assertRaises(ValueError):allocate({'sections':[{**section,'slots':['mcq']*4}],'total':4})
    def test_syllabus_sample_diversity_and_replacement_exclusion(self):
        import json
        from django.contrib.auth import get_user_model
        self.client.force_login(get_user_model().objects.create_user("diversity-review"))
        url=reverse('syllabus_builder:sample')
        scope={'subject':'mathematics','chapters':[self.chapter.pk],'topics':[self.topic.pk],'difficulty':'easy','question_type':''}
        r=self.client.post(url,json.dumps({**scope,'count':3}),content_type='application/json');self.assertEqual(r.status_code,200,r.content)
        ids={q['id'] for q in r.json()['questions']};self.assertEqual(len(ids&{q.pk for q in self.rows[:2]}),1)
        r=self.client.post(url,json.dumps({**scope,'count':4}),content_type='application/json');self.assertEqual(r.status_code,409,r.content)
        r=self.client.post(url,json.dumps({**scope,'count':2,'exclude':[self.rows[0].pk]}),content_type='application/json');self.assertEqual(r.status_code,200,r.content);self.assertEqual({q['id'] for q in r.json()['questions']},{q.pk for q in self.rows[2:]})

    def test_pattern_picker_and_replace_keep_different_families(self):
        spec={'sections':{'mathematics':{'chapters':[self.chapter.pk],'topics':[self.topic.pk]}},'targets':{'mathematics':3}}
        rows=choose_section(spec,'mathematics');self.assertEqual(len(rows),3)
        self.assertEqual(len({r[0] for r in rows}&{q.pk for q in self.rows[:2]}),1)
        replacement=choose_section(spec,'mathematics',[self.rows[0].pk],count=1)
        self.assertIn(replacement[0][0],{q.pk for q in self.rows[2:]})
        with self.assertRaises(ValueError):choose_section(spec,'mathematics',count=4)
