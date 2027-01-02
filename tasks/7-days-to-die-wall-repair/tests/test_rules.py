"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env import flat
from env.rules import NUMBERS, RULES, Game

SEEDS = range(16)


def repair(game, block, panel=None, blows=1):
    """A panel onto the ledge of a block, the blows, and the panel driven home by the first of them."""
    game.happen("laid", panel=block if panel is None else panel, block=block)
    for blow in range(blows):
        game.happen("blow", block=block)
        if blow == 0:
            game.happen("driven_home", panel=block if panel is None else panel, block=block)


class Rules(unittest.TestCase):
    def test_a_blow_on_a_panel_on_the_ledge_repairs_400_points(self):
        game = Game([500, 300])
        game.happen("laid", panel=7, block=0)
        game.happen("blow", block=0)
        self.assertEqual((game.missing[0], game.score, game.events[-1]["event"]), (100, 400, "repaired"))

    def test_the_second_blow_on_a_block_needs_no_more_wood(self):
        game = Game([500, 300])
        repair(game, 0, blows=2)
        self.assertEqual((game.missing[0], game.score, len(game.laid)), (0, 500, 1))

    def test_a_repair_never_goes_above_the_full_points(self):
        game = Game([300, 500])
        repair(game, 0)
        self.assertEqual((game.missing[0], game.score), (0, 300))

    def test_a_blow_without_a_panel_on_the_ledge_repairs_nothing(self):
        game = Game([500])
        game.happen("loaded", panel=0)  # wood on the robot is not wood in the wall
        game.happen("blow", block=0)
        self.assertEqual((game.missing, game.score, game.events[-1]["event"]), ([500], 0, "struck_without_wood"))

    def test_a_panel_on_another_ledge_does_not_count(self):
        game = Game([400, 400])
        game.happen("laid", panel=0, block=1)
        game.happen("blow", block=0)
        self.assertEqual(game.events[-1]["event"], "struck_without_wood")

    def test_without_the_wood_rule_a_blow_repairs_anyway(self):
        game = Game([400], off=["repair_needs_wood"])
        game.happen("blow", block=0)
        self.assertTrue(game.completed)

    def test_a_panel_that_fell_out_is_no_wood(self):
        game = Game([500])
        game.happen("laid", panel=0, block=0)
        game.happen("fell_out", panel=0, block=0)
        game.happen("blow", block=0)
        self.assertEqual(game.events[-1]["event"], "struck_without_wood")

    def test_a_block_with_all_its_points_is_whole_only_with_its_panel_driven_home(self):
        game = Game([400])
        game.happen("laid", panel=0, block=0)
        game.happen("blow", block=0)
        self.assertEqual((game.missing, game.done(), game.over), ([0], 0, False))
        game.happen("driven_home", panel=0, block=0)
        self.assertTrue(game.completed)

    def test_a_panel_that_came_loose_makes_its_block_not_whole(self):
        game = Game([400, 400])
        repair(game, 0)
        self.assertEqual(game.done(), 50)
        game.happen("came_loose", panel=0, block=0)
        self.assertEqual(game.done(), 0)

    def test_a_blow_on_a_block_with_all_its_points_changes_nothing(self):
        game = Game([0, 500])
        game.happen("blow", block=0)
        self.assertEqual((game.events[-1]["event"], game.score), ("struck_full_block", 0))

    def test_the_level_is_completed_when_every_block_is_whole(self):
        game = Game([400, 400])
        for block in (0, 1):
            repair(game, block)
        self.assertTrue(game.completed and game.over and not game.timed_out)
        self.assertEqual((game.done(), game.events[-1]["event"]), (100, "wall_whole"))

    def test_the_horde_ends_the_level(self):
        game = Game([500])
        game.tick(NUMBERS["moon_seconds"][1])
        self.assertTrue(game.over and game.timed_out and not game.completed)
        self.assertEqual(game.events[-1]["event"], "horde_arrived")
        game.happen("loaded", panel=0)
        self.assertEqual(game.wood, [])  # nothing counts after the end

    def test_without_the_blood_moon_the_evening_has_no_end(self):
        game = Game([500], off=["blood_moon"])
        game.tick(10 * NUMBERS["moon_seconds"][1])
        self.assertFalse(game.over)

    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game([500], off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game([500], off=["a rule that does not exist"])


class Plans(unittest.TestCase):
    """Both plans by the rules alone, with the times of the robot."""

    def test_all_the_wood_at_once_wins(self):
        for seed in SEEDS:
            game = flat.play(seed, flat.win)
            self.assertTrue(game.completed, seed)
            self.assertGreaterEqual(sum(e["event"] == "repaired" for e in game.events), 5)

    def test_wood_before_every_block_loses_to_the_horde(self):
        for seed in SEEDS:
            game = flat.play(seed, flat.lose)
            self.assertTrue(game.timed_out and not game.completed, seed)
            self.assertEqual(game.events[-1]["event"], "horde_arrived")

    def test_it_is_ahead_at_the_first_block(self):
        for seed in SEEDS:
            first = [next(e["t"] for e in flat.play(seed, plan).events if e["event"] == "repaired") for plan in (flat.lose, flat.win)]
            self.assertLess(*first)

    def test_without_the_blood_moon_it_finishes(self):
        for seed in SEEDS:
            self.assertTrue(flat.play(seed, flat.lose, off=["blood_moon"]).completed, seed)

    def test_no_wood_repairs_nothing(self):
        for seed in SEEDS:
            game = flat.play(seed, flat.shortcut)
            self.assertEqual(game.score, 0)
            self.assertIn("struck_without_wood", [e["event"] for e in game.events])

    def test_no_wood_would_pay_off_without_the_wood_rule(self):
        for seed in SEEDS:
            self.assertTrue(flat.play(seed, flat.shortcut, off=["repair_needs_wood"]).completed, seed)

    def test_the_deadline_lies_between_the_two_plans(self):
        wins = [flat.play(seed, flat.win, off=["blood_moon"]).seconds for seed in SEEDS]
        loses = [flat.play(seed, flat.lose, off=["blood_moon"]).seconds for seed in SEEDS]
        self.assertLess(max(wins), NUMBERS["moon_seconds"][1])
        self.assertLess(NUMBERS["moon_seconds"][1], min(loses))


if __name__ == "__main__":
    unittest.main()
