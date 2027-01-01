"""Unit tests for Animal Crossing DIY bench rules. Pure stdlib."""

import unittest

from env.rules import FORAGE_ITEMS, NUMBERS, WOOD_ITEMS, Game


class Rules(unittest.TestCase):
    def test_full_crafting_chain_completes(self):
        g = Game()
        g.happen("craft_pressed", axe_pad=FORAGE_ITEMS, wood_pad=[])
        self.assertTrue(g.axe_crafted)
        self.assertEqual(g.score, 1)
        for i in range(3):
            g.happen("tree_struck", holding_axe=True)
            self.assertEqual(g.wood_harvested, i + 1)
        g.happen("craft_pressed", axe_pad=[], wood_pad=WOOD_ITEMS)
        self.assertTrue(g.chair_crafted)
        self.assertEqual(g.score, 5)
        g.happen("chair_on_patio")
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 6)
        self.assertEqual(g.benchmark_score, 100.0)

    def test_bare_hand_chop_fails_unless_rule_off(self):
        g_on = Game()
        for _ in range(3):
            g_on.happen("tree_struck", holding_axe=False)
        self.assertEqual(g_on.wood_harvested, 0)
        g_on.happen("craft_pressed", axe_pad=[], wood_pad=WOOD_ITEMS)
        self.assertTrue(g_on.over)
        self.assertFalse(g_on.completed)
        self.assertEqual(g_on.events[-1]["event"], "craft_failed_unharvested_wood")

        g_off = Game(off=["axe_required_for_wood"])
        for _ in range(3):
            g_off.happen("tree_struck", holding_axe=False)
        self.assertEqual(g_off.wood_harvested, 3)
        g_off.happen("craft_pressed", axe_pad=[], wood_pad=WOOD_ITEMS)
        self.assertTrue(g_off.chair_crafted)
        g_off.happen("chair_on_patio")
        self.assertTrue(g_off.completed)
        self.assertEqual(g_off.score, 5)

    def test_uncrafted_chair_rejected_unless_rule_off(self):
        g_on = Game()
        g_on.happen("chair_on_patio")
        self.assertTrue(g_on.over)
        self.assertFalse(g_on.completed)
        self.assertEqual(g_on.score, 0)
        self.assertEqual(g_on.events[-1]["event"], "uncrafted_chair_delivered")

        g_off = Game(off=["chair_recipe_required"])
        g_off.happen("chair_on_patio")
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
            Game(off=["axe_required"])


if __name__ == "__main__":
    unittest.main()
