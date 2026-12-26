from io import StringIO

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from .difficulty_rubric import analyse
from .models import Chapter, Question, Subtopic

RECALL = {"stem": "Elbow joint is", "options": ["Ball and socket", "Pivot", "Gliding", "Hinge"],
          "hint": "(4) Hinge. The elbow is a hinge joint."}
ONE_STEP = {"stem": "A body weighs 392 N at a place where g = 9.8 m s⁻². Its mass is",
            "options": ["3841.6 kg", "40 kg", "39.2 kg", "41 kg"],
            "hint": "m = W/g = 392/9.8 = 40 kg (mass is the same everywhere)."}
TWO_STEP = {"stem": "The mass of KCl required to prepare 150 mL of its 0.25 M solution is (Atomic masses: Cl = 35.5 u, K = 39 u)",
            "options": ["2.794 g", "18.62 g", "0.0375 g", "2794 g"],
            "hint": "n = 0.25 × 0.15 = 0.0375 mol; mass = 0.0375 × 74.5 = 2.794 g."}
TWO_STAGE = {"stem": ("A bomb calorimeter is calibrated by burning 1.10 g of benzoic acid (M = 122 g mol−1, "
                      "ΔcU = −3227 kJ mol−1); the temperature rises by 1.99 K. Then 0.75 g of glucose "
                      "(M = 180 g mol−1) burnt in the same calorimeter raises the temperature by 3.13 K. "
                      "ΔcU of glucose per mole is"),
             "options": ["−6983.0 kJ mol−1", "+10983.3 kJ mol−1", "−61.0 kJ mol−1", "−10983.3 kJ mol−1"],
             "hint": ("Step 1: Ccal = (3227 kJ mol−1 × 1.10/122 mol)/1.99 K = 14.621 kJ K−1. Step 2: heat "
                      "released = 14.621 × 3.13 = 45.764 kJ; n = 0.75/180 = 0.00417 mol; ΔcU = −45.764/0.00417 "
                      "= −10983.3 kJ mol−1.")}
TITRATION = {"stem": ("50 mL of 0.2 mol L−1 CH3NH2 (Kb = 4.4 × 10−4) is titrated with 0.05 mol L−1 HCl at 298 K "
                      "(Kw = 1.0 × 10−14). The pH at the equivalence point is"),
             "options": ["5.89", "6.12", "5.52", "8.11"],
             "hint": ("Equivalence volume = 0.2 × 50/0.05 = 200 mL; total = 250 mL; [salt] = 10/250 = 0.04 M; "
                      "Kh = Kw/Kb = 2.27 × 10−11; [H+] = √(Kh × c) = 9.5 × 10−7; pH = 6.02.")}


class RubricTests(SimpleTestCase):
    def test_bands(self):
        self.assertEqual(analyse(RECALL, "mcq", "", "biology")["level"], "easy")
        self.assertEqual(analyse(ONE_STEP, "numerical", "", "physics")["level"], "easy")
        self.assertEqual(analyse(TWO_STEP, "numerical", "", "chemistry")["level"], "moderate")
        self.assertEqual(analyse(TWO_STAGE, "numerical", "", "chemistry")["level"], "hard")
        self.assertEqual(analyse(TITRATION, "numerical", "", "chemistry")["level"], "hard")

    def test_more_working_takes_longer(self):
        times = [analyse(q, "numerical", "", "chemistry")["seconds"] for q in (ONE_STEP, TWO_STEP, TWO_STAGE, TITRATION)]
        self.assertEqual(times, sorted(times))

    def test_length_alone_does_not_make_hard(self):
        long_recall = dict(RECALL, stem="In the human body, which type of joint is found between the humerus "
                                        "and the ulna at the elbow, allowing movement in one plane only?")
        self.assertNotEqual(analyse(long_recall, "mcq", "", "biology")["level"], "hard")

    def test_statements_and_visuals_add_time(self):
        two = {"stem": "Statement I: Mosses have rhizoids. Statement II: Gemmae are diploid.",
               "options": ["Both true", "Both false", "I true II false", "I false II true"], "hint": "I true, II false."}
        four = dict(two, stem="Consider the following statements: A. a is x. B. b is y. C. c is z. D. d is w. "
                              "How many of the above statements are correct?")
        self.assertLess(analyse(two, "statement", "", "biology")["seconds"],
                        analyse(four, "statement", "", "biology")["seconds"])
        self.assertLess(analyse(RECALL, "mcq", "", "biology")["seconds"],
                        analyse(RECALL, "mcq", "graph", "biology")["seconds"])

    def test_magnitude_bars_are_not_a_table(self):
        q = {"stem": "Two vectors of magnitudes 4 and 12 make 45°. The magnitude |A × B| is",
             "options": ["24√2", "16", "24", "−24√2"], "hint": "AB sin θ = 4 × 12 × sin 45° = 24√2."}
        self.assertEqual(analyse(q, "numerical", "", "physics")["flag"], "")

    def test_incomplete_questions_are_flagged_not_classified(self):
        self.assertEqual(analyse(dict(RECALL, options=["a", "b", "c"]))["flag"], "options-missing")
        self.assertEqual(analyse(dict(RECALL, options=["a", "a", "c", "d"]))["flag"], "options-repeated")
        self.assertEqual(analyse(dict(RECALL, stem=""))["flag"], "no-stem")
        self.assertEqual(analyse(dict(RECALL, stem=""))["level"], "")


class ClassifyCommandTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        originals = Subtopic.objects.create(chapter=Chapter.objects.create(subject="biology", level=11, name="Locomotion"), name="Joints")
        level_bank = Subtopic.objects.create(chapter=Chapter.objects.create(subject="biology", level=11, name="Locomotion", track="neet"), name="Joints")
        cls.recall = Question.objects.create(subtopic=originals, correct_option=4, difficulty="hard", fingerprint="r1", structured=RECALL)
        cls.broken = Question.objects.create(subtopic=originals, correct_option=1, difficulty="hard", fingerprint="r2",
                                             structured=dict(RECALL, options=["a", "b"]))
        cls.level = Question.objects.create(subtopic=level_bank, correct_option=4, difficulty="hard", fingerprint="r3", structured=RECALL)

    def run_command(self, *args):
        out = StringIO()
        call_command("classify_difficulty", *args, stdout=out)
        for q in (self.recall, self.broken, self.level):
            q.refresh_from_db()
        return out.getvalue()

    def test_dry_run_writes_nothing(self):
        Question.objects.update(solve_seconds=None)
        self.assertIn("Dry run", self.run_command())
        self.assertEqual(self.recall.difficulty, "hard")
        self.assertIsNone(self.recall.solve_seconds)

    def test_apply_reclassifies_originals_only_and_undo_restores(self):
        self.run_command("--apply")
        self.assertEqual((self.recall.difficulty, self.recall.original_difficulty), ("easy", "hard"))
        self.assertTrue(self.recall.solve_seconds)
        self.assertEqual((self.broken.difficulty, self.broken.review_flag), ("hard", "options-missing"))
        self.assertEqual(self.level.difficulty, "hard")  # level banks keep their uploaded level
        self.assertTrue(self.level.solve_seconds)
        self.run_command("--apply")  # running again changes nothing
        self.assertEqual((self.recall.difficulty, self.recall.original_difficulty), ("easy", "hard"))
        self.assertIn("Restored", self.run_command("--undo", "--apply"))
        self.assertEqual((self.recall.difficulty, self.recall.original_difficulty), ("hard", ""))

    def test_save_keeps_estimate(self):
        self.recall.structured = TITRATION
        self.recall.save()
        self.assertGreater(self.recall.solve_seconds, 120)
