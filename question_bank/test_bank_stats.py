"""The shared count table: same numbers as the database, cached, and refreshed on edits."""
import json

from django.contrib.auth import get_user_model
from django.test import Client, TestCase, override_settings

from question_bank import bank_stats
from question_bank.models import Chapter, Question, Subtopic

OPTIONS = ["2 m", "4 m", "6 m", "8 m"]


def make(topic, n, difficulty="easy", kind="mcq", visual=""):
    for i in range(n):
        Question.objects.create(subtopic=topic, correct_option=1, difficulty=difficulty, question_kind=kind,
                                question_visual=visual, fingerprint=f"{topic.pk}-{difficulty}-{kind}-{visual}-{i}-{Question.objects.count()}")


@override_settings(BANK_STATS_TTL=600)
class BankStatsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user("stats", password="test-password-long")
        cls.physics = Chapter.objects.create(subject="physics", level=11, name="Motion in a Plane")
        cls.chem = Chapter.objects.create(subject="chemistry", level=11, name="Structure of Atom")
        cls.t1 = Subtopic.objects.create(chapter=cls.physics, name="Projectile motion")
        cls.t2 = Subtopic.objects.create(chapter=cls.physics, name="Relative velocity")
        cls.t3 = Subtopic.objects.create(chapter=cls.chem, name="Quantum numbers")

    def setUp(self):
        bank_stats.invalidate()
        # Bypass the classifier (it reads structured text): set formats directly.
        make(self.t1, 3, "easy"); make(self.t1, 2, "hard", "numerical"); make(self.t2, 4, "moderate", "statement")
        make(self.t2, 1, "easy", "mcq", "graph"); make(self.t3, 5, "hard")
        Question.objects.filter(fingerprint__contains="-numerical-").update(question_kind="numerical")
        Question.objects.filter(fingerprint__contains="-statement-").update(question_kind="statement")
        Question.objects.filter(fingerprint__contains="-graph-").update(question_visual="graph")
        bank_stats.invalidate()
        self.client = Client()
        token = self.client.post("/api/mobile/v1/login/", json.dumps({"username": "stats", "password": "test-password-long"}),
                                 content_type="application/json").json()["token"]
        self.auth = {"HTTP_AUTHORIZATION": "Bearer " + token}

    def test_table_cells(self):
        row = bank_stats.table_for("physics")["topics"][str(self.t1.pk)]
        self.assertEqual(row[bank_stats.cell("mcq", "easy")], 3)
        self.assertEqual(row[bank_stats.cell("numerical", "hard")], 2)
        self.assertEqual(sum(row), 5)
        graph = bank_stats.table_for("physics")["topics"][str(self.t2.pk)]
        self.assertEqual(graph[bank_stats.cell("diagram", "easy")], 1)  # graphs count as diagrams
        self.assertNotIn(str(self.t3.pk), bank_stats.table_for("physics")["topics"])

    def test_stats_endpoint_and_version(self):
        r = self.client.get("/api/mobile/v1/stats/?subject=physics", **self.auth).json()
        self.assertEqual(r["formats"][0], "mcq")
        self.assertEqual(set(r["topics"]), {str(self.t1.pk), str(self.t2.pk)})
        same = self.client.get(f"/api/mobile/v1/stats/?subject=physics&v={r['version']}", **self.auth).json()
        self.assertEqual(same, {"version": r["version"], "unchanged": True})
        self.assertEqual(self.client.get("/api/mobile/v1/stats/?subject=history", **self.auth).status_code, 400)
        self.assertEqual(self.client.get("/api/mobile/v1/stats/?subject=physics").status_code, 401)

    def test_saving_a_question_refreshes_counts(self):
        before = bank_stats.table_for("physics")["version"]
        make(self.t1, 1, "moderate")
        after = bank_stats.table_for("physics")
        self.assertNotEqual(before, after["version"])
        self.assertEqual(after["topics"][str(self.t1.pk)][bank_stats.cell("mcq", "moderate")], 1)

    def test_counts_endpoint_uses_table(self):
        query = f"subject=physics&chapters={self.physics.pk}&topics={self.t1.pk}&topics={self.t2.pk}"
        r = self.client.get(f"/api/mobile/v1/counts/?{query}&question_type=numerical&difficulty=", **self.auth).json()
        self.assertEqual(r["total"], 2)
        self.assertEqual(r["scope_total"], 10)
        self.assertEqual(r["type_counts"]["statement"], 4)
        legacy = self.client.get(f"/api/mobile/v1/counts/?{query}&question_type=graph&difficulty=", **self.auth).json()
        self.assertEqual(legacy["total"], 1)

    def test_catalog_counts(self):
        r = self.client.get("/api/mobile/v1/catalog/", **self.auth).json()
        chapter = next(c for c in r["chapters"] if c["id"] == self.physics.pk)
        self.assertEqual(chapter["available"], 10)
        self.assertEqual(chapter["types"], {"mcq": 3, "numerical": 2, "statement": 4, "diagram": 1})
        topic = next(t for t in r["topics"] if t["id"] == self.t1.pk)
        self.assertEqual(topic["difficulty"], {"easy": 3, "hard": 2})


