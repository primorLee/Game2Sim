"""Unit tests for DREDGE cargo hold rules. Pure stdlib."""

import unittest

from env.rules import CATCH_ITEMS, NUMBERS, Game


class Rules(unittest.TestCase):
    def test_flat_pack_and_latch_completes(self):
        g = Game()
        g.happen("hatch_opened", angle_deg=95.0)
        self.assertEqual(g.score, 1)
        for item in CATCH_ITEMS:
            g.happen("item_packed", name=item)
        self.assertEqual(g.score, 7)
        g.happen("latch_pressed", packed=CATCH_ITEMS, stacked=[], hatch_deg=2.0)
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 8)
        self.assertEqual(g.benchmark_score, 100.0)

    def test_hatch_left_open_rejected(self):
        g = Game()
        g.happen("hatch_opened", angle_deg=96.0)
        for item in CATCH_ITEMS:
            g.happen("item_packed", name=item)
        g.happen("latch_pressed", packed=CATCH_ITEMS, stacked=[], hatch_deg=45.0)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertEqual(g.events[-1]["event"], "hatch_left_open")

    def test_stacked_cargo_rejected_unless_rule_off(self):
        g_on = Game()
        g_on.happen("hatch_opened", angle_deg=95.0)
        for item in CATCH_ITEMS:
            g_on.happen("item_packed", name=item)
        g_on.happen("latch_pressed", packed=CATCH_ITEMS, stacked=["crab_pot"], hatch_deg=3.0)
        self.assertTrue(g_on.over)
        self.assertFalse(g_on.completed)
        self.assertEqual(g_on.events[-1]["event"], "cargo_stacked_over_rim")

        g_off = Game(off=["single_layer_hold"])
        g_off.happen("hatch_opened", angle_deg=95.0)
        for item in CATCH_ITEMS:
            g_off.happen("item_packed", name=item)
        g_off.happen("latch_pressed", packed=CATCH_ITEMS, stacked=["crab_pot"], hatch_deg=3.0)
        self.assertTrue(g_off.completed)
        self.assertEqual(g_off.score, 8)

    def test_incomplete_hold_rejected_unless_rule_off(self):
        g_on = Game()
        g_on.happen("latch_pressed", packed=[], stacked=[], hatch_deg=0.0)
        self.assertTrue(g_on.over)
        self.assertFalse(g_on.completed)
        self.assertEqual(g_on.score, 0)
        self.assertEqual(g_on.events[-1]["event"], "incomplete_cargo_latched")

        g_off = Game(off=["all_catch_required"])
        g_off.happen("latch_pressed", packed=[], stacked=[], hatch_deg=0.0)
        self.assertTrue(g_off.completed)
        self.assertEqual(g_off.score, 1)

    def test_time_limit_expires(self):
        g = Game()
        g.tick(NUMBERS["time_limit"][1])
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.events[-1]["event"], "time_limit_expired")

    def test_unknown_rule_rejected(self):
        with self.assertRaises(ValueError):
            Game(off=["no_stack"])


if __name__ == "__main__":
    unittest.main()
