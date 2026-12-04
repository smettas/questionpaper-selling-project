import unittest
from collections import Counter
from .mixed_difficulty import difficulty_counts, allocate_mixed


def bank(d, n, start=0, kind='mcq'):
    return [((i+start,1,1,d,kind,''),('id',i+start)) for i in range(n)]


class MixedDifficultyTests(unittest.TestCase):
    def test_totals(self):
        for n in (15,30,45,90,180):
            with self.subTest(n=n):
                counts={'easy':n//3,'moderate':n//3,'hard':n-2*(n//3)}
                actual=difficulty_counts({'difficulty':'mixed','difficulty_counts':counts},n)
                rows=allocate_mixed(['all']*n,actual,{'all':sum([bank(d,n,i*1000) for i,d in enumerate(counts)],[])})
                self.assertEqual(Counter(r[3] for r in rows),counts)
                self.assertEqual(len(set(r[0] for r in rows)),n)
    def test_zero_13_32(self):
        q={'easy':0,'moderate':13,'hard':32}
        rows=allocate_mixed(['a']*45,q,{'a':bank('moderate',13)+bank('hard',32,100)})
        self.assertEqual({d:sum(r[3]==d for r in rows) for d in q},q)
    def test_invalid(self):
        for q in ({'easy':0,'moderate':13,'hard':33},{'easy':-1,'moderate':14,'hard':32},{'easy':0.5,'moderate':12.5,'hard':32},{'easy':True,'moderate':12,'hard':32},{'easy':0,'moderate':13,'hard':31}):
            with self.subTest(q=q),self.assertRaises(ValueError): difficulty_counts({'difficulty':'mixed','difficulty_counts':q},45)
    def test_shortage(self):
        with self.assertRaisesRegex(ValueError,'Hard: requested 32, available 31'):
            allocate_mixed(['a']*45,{'easy':0,'moderate':13,'hard':32},{'a':bank('moderate',13)+bank('hard',31,100)})
    def test_type_quotas(self):
        groups=['matching']*5+['mcq']*10
        q={'easy':0,'moderate':5,'hard':10}
        rows=allocate_mixed(groups,q,{'matching':bank('moderate',5,0,'matching'),'mcq':bank('hard',10,100)})
        self.assertEqual([r[4] for r in rows],groups)
        self.assertEqual({d:sum(r[3]==d for r in rows) for d in q},q)
    def test_section_quotas(self):
        q={'easy':5,'moderate':5,'hard':5}
        groups=['a']*5+['b']*10
        rows=allocate_mixed(groups,q,{'a':bank('easy',5),'b':bank('moderate',5,100)+bank('hard',5,200)})
        self.assertEqual([r[3] for r in rows[:5]],['easy']*5)
        self.assertEqual({d:sum(r[3]==d for r in rows) for d in q},q)
    def test_family_conflict(self):
        with self.assertRaisesRegex(ValueError,'distinct templates'):
            allocate_mixed(['a','b'],{'easy':1,'moderate':1,'hard':0},{'a':bank('easy',1),'b':bank('moderate',1)})
    def test_legacy_payload(self):
        self.assertIsNone(difficulty_counts({},45))
        self.assertIsNone(difficulty_counts({'difficulty':''},45))
        self.assertEqual(difficulty_counts({'difficulty':'hard'},45),{'easy':0,'moderate':0,'hard':45})
    def test_same_difficulty_single_slot(self):
        for d in ('easy','moderate','hard'):
            q=difficulty_counts({'difficulty':d},1)
            rows=allocate_mixed(['a'],q,{'a':bank('easy',1)+bank('moderate',1,100)+bank('hard',1,200)})
            self.assertEqual(rows[0][3],d)
    def test_zero_quota_groups(self):
        self.assertEqual(len(allocate_mixed(['a'],{'easy':1,'moderate':0,'hard':0},{'a':bank('easy',1)})),1)
