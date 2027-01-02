import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy"), "needs NumPy")
class Evidence(unittest.TestCase):
    def test_audit_requires_one_row_per_condition_and_seed(self):
        from audit import index_trials

        row = {"condition": "win", "seed": "2", "trial": "0"}
        for rows in (
            [],
            [row, row],
            [row, dict(row, seed="3")],
            [dict(row, trial="1")],
        ):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                index_trials(rows, [2], ["win"])

    def test_same_tick_lift_does_not_protect_value(self):
        from audit import rescore

        lifts = [{"plot": 0, "t": 14.10}, {"plot": 1, "t": 14.09}]
        self.assertEqual(rescore(lifts, [2, 1], 14.10), 13)
        self.assertEqual(rescore(lifts, [2, 1], 14.11), 15)
