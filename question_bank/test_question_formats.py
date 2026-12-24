import importlib
import json

from django.apps import apps as django_apps
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from question_bank.models import Chapter, Question, Subtopic
from question_bank.question_types import TYPE_KEYS, bucket, classify_question, numeric_option


class NumericalDetectionTests(SimpleTestCase):
    VALUES = ["4.5 × 10<sup>-3</sup> J", "2 m/s", "25%", "9:3:3:1", "$$\\frac{1}{2}$$ N", "√2", "2π rad", "zero",
              "100 kJ mol<sup>−1</sup>", "6.02 × 10^23", "1.2e-3 m", "3 x 10^8 m s^-1", "0.5 M", "46 chromosomes",
              "273 K", "−2.5 eV", "$$2\\sqrt{3}\\ \\text{m s}^{-1}$$", "12 Ω", "5 μF", "8 ATP", "22.4 L"]
    NOT_VALUES = ["mg/2", "2v", "√(2gh)", "mv/qB", "CH4", "sp3", "NaCl", "Both A and B", "None of these",
                  "1 and 2 only", "increases", "2πR", "v/√2", "I and III", "Mitochondria", "2gR"]

    def test_values_are_recognised(self):
        self.assertEqual([v for v in self.VALUES if not numeric_option(v)], [])

    def test_symbols_and_words_are_not_values(self):
        self.assertEqual([v for v in self.NOT_VALUES if numeric_option(v)], [])

    def content(self, options, stem="A body moves. Find its speed."):
        return {"stem": stem, "options": options}

    def test_physics_values_become_numericals(self):
        self.assertEqual(classify_question(self.content(["2 m/s", "4 m/s", "6 m/s", "8 m/s"]), "mcq", "physics"), ("numerical", ""))

    def test_one_none_of_these_is_allowed(self):
        self.assertEqual(classify_question(self.content(["2 J", "4 J", "6 J", "None of these"]), "", "chemistry")[0], "numerical")

    def test_symbolic_answers_stay_standard(self):
        self.assertEqual(classify_question(self.content(["mg", "2mg", "mg/2", "zero"]), "", "physics")[0], "mcq")

    def test_mathematics_is_never_split(self):
        self.assertEqual(classify_question(self.content(["1", "2", "3", "4"]), "", "mathematics")[0], "mcq")

    def test_formats_take_priority_over_numericals(self):
        stem = "Assertion (A): x\nReason (R): y"
        self.assertEqual(classify_question(self.content(["1", "2", "3", "4"], stem), "", "physics")[0], "assertion-reason")
        self.assertEqual(classify_question(self.content(["1", "2", "3", "4"], "Consider the statements"), "", "physics")[0], "statement")

    def test_diagrams_and_graphs_are_one_section(self):
        self.assertEqual(bucket("numerical", "graph"), "diagram")
        self.assertEqual(bucket("mcq", "diagram"), "diagram")
        self.assertEqual(bucket("numerical", ""), "numerical")
        self.assertEqual(TYPE_KEYS, ("mcq", "numerical", "assertion-reason", "statement", "matching", "diagram"))


class FormatApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.chapter = Chapter.objects.create(subject="physics", level=11, name="Format Chapter")
        cls.t1 = Subtopic.objects.create(chapter=cls.chapter, name="Format Topic One")
        cls.t2 = Subtopic.objects.create(chapter=cls.chapter, name="Format Topic Two")
        plan = [("mcq", ""), ("numerical", ""), ("assertion-reason", ""), ("statement", ""), ("matching", ""),
                ("mcq", "diagram"), ("numerical", "graph")]
        n = 0
        for topic in (cls.t1, cls.t2):
            for kind, visual in plan:
                for _ in range(3):
                    n += 1
                    q = Question.objects.create(subtopic=topic, difficulty=["easy", "moderate", "hard"][n % 3], correct_option=1,
                                                fingerprint=f"fmt-{n}",
                                                structured={"stem": f"Distinct stem {n}", "options": ["a", "b", "c", "d"]})
                    # Set formats directly: the save signal would classify from the text.
                    Question.objects.filter(pk=q.pk).update(question_kind=kind, question_visual=visual)
        cls.scope = {"subject": "physics", "chapters": [cls.chapter.id], "topics": [cls.t1.id, cls.t2.id],
                     "difficulty": "", "question_type": ""}

    def setUp(self):
        self.client.force_login(get_user_model().objects.create_user("format-user"))

    def counts(self, **extra):
        return self.client.get(reverse("syllabus_builder:counts"), {**self.scope, **extra}).json()

    def test_counts_show_six_sections_per_topic(self):
        data = self.counts()
        self.assertEqual(data["buckets"], {"mcq": 6, "numerical": 6, "assertion-reason": 6, "statement": 6,
                                           "matching": 6, "diagram": 12})
        self.assertEqual(sum(data["buckets"].values()), data["total"])
        topic = data["topic_breakdown"][str(self.t1.id)]
        self.assertEqual(topic["total"], 21)
        self.assertEqual(topic["types"]["diagram"], 6)
        self.assertEqual(sum(topic["difficulty"].values()), 21)
        self.assertEqual([f["key"] for f in data["formats"]], list(TYPE_KEYS))

    def test_numerical_and_merged_diagram_filters(self):
        self.assertEqual(self.counts(question_type="numerical")["total"], 6)
        self.assertEqual(self.counts(question_type="diagram")["total"], 12)
        self.assertEqual(self.counts(question_type="graph")["total"], 6)  # installed apps
        self.assertEqual(self.counts(question_type="mcq")["total"], 6)

    def sample(self, quotas):
        body = {**self.scope, "count": sum(quotas.values()), "quotas": quotas}
        return self.client.post(reverse("syllabus_builder:sample"), json.dumps(body), content_type="application/json")

    def test_quotas_draw_each_section(self):
        r = self.sample({"mcq": 2, "numerical": 3, "assertion-reason": 1, "statement": 1, "matching": 1, "diagram": 4})
        self.assertEqual(r.status_code, 200, r.content)
        got = [bucket(q["kind"], q["visual"]) for q in r.json()["questions"]]
        self.assertEqual(got.count("numerical"), 3)
        self.assertEqual(got.count("diagram"), 4)

    def test_old_app_quotas_still_work(self):
        old = {"mcq": 10, "assertion-reason": 1, "statement": 1, "matching": 1, "diagram": 2, "graph": 0}
        r = self.sample(old)
        self.assertEqual(r.status_code, 200, r.content)
        kinds = [q["kind"] for q in r.json()["questions"] if not q["visual"]]
        self.assertTrue(set(kinds) <= {"mcq", "numerical", "assertion-reason", "statement", "matching"})

    def test_catalog_lists_format_counts(self):
        from test_patterns.core import available_catalog
        chapters, topics = available_catalog()
        chapter = next(c for c in chapters if c["id"] == self.chapter.id)
        self.assertEqual(chapter["types"]["numerical"], 6)
        self.assertEqual(chapter["types"]["diagram"], 12)
        topic = next(t for t in topics if t["id"] == self.t2.id)
        self.assertEqual(sum(topic["types"].values()), topic["available"])


