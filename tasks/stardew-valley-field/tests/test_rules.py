"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env.rules import RULES, Game


def names(game):
    return [e["event"] for e in game.events]


class Rules(unittest.TestCase):
    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game([], [], off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game([], [], off=["a rule that does not exist"])

    def test_empty_can_waters_nothing(self):
        g = Game([1], [2])
        g.happen("sprayed", plot=1)
        self.assertEqual((names(g), g.dry), (["sprayed_empty"], {1}))

    def test_empty_can_works_with_the_rule_off(self):
        g = Game([1], [2], off=["can_runs_dry"])
        g.happen("sprayed", plot=1)
        self.assertEqual(g.dry, set())

    def test_one_filling_waters_three_plots(self):
        g = Game([1, 2, 3, 4], [9])
        g.happen("refilled")
        for p in (1, 2, 3, 4):
            g.happen("sprayed", plot=p)
        self.assertEqual(g.dry, {4})

    def test_wet_plot_still_costs_water(self):
        g = Game([1], [9])
        g.happen("refilled")
        g.happen("sprayed", plot=1)
        g.happen("sprayed", plot=1)
        self.assertEqual(g.can, 1)

    def test_shipping_pays_once_and_only_after_harvest(self):
        g = Game([1], [2])
        g.happen("shipped", crop=2)
        self.assertEqual(g.score, 0)
        g.happen("harvested", crop=2)
        g.happen("shipped", crop=2)
        told = len(g.events)
        g.happen("shipped", crop=2)  # another parsnip pushed it out of the detector and back
        self.assertEqual((g.score, len(g.events)), (35, told))

    def test_done_needs_both_kinds_of_work(self):
        g = Game([1], [2])
        g.happen("refilled")
        g.happen("sprayed", plot=1)
        self.assertFalse(g.over)
        g.happen("harvested", crop=2)
        g.happen("shipped", crop=2)
        self.assertTrue(g.completed)

    def test_day_end(self):
        g = Game([1], [2], day_seconds=10)
        g.tick(11)
        self.assertTrue(g.timed_out and g.over and not g.completed)
        g = Game([1], [2], day_seconds=10, off=["day_end"])
        g.tick(11)
        self.assertFalse(g.over)


if __name__ == "__main__":
    unittest.main()
