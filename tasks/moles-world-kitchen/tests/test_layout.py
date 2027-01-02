"""The layouts and the plans, by calculation. Needs no simulator, except for the arm of two of the robots."""

import json
import unittest
from pathlib import Path

from env.layout import BAR, BUTTON, CARRY, DOWN, FORWARD, STAND, TOP, TOUCH, TUCK, furniture, layout
from env.quick import play
from env.trial import describe
from policies import plans

SEEDS = json.loads((Path(__file__).resolve().parent.parent / "task.json").read_text(encoding="utf-8"))["seeds"]


class Layouts(unittest.TestCase):
    def test_a_seed_gives_one_layout_and_seeds_differ(self):
        self.assertEqual(layout(3), layout(3))
        self.assertEqual(len({json.dumps({k: v for k, v in layout(s).items() if k != "seed"}) for s in SEEDS}), len(SEEDS))

    def test_pots_and_stoves_have_room(self):
        for seed in range(40):
            lay = layout(seed)
            self.assertEqual((len(lay["dishes"]), len(lay["stoves"]), len(lay["counter"])), (6, 3, 6))
            for places in (lay["rack"], lay["counter"]):
                xs = sorted(places)
                self.assertGreater(min(b - a for a, b in zip(xs, xs[1:])), .2)  # a pot is 13 cm wide, and the open gripper fits between

    def test_every_shape_has_a_size(self):
        for name, half, _ in furniture(layout(0)):
            self.assertGreater(min(half), 0, name)

    def test_the_arm_reaches_every_place_of_the_hand(self):
        try:
            from env import arm
        except ModuleNotFoundError as missing:
            self.skipTest(f"needs {missing.name}")
        for far, high, pitch in ((TUCK, CARRY, FORWARD), (TUCK, TOP + BAR, FORWARD), (STAND - .04, TOP + BAR, FORWARD), (STAND - .04, CARRY, FORWARD),
                                 (STAND + BUTTON[0], TOP + BUTTON[1] + TOUCH, DOWN), (STAND + BUTTON[0], TOP + BUTTON[1] + .07, DOWN)):
            self.assertEqual(len(arm.Follow()(far, high, pitch)), len(arm.MOTORS))
        with self.assertRaises(ValueError):
            arm.Follow()(1.5, .9, FORWARD)


class Plans(unittest.TestCase):
    def test_the_order_decides_on_every_seed_of_the_table(self):
        for seed in SEEDS:
            won, lost = play(plans.win, seed), play(plans.lose, seed)
            self.assertTrue(won.completed, seed)
            self.assertFalse(lost.completed or lost.timed_out, seed)
            self.assertIn("cold", lost.served, seed)

    def test_without_the_cold_dish_the_losing_plan_wins(self):
        for seed in SEEDS:
            self.assertTrue(play(plans.lose, seed, off=["cold_dish"]).completed, seed)

    def test_the_shortcut_gets_nothing_and_only_the_raw_dish_stops_it(self):
        self.assertEqual(play(plans.shortcut, 3).score, 0)
        self.assertTrue(play(plans.shortcut, 3, off=["raw_dish"]).completed)

    def test_the_clock_is_too_short_for_one_pot_at_a_time(self):
        for seed in SEEDS:
            game = play(plans.one_by_one, seed)
            self.assertTrue(game.timed_out and not game.completed, seed)

    def test_the_winning_plan_has_time_to_spare(self):
        for seed in SEEDS:
            self.assertLess(play(plans.win, seed).seconds, 330 - 10, seed)

    def test_nothing_runs_into_the_clock(self):
        self.assertTrue(play(plans.nothing, 3).timed_out)

    def test_the_winning_plan_has_six_sub_goals(self):
        self.assertEqual([e["event"] for e in play(plans.win, 3).events].count("served"), 6)

    def test_describe(self):
        told = describe(3)
        self.assertEqual((told["problems"], told["order_decides"]), ([], 1))


if __name__ == "__main__":
    unittest.main()
