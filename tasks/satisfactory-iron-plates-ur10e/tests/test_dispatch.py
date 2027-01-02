"""Ideal release and button events only. No arm, perception or travel model."""

import unittest

from env.rules import Game


def order(seed, policy, *, rule_off=None):
    game = Game(rule_off, difficulty="dispatch", seed=seed)
    game.latch("feed", 0.05, 0.05)
    game.latch("power", 0.05, 0.05)
    game.events.clear()
    for i in range(6):
        game.deposit(i)
    game.press("smelter")
    if policy == "late" or (policy == "adaptive" and game.capacity < 8):
        game.tick(12)
    game.press("constructor")
    game.tick(60)
    return game


class Dispatch(unittest.TestCase):
    def test_balanced_orders(self):
        seeds = range(16)
        orders = [Game(difficulty="dispatch", seed=i) for i in seeds]
        limits = [(g.capacity, g.deadline_seconds) for g in orders]
        self.assertEqual(limits.count((5, 29)), 8)
        self.assertEqual(limits.count((9, 21)), 8)
        for parity in (0, 1):
            self.assertEqual(len(set(limits[parity::2])), 2)
        for i in seeds:
            repeated = Game(difficulty="dispatch", seed=i)
            self.assertEqual((repeated.capacity, repeated.deadline_seconds), limits[i])

    def test_policy_comparison(self):
        for policy, wins in [("early", 8), ("late", 8), ("adaptive", 16)]:
            with self.subTest(policy=policy):
                runs = [order(i, policy) for i in range(16)]
                self.assertEqual(sum(g.completed for g in runs), wins)
                for g in runs:
                    self.assertTrue(g.over)
                    if g.completed:
                        self.assertEqual(g.time, 24 if g.capacity == 5 else 18)
                    elif policy == "early":
                        self.assertTrue(g.tripped)
                        self.assertEqual((g.capacity, g.time, g.score), (5, 6, 0))
                    else:
                        self.assertTrue(g.expired)
                        self.assertEqual((g.capacity, g.time, g.score), (9, 21, 2))

    def test_expiry_is_terminal(self):
        g = Game(difficulty="dispatch", seed=0)
        g.latch("feed", 0.05, 0.05)
        g.latch("power", 0.05, 0.05)
        g.events.clear()
        g.tick(100)
        self.assertIsNone(g.deadline_at)
        g.press("smelter")
        g.tick(28)
        self.assertFalse(g.press("smelter"))
        self.assertEqual(g.deadline_at, 129)
        self.assertFalse(g.expired)
        g.tick(1)
        self.assertTrue(g.expired)
        g.tick(5)
        self.assertEqual(g.time, 129)
        self.assertFalse(g.deposit(0))
        self.assertFalse(g.press("constructor"))
        self.assertEqual(g.events[-1]["event"], "order_expired")

    def test_completion_at_deadline_with_fractional_ticks(self):
        for extra in (0, 0.001):
            g = Game(difficulty="dispatch", seed=1)
            g.latch("feed", 0.05, 0.05)
            g.latch("power", 0.05, 0.05)
            g.events.clear()
            for i in range(6):
                g.deposit(i)
            g.tick(100.25)
            g.press("smelter")
            g.tick(9 + extra)
            g.press("constructor")
            for _ in range(12 * 240 + 1):
                g.tick(1 / 240)
            self.assertEqual(g.completed, extra == 0)
            self.assertEqual(g.expired, extra > 0)
            self.assertAlmostEqual(g.time, 121.25)

    def test_independent_rule_controls(self):
        self.assertTrue(order(1, "late", rule_off="deadline").completed)
        self.assertTrue(order(1, "late", rule_off="power_limit").expired)
        self.assertTrue(order(0, "early", rule_off="deadline").tripped)
        self.assertTrue(order(0, "early", rule_off="power_limit").completed)

    def test_standard_unchanged(self):
        g = Game(seed=1)
        g.latch("feed", 0.05, 0.05)
        g.latch("power", 0.05, 0.05)
        g.events.clear()
        g.press("smelter")
        g.tick(100)
        self.assertEqual(g.capacity, 5)
        self.assertIsNone(g.deadline_seconds)
        self.assertIsNone(g.deadline_at)
        self.assertFalse(g.over)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            Game(difficulty="unknown")
        for invalid in (True, -1, 1.5, None):
            with self.assertRaises(ValueError):
                Game(difficulty="dispatch", seed=invalid)


if __name__ == "__main__":
    unittest.main()
