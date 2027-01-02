import unittest
from fractions import Fraction

from env.rules import TILES
from fair_rolls import enumerate_tails, value


class FairRolls(unittest.TestCase):
    def test_two_independent_rolls(self):
        counts = enumerate_tails()
        self.assertEqual(
            counts, {(True, True): 144, (True, False): 24, (False, False): 1128}
        )
        self.assertEqual(value((4, 5), "win")[0], Fraction(168, 1296))
        self.assertEqual(value((9,), "lose")[0], Fraction(144, 1296))

    def test_only_one_decision_changes(self):
        win, _, reach = value(TILES, "win")
        lose, _, reach_other = value(TILES, "lose")
        self.assertEqual(reach, reach_other)
        self.assertEqual(win - lose, reach * Fraction(24, 1296))