@override_settings(BANK_STATS_TTL=600)
class LevelTrackTests(TestCase):
    """High level sections are separate chapters that never show in the regular bank."""

    def setUp(self):
        bank_stats.invalidate()
        self.user = get_user_model().objects.create_user("levels", password="test-password-long")
        self.client = Client()
        token = self.client.post("/api/mobile/v1/login/", json.dumps({"username": "levels", "password": "test-password-long"}),
                                 content_type="application/json").json()["token"]
        self.auth = {"HTTP_AUTHORIZATION": "Bearer " + token}

    def write(self, rows, track="kcet"):
        import tempfile, os
        handle, path = tempfile.mkstemp(suffix=".json")
        os.close(handle)
        with open(path, "w", encoding="utf-8") as f:
            json.dump({"subject": "chemistry", "class": 11, "track": track, "chapter": "Some Basic Concepts of Chemistry", "questions": rows}, f)
        self.addCleanup(os.remove, path)
        return path

    def row(self, stem, answer=2, kind="mcq"):
        return {"topic": "Mole concept", "type": kind, "stem": stem, "options": ["1 mol", "2 mol", "3 mol", "4 mol"], "answer": answer,
                "hint": "Moles = mass divided by molar mass."}

    def test_import_and_separation(self):
        from django.core.management import call_command
        bank = Chapter.objects.create(subject="chemistry", level=11, name="Some Basic Concepts of Chemistry")
        make(Subtopic.objects.create(chapter=bank, name="Mole concept"), 2)
        rows = [self.row("How many moles are present in 36 g of water, molar mass 18 g per mol?"),
                self.row("How many moles of oxygen atoms are present in one mole of carbon dioxide gas?", 2)]
        call_command("import_level_bank", self.write(rows), "--publish", stdout=__import__("io").StringIO())
        level = Chapter.objects.get(track="kcet")
        self.assertEqual(level.name, bank.name)  # same name, separate section
        q = Question.objects.get(subtopic__chapter=level, structured__stem__startswith="How many moles are present")
        self.assertEqual((q.correct_option, q.difficulty, q.active), (2, "moderate", True))
        self.assertTrue(q.structured["hint"].startswith("(2) 2 mol."))
        regular = self.client.get("/api/mobile/v1/catalog/", **self.auth).json()
        self.assertEqual([c["id"] for c in regular["chapters"]], [bank.pk])
        kcet = self.client.get("/api/mobile/v1/catalog/?track=kcet", **self.auth).json()
        self.assertEqual([c["id"] for c in kcet["chapters"]], [level.pk])
        self.assertEqual(kcet["chapters"][0]["available"], 2)
        self.assertEqual(self.client.get("/api/mobile/v1/catalog/?track=board", **self.auth).status_code, 400)
        # A paper from the level section samples only its own questions.
        topic = Subtopic.objects.get(chapter=level)
        r = self.client.post("/api/mobile/v1/sample/", json.dumps({"subject": "chemistry", "chapters": [level.pk], "topics": [topic.pk], "count": 2, "difficulty": ""}),
                             content_type="application/json", **self.auth).json()
        self.assertEqual({x["chapter_id"] for x in r["questions"]}, {level.pk})

    def test_import_rejects_repeats_and_bad_rows(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        stem = "How many moles are present in 36 g of water, molar mass 18 g per mol?"
        with self.assertRaisesMessage(CommandError, "repeats an earlier question"):
            call_command("import_level_bank", self.write([self.row(stem), self.row(stem)]), "--dry-run")
        bad = self.row("How many moles of oxygen atoms are present in one mole of carbon dioxide?")
        bad["options"] = ["1", "1", "2", "3"]
        with self.assertRaisesMessage(CommandError, "options repeat"):
            call_command("import_level_bank", self.write([bad]), "--dry-run")

    def test_replace_hides_old_set_and_allows_rewording(self):
        from io import StringIO
        from django.core.management import call_command
        kept = "How many moles are present in 36 g of water, molar mass 18 g per mol?"
        old = "How many moles of oxygen atoms are present in one mole of carbon dioxide gas?"
        call_command("import_level_bank", self.write([self.row(kept), self.row(old)]), "--publish", stdout=StringIO())
        level = Chapter.objects.get(track="kcet")
        retired = Question.objects.get(subtopic__chapter=level, structured__stem=old)
        # A close rewording of the old question is refused while the old one is in the bank...
        new = "How many moles of oxygen atoms are present in one mole of carbon dioxide?"
        rows = [self.row(kept, 3), self.row(new)]
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            call_command("import_level_bank", self.write(rows), "--dry-run", "--update")
        # ...but --replace takes the file as the whole set.
        out = StringIO()
        call_command("import_level_bank", self.write(rows), "--publish", "--replace", stdout=out)
        self.assertIn("Hid 1 questions", out.getvalue())
        live = Question.objects.filter(subtopic__chapter=level, active=True)
        self.assertEqual(sorted(q.structured["stem"] for q in live), sorted([kept, new]))
        self.assertEqual(live.get(structured__stem=kept).correct_option, 3)  # refreshed, not duplicated
        retired.refresh_from_db()
        self.assertFalse(retired.active)  # hidden, not deleted

    def test_import_rejects_number_only_twins(self):
        from django.core.management import call_command
        from django.core.management.base import CommandError
        rows = [self.row("The number of significant figures in 0.0025 is"), self.row("The number of significant figures in 2.500 is", 4)]
        with self.assertRaisesMessage(CommandError, "only the numbers changed"):
            call_command("import_level_bank", self.write(rows), "--dry-run")