class NumericalMigrationTests(TestCase):
    def test_existing_value_mcqs_move_and_others_stay(self):
        physics = Subtopic.objects.create(chapter=Chapter.objects.create(subject="physics", level=11, name="Mig P"), name="T")
        maths = Subtopic.objects.create(chapter=Chapter.objects.create(subject="mathematics", level=11, name="Mig M"), name="T")
        def make(topic, key, options, kind="mcq"):
            q = Question.objects.create(subtopic=topic, difficulty="easy", correct_option=1, fingerprint=key,
                                        structured={"stem": "Find it", "options": options})
            Question.objects.filter(pk=q.pk).update(question_kind=kind)  # skip the save signal
            return q.pk
        value = make(physics, "m1", ["1 J", "2 J", "3 J", "4 J"])
        symbol = make(physics, "m2", ["mg", "2mg", "mg/2", "3mg"])
        statement = make(physics, "m3", ["1", "2", "3", "4"], "statement")
        algebra = make(maths, "m4", ["1", "2", "3", "4"])
        migration = importlib.import_module("question_bank.migrations.0006_numerical_questions")
        editor = type("Editor", (), {"connection": connection})()
        migration.mark_numericals(django_apps, editor)
        kinds = dict(Question.objects.values_list("pk", "question_kind"))
        self.assertEqual([kinds[value], kinds[symbol], kinds[statement], kinds[algebra]],
                         ["numerical", "mcq", "statement", "mcq"])
        migration.unmark_numericals(django_apps, editor)
        self.assertEqual(Question.objects.get(pk=value).question_kind, "mcq")

    def test_internal_standard_slots_accept_numericals(self):
        from internal_papers.workflow import matches
        from types import SimpleNamespace
        self.assertTrue(matches("standard", SimpleNamespace(question_kind="numerical", question_visual="")))
        self.assertTrue(matches("standard", SimpleNamespace(question_kind="mcq", question_visual="")))
        self.assertFalse(matches("standard", SimpleNamespace(question_kind="numerical", question_visual="graph")))


class SavedWorkAfterNumericalSplitTests(TestCase):
    """Work saved before the Numericals split must still approve and export."""

    def test_confirmed_substitute_now_labelled_numerical_is_accepted(self):
        from types import SimpleNamespace
        from internal_papers.workflow import validate_selections
        chapter = Chapter.objects.create(subject="physics", level=11, name="Substitute Chapter")
        topic = Subtopic.objects.create(chapter=chapter, name="Substitute Topic")
        q = Question.objects.create(subtopic=topic, difficulty="easy", correct_option=1, fingerprint="sub-1",
                                    structured={"stem": "Find the speed.", "options": ["2 m/s", "4 m/s", "6 m/s", "8 m/s"], "hint": "Use v = d/t.", "diagrams": []})
        Question.objects.filter(pk=q.pk).update(question_kind="numerical", question_visual="")
        a = SimpleNamespace(count=1, pattern=["assertion_reason"], subject="physics")
        rows = validate_selections(a, [{"slot": 0, "id": q.pk, "fallback": True}], submit=True, allow_unchecked=True)
        self.assertTrue(rows[0]["fallback"])
        with self.assertRaisesMessage(ValueError, "Unconfirmed question-type substitution."):
            validate_selections(a, [{"slot": 0, "id": q.pk}], submit=True, allow_unchecked=True)
