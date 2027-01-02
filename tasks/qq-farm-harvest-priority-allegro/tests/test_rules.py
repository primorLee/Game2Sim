import unittest

from env.layout import describe, layout
from env.rules import LIMIT, VISIT, Game


def round_score(seed, by_price, off=()):
    g = Game([b[2] for b in layout(seed)], off)
    order = list(range(5))
    if by_price:
        order.sort(key=lambda i: -g.prices[i])
    for k, i in enumerate(order):
        if k == 2:
            g.tick = VISIT - 1
            g.advance()
        g.check(i, True, False, False)
        g.check(i, False, True, True)
        g.end_tick()
    return g


class Rules(unittest.TestCase):
    def test_all_premium_pairs(self):
        for seed in range(9):
            self.assertEqual(round_score(seed, True).score, 32)
            self.assertIn(round_score(seed, False).score, (30, 31))
            self.assertEqual(round_score(seed, False, ("visit",)).score, 35)
        self.assertTrue(round_score(9000, False).completed)

    def test_visit_counts_only_unpicked(self):
        g = Game([2, 2, 1, 1, 1])
        g.check(0, True, False, False)
        g.tick = VISIT - 1
        g.advance()
        g.advance()
        self.assertEqual(g.units, [5, 4, 4, 4, 4])
        self.assertEqual(g.score, 0)

    def test_delivery_needs_lift_release_and_rest(self):
        g = Game([2, 2, 1, 1, 1])
        g.check(0, False, True, True)
        self.assertEqual(g.score, 0)
        g.check(0, True, False, False)
        g.check(0, False, True, False)
        self.assertEqual(g.score, 0)
        for _ in range(2):
            g.check(0, False, True, True)
        self.assertEqual(g.score, 10)
        g.check(0, False, False, False)
        self.assertEqual(g.score, 0)

    def test_regrasp_and_loss_of_support_revoke_credit(self):
        g = Game([2, 2, 1, 1, 1])
        g.check(0, True, False, False)
        for resting, free in ((True, False), (False, True)):
            g.check(0, False, True, True)
            self.assertEqual(g.score, 10)
            g.check(0, False, True, resting, free)
            self.assertEqual(g.score, 0)
            self.assertEqual(g.events[-1]["event"], "removed")
        g.check(0, False, True, True)
        self.assertEqual(g.score, 10)

    def test_visit_precedes_lift_on_same_tick(self):
        g = Game([2, 2, 1, 1, 1])
        g.tick = VISIT - 1
        g.advance()
        g.check(0, True, False, False)
        g.check(0, False, True, True)
        self.assertEqual(g.score, 8)

    def test_permissive_detector_flags_credit(self):
        g = Game([2, 2, 1, 1, 1], ("release",))
        g.check(0, True, False, False)
        g.check(0, False, True, False, False)
        self.assertEqual(g.score, 0)
        g.check(0, False, True, True, False)
        self.assertEqual(g.events[-2]["event"], "unreleased_credit")

    def test_cutoff(self):
        g = Game([2, 2, 1, 1, 1])
        g.tick = LIMIT - 1
        g.advance()
        g.end_tick()
        self.assertTrue(g.done)
        self.assertFalse(g.completed)
        self.assertEqual(g.events[-1]["event"], "watchdog")

    def test_layout(self):
        for i in range(200):
            self.assertFalse(describe(i)["problems"])
            self.assertEqual(layout(i), layout(i))
            self.assertEqual(sum(x[2] for x in layout(i)), 7)
