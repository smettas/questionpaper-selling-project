import base64
import json
from io import BytesIO
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import Client, SimpleTestCase, TestCase

from paper_builder.paper_sets import build_sets, can_shuffle_options, instruction_lines
from question_bank.models import Chapter, Question, Subtopic
from question_bank.similarity import Guard, signature, similar
from syllabus_builder.models import PaperUsage

REWORDED = [
    "A ball is thrown vertically upward from the ground with initial velocity. Find maximum height reached by the ball.",
    "A ball thrown vertically upward from ground with some initial velocity. Calculate the maximum height reached by ball.",
]
DIFFERENT = "Which phenomenon explains the splitting of white light into its constituent colours through a glass prism?"


class WordingTests(SimpleTestCase):
    def test_reworded_stems_are_similar(self):
        self.assertTrue(similar(signature(REWORDED[0]), signature(REWORDED[1])))

    def test_different_questions_are_not(self):
        self.assertFalse(similar(signature(REWORDED[0]), signature(DIFFERENT)))
        self.assertFalse(similar(signature("The SI unit of electric charge measured in laboratory experiments is"),
                                 signature("The SI unit of magnetic flux measured in laboratory experiments is")))

    def test_short_stems_are_not_judged(self):
        self.assertIsNone(signature("Which is a vector?"))
        self.assertFalse(Guard(["Which is a vector?"]).clashes("Which is a vector?"))

    def test_guard_numbers_do_not_matter(self):
        guard = Guard([REWORDED[0].replace("ground", "ground 20 m")])
        self.assertTrue(guard.clashes(REWORDED[1]))
        self.assertFalse(guard.clashes(DIFFERENT))


def fake(kind="mcq", options=("2 m", "4 m", "6 m", "8 m"), hint="Use v² = 2gh.", correct=2):
    return SimpleNamespace(question_kind=kind, correct_option=correct,
                           structured={"stem": "s", "options": list(options), "hint": hint})


class SetTests(SimpleTestCase):
    def test_answer_follows_shuffled_options(self):
        q = fake()
        sections = [("Physics", [q, fake(correct=1), fake(correct=4), fake(correct=3)])]
        sets = build_sets(sections, 3, True, seed=7)
        self.assertEqual([letter for letter, _ in sets], ["A", "B", "C"])
        self.assertIs(sets[0][1], sections)  # set A is the reviewed paper
        for _, version in sets[1:]:
            self.assertEqual(len(version[0][1]), 4)
            for copied in version[0][1]:
                original = next(o for o in sections[0][1] if o.structured["hint"] == copied.structured["hint"]
                                and sorted(o.structured["options"]) == sorted(copied.structured["options"])
                                and o.structured["options"][o.correct_option - 1] == copied.structured["options"][copied.correct_option - 1])
                self.assertIsNotNone(original)
        self.assertEqual(q.structured["options"], ["2 m", "4 m", "6 m", "8 m"])  # bank copy untouched

    def test_unsafe_options_keep_their_order(self):
        self.assertFalse(can_shuffle_options(fake(kind="assertion-reason")))
        self.assertFalse(can_shuffle_options(fake(kind="statement")))
        self.assertFalse(can_shuffle_options(fake(options=("A", "B", "Both A and B", "None of these"))))
        self.assertFalse(can_shuffle_options(fake(hint="Hence option (2) is correct.")))
        self.assertTrue(can_shuffle_options(fake(hint="(2) Use v² = 2gh.")))
        self.assertTrue(can_shuffle_options(fake(kind="matching", options=("A-1, B-2", "A-2, B-1", "A-3, B-4", "A-4, B-3"))))

    def test_instruction_lines(self):
        self.assertEqual(instruction_lines("  Each question +4 \n\n Wrong answer  −1 "), ["Each question +4", "Wrong answer −1"])


class PremiumApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("premium", password="test-password-long", is_staff=True)
        cls.chapter = Chapter.objects.create(subject="physics", level=11, name="Motion in a Straight Line")
        cls.topic = Subtopic.objects.create(chapter=cls.chapter, name="Free fall")
        cls.rows = []
        for i, stem in enumerate([*REWORDED, DIFFERENT]):
            cls.rows.append(Question.objects.create(subtopic=cls.topic, correct_option=2, difficulty="easy",
                                                    fingerprint=f"premium-{i}",
                                                    structured={"stem": stem, "options": ["2 m", "4 m", "6 m", "8 m"],
                                                                "hint": "Use v² = 2gh.", "diagrams": []}))

    def setUp(self):
        cache.clear()
        self.client = Client(enforce_csrf_checks=True)
        self.token = self.client.post("/api/mobile/v1/login/", json.dumps({"username": "premium", "password": "test-password-long"}),
                                      content_type="application/json").json()["token"]

    def call(self, action, data=None, form=None):
        auth = {"HTTP_AUTHORIZATION": "Bearer " + self.token}
        if form is not None:
            return self.client.post(f"/api/mobile/v1/{action}/", form, **auth)
        if data is None:
            return self.client.get(f"/api/mobile/v1/{action}/", **auth)
        return self.client.post(f"/api/mobile/v1/{action}/", json.dumps(data), content_type="application/json", **auth)

    def scope(self, **extra):
        return {"subject": "physics", "chapters": [self.chapter.pk], "topics": [self.topic.pk], "difficulty": "",
                "question_type": "", **extra}

    def test_replacement_skips_reworded_repeat(self):
        for _ in range(8):
            r = self.call("sample", self.scope(count=1, exclude=[self.rows[0].pk]))
            self.assertEqual(r.status_code, 200, r.content)
            self.assertEqual(r.json()["questions"][0]["id"], self.rows[2].pk)

    def test_wording_guard_never_shortens_a_paper(self):
        r = self.call("sample", self.scope(count=2, exclude=[self.rows[2].pk]))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(len(r.json()["questions"]), 2)

    def export(self, ids, **extra):
        form = {"question_ids": json.dumps(ids), "title": "Weekly test", "output_format": "pdf", "arrangement": "separate",
                "start_number": "1", "option_layout": "four", "page_columns": "one", **extra}
        return self.call("export", form=form)

    def test_fresh_questions_skip_recent_papers(self):
        r = self.export([self.rows[2].pk])
        self.assertEqual(r.status_code, 200, r.content[:300])
        usage = PaperUsage.objects.get(owner=self.user)
        self.assertEqual(usage.question_ids, [self.rows[2].pk])
        history = self.call("history").json()
        self.assertEqual(history["papers"][0]["title"], "Weekly test")
        self.assertEqual(history["recent_questions"], 1)
        for _ in range(6):
            r = self.call("sample", self.scope(count=2, avoid_recent=True))
            self.assertEqual(r.status_code, 200, r.content)
            self.assertEqual(r.json()["fresh"], "all")
            self.assertNotIn(self.rows[2].pk, [q["id"] for q in r.json()["questions"]])
        r = self.call("sample", self.scope(count=3, avoid_recent=True))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["fresh"], "partial")

    def test_reuse_reopens_a_paper(self):
        self.export([self.rows[0].pk, self.rows[2].pk])
        pk = PaperUsage.objects.get().pk
        r = self.call("reuse", {"id": pk})
        self.assertEqual([q["id"] for q in r.json()["questions"]], [self.rows[0].pk, self.rows[2].pk])
        self.assertEqual(r.json()["questions"][0]["topic_id"], self.topic.pk)
        other = get_user_model().objects.create_user("someone-else")
        PaperUsage.objects.filter(pk=pk).update(owner=other)
        self.assertEqual(self.call("reuse", {"id": pk}).status_code, 400)

    def test_sets_and_instructions_export(self):
        from pypdfium2 import PdfDocument
        ids = [row.pk for row in self.rows]
        r = self.export(ids, sets="3", shuffle_options="on", instructions="Each correct answer: +4\nEach wrong answer: −1")
        self.assertEqual(r.status_code, 200, r.content[:300])
        names = [f["name"] for f in r.json()["files"]]
        self.assertEqual(names, ["Set A - Question Paper.pdf", "Set A - Answer Key.pdf", "Set B - Question Paper.pdf",
                                 "Set B - Answer Key.pdf", "Set C - Question Paper.pdf", "Set C - Answer Key.pdf"])
        paper = PdfDocument(BytesIO(base64.b64decode(r.json()["files"][2]["data"])))
        text = paper[0].get_textpage().get_text_range()
        self.assertIn("Instructions", text)
        self.assertIn("Set B", text)
        key = PdfDocument(BytesIO(base64.b64decode(r.json()["files"][1]["data"])))
        self.assertNotIn("Instructions", key[0].get_textpage().get_text_range())
        self.assertEqual(PaperUsage.objects.get().sets, 3)
        self.assertEqual(Question.objects.get(pk=ids[0]).correct_option, 2)

    def test_omr_sheet_and_answer_grid(self):
        from pypdfium2 import PdfDocument
        ids = [row.pk for row in self.rows]
        r = self.export(ids, sets="2", omr="on", answer_grid="on", start_number="11")
        self.assertEqual(r.status_code, 200, r.content[:300])
        files = {f["name"]: f["data"] for f in r.json()["files"]}
        for name in ("Set A - OMR Sheet.pdf", "Set A - Answer Grid.pdf", "Set B - OMR Sheet.pdf", "Set B - Answer Grid.pdf"):
            self.assertIn(name, files)
        sheet = PdfDocument(BytesIO(base64.b64decode(files["Set A - OMR Sheet.pdf"])))[0].get_textpage().get_text_range()
        self.assertIn("OMR ANSWER SHEET", sheet)
        self.assertIn("ROLL NO.", sheet)
        self.assertIn("11", sheet)
        grid = PdfDocument(BytesIO(base64.b64decode(files["Set A - Answer Grid.pdf"])))[0].get_textpage().get_text_range()
        self.assertIn("ANSWER GRID", grid)
        self.assertEqual(len(self.export(ids)["files"] if False else self.export(ids).json()["files"]), 2)
