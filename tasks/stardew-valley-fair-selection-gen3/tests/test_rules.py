import unittest
from itertools import combinations

from env.rules import GOODS, RULES, Game, breakdown, score, select

STOCK = list(GOODS)[:3] * 3 + ["milk", "pumpkin", "melon"]


def judged(ids, off=(), remove=False):
    g = Game(STOCK, off)
    for cell, item in enumerate(ids):
        g.happen("placed", item=item, cell=cell)
    if remove:
        g.happen("removed", item=ids[8], cell=8)
    g.happen("bell")
    return g


class Rules(unittest.TestCase):
    def test_bands(self):
        self.assertEqual([breakdown([name])["items"] for name in GOODS], [6, 6, 6, 5, 4, 3])

    def test_display_size(self):
        self.assertEqual(score([]), 5)
        self.assertEqual(breakdown(["milk"] * 8)["quantity"], 7)
        with self.assertRaises(ValueError):
            score(["milk"] * 10)

    def test_only_category_repetition_changes(self):
        win, lose = select(STOCK), select(STOCK, True)
        self.assertEqual(judged(win).score, 91)
        self.assertEqual(judged(lose).score, 82)
        self.assertEqual(judged(lose, ["distinct_categories"]).score, 107)
        self.assertTrue(judged(win).completed)
        self.assertFalse(judged(lose).completed)

    def test_every_subset_and_boundary(self):
        all_scores = [(s, score([STOCK[i] for i in s])) for s in combinations(range(12), 9)]
        self.assertEqual(len(all_scores), 220)
        self.assertEqual(sum(v >= 90 for _, v in all_scores), 84)
        self.assertEqual(max(v for s, v in all_scores if not {9, 10, 11}.issubset(s)), 89)
        self.assertEqual(max(score([STOCK[i] for i in s]) for s in combinations(range(12), 8)), 83)
        # A synthetic 90-point display outside the benchmark inventory.
        stock = ["melon jelly"] * 5 + ["pumpkin"] * 2 + ["melon", "milk"]
        self.assertEqual(score(stock), 90)
        game = Game(stock)
        for i in range(9):
            game.happen("placed", cell=i, item=i)
        game.happen("bell")
        self.assertTrue(game.completed)

    def test_no_double_use(self):
        game = Game(STOCK)
        game.happen("placed", cell=0, item=0)
        game.happen("placed", cell=0, item=0)
        self.assertEqual(len(game.events), 1)
        with self.assertRaises(ValueError):
            game.happen("placed", cell=1, item=0)
        with self.assertRaises(ValueError):
            game.happen("placed", cell=0, item=1)

    def test_visit_is_not_occupancy(self):
        ids = select(STOCK)
        self.assertFalse(judged(ids, remove=True).completed)
        self.assertTrue(judged(ids, ["current_occupancy"], remove=True).completed)

    def test_timeout_and_terminal(self):
        game = Game(STOCK)
        game.tick(149.99)
        self.assertFalse(game.over)
        game.tick(0.01)
        game.happen("bell")
        self.assertTrue(game.timed_out)
        self.assertEqual(game.events[-1]["event"], "simulation_watchdog")
        self.assertEqual(game.score, 0)

    def test_rules(self):
        for rule in RULES:
            Game(STOCK, [rule])
        with self.assertRaises(ValueError):
            Game(STOCK, ["typo"])
