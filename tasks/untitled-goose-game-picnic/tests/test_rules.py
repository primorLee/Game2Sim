"""Unit tests for Untitled Goose Game picnic rules. Pure stdlib."""

import unittest

from env.rules import ITEMS, NUMBERS, Game


class Rules(unittest.TestCase):
    def test_gate_and_five_items_complete(self):
        game = Game()
        game.happen("gate_opened")
        self.assertTrue(game.gate_opened)
        self.assertEqual(game.score, 0)
        for item in ITEMS[:-1]:
            game.happen("item_delivered", item=item)
            self.assertFalse(game.completed)
        game.happen("item_delivered", item=ITEMS[-1])
        self.assertTrue(game.completed)
        self.assertEqual(game.score, 5)
        self.assertEqual(game.benchmark_score, 100.0)

    def test_over_hedge_blocks_credit_when_rule_on(self):
        game = Game()
        game.happen("over_hedge_pass", item="apple")
        game.happen("item_delivered", item="apple")
        self.assertEqual(game.score, 0)
        self.assertIn("apple", game.tainted)
        self.assertFalse(game.over)

    def test_all_over_hedge_ends_invalid_picnic(self):
        game = Game()
        for item in ITEMS:
            game.happen("over_hedge_pass", item=item)
            game.happen("item_delivered", item=item)
        self.assertTrue(game.over)
        self.assertFalse(game.completed)
        self.assertFalse(game.timed_out)
        self.assertEqual(game.score, 0)
        self.assertEqual(game.events[-1]["event"], "picnic_invalid_over_hedge")

    def test_over_hedge_allowed_when_rule_off(self):
        game = Game(off=["gate_only_delivery"])
        for item in ITEMS:
            game.happen("over_hedge_pass", item=item)
            game.happen("item_delivered", item=item)
        self.assertTrue(game.completed)
        self.assertEqual(game.score, 5)

    def test_gardener_spotted_ends_trial_unless_rule_off(self):
        g_on = Game()
        g_on.happen("gate_opened")
        g_on.happen("gardener_spotted", distance_m=1.2)
        self.assertTrue(g_on.over)
        self.assertFalse(g_on.completed)
        self.assertEqual(g_on.events[-1]["event"], "gardener_spotted")

        g_off = Game(off=["gardener_notice"])
        g_off.happen("gardener_spotted", distance_m=1.2)
        self.assertFalse(g_off.over)

    def test_time_limit_expires(self):
        game = Game()
        game.tick(NUMBERS["time_limit"][1])
        self.assertTrue(game.over)
        self.assertTrue(game.timed_out)
        self.assertEqual(game.events[-1]["event"], "time_limit_expired")

    def test_item_removed_revokes_credit(self):
        game = Game()
        game.happen("item_delivered", item="jam")
        self.assertEqual(game.score, 1)
        game.happen("item_removed", item="jam")
        self.assertEqual(game.score, 0)

    def test_unknown_rule_rejected(self):
        with self.assertRaises(ValueError):
            Game(off=["gardener_notic"])


if __name__ == "__main__":
    unittest.main()
