from django.core.management import call_command
from django.test import TestCase

from .diversity import LazyStems, candidate_rows, family_key
from .models import Chapter, Question, Subtopic


class StoredKeyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        chapter = Chapter.objects.create(subject="chemistry", level=11, name="Some Basic Concepts")
        cls.topic = Subtopic.objects.create(chapter=chapter, name="Mole concept")

    def make(self, stem, n):
        return Question.objects.create(subtopic=self.topic, correct_option=1, difficulty="easy",
                                       fingerprint=f"k{n}", structured={"stem": stem, "options": ["a", "b", "c", "d"]})

    def test_save_stores_keys_matching_the_stem(self):
        a = self.make("Calculate the number of moles in 18 g of water sample taken here.", 1)
        b = self.make("Calculate the number of moles in 36 g of water sample taken here.", 2)
        c = self.make("Which gas is evolved when zinc reacts with dilute acid?", 3)
        self.assertTrue(a.family)
        self.assertEqual(a.family, b.family)  # same question, numbers changed
        self.assertEqual(c.family, "")         # no numbers: a unique question
        self.assertEqual(len(c.wording), 32)
        rows = dict((row[0], key) for row, key in candidate_rows(Question.objects.all()))
        for q in (a, b, c):
            self.assertEqual(rows[q.pk], family_key(q.pk, "chemistry", q.structured["stem"]))

    def test_rows_without_keys_fall_back_and_fill_command_fixes_them(self):
        q = self.make("Calculate the number of moles in 44 g of carbon dioxide gas taken.", 4)
        Question.objects.filter(pk=q.pk).update(family=None, wording="")
        rows = dict(candidate_rows(Question.objects.filter(pk=q.pk)))
        self.assertEqual(next(iter(rows.values())), family_key(q.pk, "chemistry", q.structured["stem"]))
        call_command("fill_question_keys", verbosity=0)
        q.refresh_from_db()
        self.assertTrue(q.family)

    def test_lazy_stems_reads_only_what_is_asked(self):
        q = self.make("Which gas is evolved when zinc reacts with dilute acid?", 5)
        stems = LazyStems()
        with self.assertNumQueries(1):
            self.assertEqual(stems.get(q.pk), q.structured["stem"])
            self.assertEqual(stems.get(q.pk), q.structured["stem"])
        self.assertIsNone(stems.get(10 ** 9))
