from django.test import SimpleTestCase

from .pdf import _gap_plan


class ColumnFillTests(SimpleTestCase):
    def test_leftover_space_is_spread_between_questions(self):
        probe = {
            "gaps": [
                [1, 0, (1, 40, 40), True], [2, 0, (1, 40, 40), True], [3, 0, (1, 40, 40), False],
                [4, 0, (1, 307, 40), True], [5, 0, (1, 307, 40), False],
                [6, 0, (2, 40, 40), True], [7, 0, (2, 40, 40), False],
            ],
            "room": {(1, 40, 40): 61.5, (1, 307, 40): 500, (2, 40, 40): 300},
        }
        plan = _gap_plan(probe)
        # Two inner gaps share the 60pt that is left; the trailing gap stays.
        self.assertAlmostEqual(plan[1], 30)
        self.assertAlmostEqual(plan[2], 30)
        self.assertNotIn(3, plan)
        # A large hole is filled only up to the cap per gap.
        self.assertEqual(plan[4], 40)
        # The last column of the paper keeps its natural spacing.
        self.assertNotIn(6, plan)

    def test_answer_key_last_column_is_left_natural(self):
        probe = {
            "gaps": [[1, 0, (1, 40, 40), True], [2, 0, (1, 40, 40), False],
                     [3, 1, (2, 40, 40), True], [4, 1, (2, 40, 40), False]],
            "room": {(1, 40, 40): 20, (2, 40, 40): 20},
        }
        self.assertEqual(_gap_plan(probe), {})
