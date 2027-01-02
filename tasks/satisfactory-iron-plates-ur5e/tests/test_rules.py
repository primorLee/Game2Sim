"""Rule-only controls with ideal contacts, measured from the first button press."""

import unittest

from env.rules import Game


def loaded(rule_off=None, released=True):
    game = Game(rule_off)
    game.latch("feed", 0.05, 0.05)
    game.latch("power", 0.05, 0.05)
    game.events.clear()
    for i in range(6):
        game.deposit(i, released)
    game.press("smelter")
    return game


class Rules(unittest.TestCase):
    def test_staged_run(self):
        g = loaded()
        self.assertAlmostEqual(g.demand, 4.1)
        g.tick(1.999)
        self.assertEqual(g.ingots, 0)
        g.tick(0.001)
        self.assertEqual((g.ore, g.ingots), (5, 1))
        g.tick(10)
        self.assertEqual((g.ore, g.ingots), (0, 6))
        self.assertAlmostEqual(g.demand, 0.2)
        g.press("constructor")
        g.tick(5.999)
        self.assertEqual(g.score, 0)
        g.tick(0.001)
        self.assertEqual((g.score, g.ingots), (2, 3))
        self.assertFalse(g.over)
        g.tick(600)
        self.assertEqual((g.time, g.ingots, g.score), (24, 0, 4))
        self.assertTrue(g.completed)
        self.assertEqual(g.events[-1]["event"], "completed")
        self.assertEqual(
            [e["score"] for e in g.events if e["event"] == "plates_produced"], [2, 4]
        )

    def test_enabled_is_not_running(self):
        g = loaded()
        g.press("constructor")
        g.tick(5.999)
        self.assertFalse(g.tripped)
        self.assertAlmostEqual(g.demand, 4.1)
        g.tick(100)
        self.assertTrue(g.tripped)
        self.assertEqual((g.time, g.ore, g.ingots, g.score), (6, 3, 3, 0))
        self.assertEqual(g.events[-1]["event"], "power_trip")
        self.assertEqual(g.events[-1]["demand_mw"], 8)
        g.tick(10)
        self.assertEqual(g.time, 6)

    def test_parallel_with_capacity_check_removed(self):
        g = loaded("power_limit")
        g.press("constructor")
        g.tick(6)
        self.assertEqual(g.demand, 8)
        g.tick(6)
        self.assertEqual((g.ore, g.ingots, g.plates), (0, 3, 2))
        g.tick(6)
        self.assertTrue(g.completed)
        self.assertEqual(g.time, 18)

    def test_held_shortcut_and_control(self):
        for rule, count in ((None, 0), ("power_limit", 0), ("release_required", 6)):
            g = loaded(rule, released=False)
            self.assertEqual(g.loaded, count)
            self.assertEqual(
                sum(e["event"] == "held_credited" for e in g.events), count
            )
            g.tick(12)
            g.press("constructor")
            g.tick(12)
            self.assertEqual(g.completed, count == 6)

    def test_duplicate_feed_and_button_bounce(self):
        g = Game()
        g.latch("feed", 0.05, 0.05)
        g.latch("power", 0.05, 0.05)
        g.events.clear()
        self.assertFalse(g.deposit(0, released=False))
        self.assertTrue(g.deposit(0))
        g.press("smelter")
        g.tick(1)
        self.assertFalse(g.press("smelter"))
        g.tick(1)
        self.assertFalse(g.deposit(0))
        self.assertEqual((g.loaded, g.ore, g.ingots), (1, 0, 1))

    def test_reload_while_making_plates_trips(self):
        g = Game()
        g.latch("feed", 0.05, 0.05)
        g.latch("power", 0.05, 0.05)
        g.events.clear()
        for i in range(3):
            g.deposit(i)
        g.press("constructor")
        g.press("smelter")
        g.tick(6)
        self.assertFalse(g.tripped)
        g.deposit(3)
        self.assertTrue(g.tripped)

    def test_fractional_ticks_match_a_single_tick(self):
        for off in (None, "power_limit"):
            a, b = loaded(off), loaded(off)
            a.press("constructor")
            b.press("constructor")
            a.tick(24)
            for _ in range(12000):
                b.tick(0.002)
            self.assertEqual(a.events, b.events)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            Game("unknown")
        with self.assertRaises(ValueError):
            Game().press("factory")
        for i in (-1, 6, 1.5, True):
            with self.assertRaises(ValueError):
                Game().deposit(i)
        for dt in (-1, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                Game().tick(dt)


if __name__ == "__main__":
    unittest.main()
