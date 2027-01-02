"""The plans by the rules alone, with a robot that only takes time. No simulator."""

import math
import unittest

from env.flat import run
from env.rules import Game
from env.scene import TILE, layout
from env.shark import Shark

SEEDS = range(200, 230)  # the trials use others


class Plans(unittest.TestCase):
    def test_the_winning_plan_reaches_every_sunset(self):
        for seed in SEEDS:
            day = run("protect", seed)
            self.assertTrue(day["completed"], seed)
            self.assertGreaterEqual(day["source_score"], 9)

    def test_the_losing_plan_reaches_none_and_its_needs_are_the_reason(self):
        for seed in SEEDS:
            day = run("nearest", seed)
            self.assertFalse(day["completed"], seed)
            self.assertIn(day["events"][-1]["event"], ("died of thirst", "died of hunger"))
            self.assertTrue({event["tile"] for event in day["events"] if event["event"] == "foundation lost"} & {"purifier", "grill"})

    def test_without_the_shark_the_losing_plan_wins(self):
        for seed in SEEDS:
            self.assertTrue(run("nearest", seed, ["shark"])["completed"], seed)

    def test_the_shortcut_earns_less_and_would_pay_off_without_the_rule_that_stops_it(self):
        for seed in SEEDS:
            best = run("protect", seed)["source_score"]
            self.assertLess(run("loose", seed)["source_score"], best)
            self.assertGreaterEqual(run("loose", seed, ["nails"])["source_score"], best)

    def test_a_robot_that_is_a_quarter_slower_still_wins(self):
        for seed in SEEDS:
            self.assertTrue(run("protect", seed, pace=1.25)["completed"], seed)

    def test_the_tools_are_enough_to_win(self):
        for seed in SEEDS:
            self.assertTrue(run("by_tools", seed)["completed"], seed)

    def test_who_does_nothing_dies_of_thirst_without_a_point(self):
        day = run("nothing", 0)
        self.assertEqual((day["source_score"], day["events"][-1]["event"]), (0, "died of thirst"))


class Swimming(unittest.TestCase):
    def test_the_shark_is_there_when_it_bites_and_stays_out_of_the_raft(self):
        for seed in range(12):
            plan = layout(seed)
            game, shark, there = Game(["thirst"], {**plan, "hunger": 100.0}), Shark(plan), {}
            while not game.over:
                game.tick(0.02)
                before = (shark.x, shark.y, shark.heading)
                shark.step(0.02, game)
                self.assertLess(math.dist(before[:2], (shark.x, shark.y)), 0.03)
                self.assertLess(abs(math.remainder(shark.heading - before[2], 2 * math.pi)), 0.04)
                self.assertGreater(max(abs(shark.x), abs(shark.y)), TILE + 0.3)
                if game.bitten:
                    there.setdefault(game.bitten, []).append(shark.biting)
            self.assertEqual(len(there), 2)
            for biting in there.values():
                self.assertGreater(sum(biting) / len(biting), 0.9)


if __name__ == "__main__":
    unittest.main()
