"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env.rules import NUMBERS, RULES, Game


def names(game):
    return [e["event"] for e in game.events]


def after(game, seconds):
    """Lets time pass in steps of a tenth of a second."""
    for _ in range(round(seconds * 10)):
        game.tick(0.1)


class Rules(unittest.TestCase):
    def cook(self, dish, seconds, off=()):
        """One pot that stays on the stove for some seconds and is then served."""
        g = Game([dish, "bun"], off)
        g.happen("started", 0)
        after(g, seconds)
        g.happen("taken", 0)
        g.happen("served", 0)
        return g

    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game(["bun"], off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(["bun"], off=["a rule that does not exist"])

    def test_all_times_are_divided_by_the_same_number(self):
        self.assertEqual({NUMBERS[dish][0] / NUMBERS[dish][1] for dish in ("bun", "egg", "mushroom", "roast")}, {4.0})

    def test_warm_from_the_cooking_time_to_six_times_of_it(self):
        for dish, cook, warm, cold in (("bun", 7.5, 8, 6), ("egg", 7.5, 10, 7), ("roast", 30.0, 15, 11), ("mushroom", 75.0, 40, 30)):
            for seconds, state, score in ((cook - .2, "raw", 0), (cook + .2, "warm", warm)) + (((6 * cook - .2, "warm", warm), (6 * cook + .2, "cold", cold)) if cook < 60 else ()):
                g = self.cook(dish, seconds)
                self.assertEqual((g.served[0], g.score), (state, score), (dish, seconds))

    def test_a_cold_dish_is_worth_all_portions_with_the_rule_off(self):
        g = self.cook("bun", 60, off=["cold_dish"])
        self.assertEqual((g.served[0], g.score), ("cold", 8))

    def test_the_clock_of_a_dish_stops_when_it_leaves_the_stove(self):
        g = Game(["bun", "bun"])
        g.happen("started", 0)
        after(g, 10)
        g.happen("taken", 0)
        after(g, 100)
        g.happen("served", 0)
        self.assertEqual(g.served[0], "warm")

    def test_a_raw_dish_is_told_by_its_own_name(self):
        g = Game(["bun", "egg"])
        g.happen("served", 0)
        self.assertEqual((names(g), g.score), (["served_raw"], 0))
        g = Game(["bun", "egg"], off=["raw_dish"])
        g.happen("served", 0)
        self.assertEqual(g.score, 8)

    def test_a_pot_that_tipped_over_is_worth_nothing(self):
        g = Game(["bun", "egg"])
        g.happen("started", 0)
        after(g, 10)
        g.happen("taken", 0)
        g.happen("tipped", 0)
        g.happen("served", 0)
        self.assertEqual((names(g)[-1], g.score), ("served_spoiled", 0))

    def test_the_portions_of_each_dish(self):
        g = Game(["bun", "egg", "roast", "mushroom"])
        self.assertEqual(([g.gives(i, "warm") for i in range(4)], [g.gives(i, "cold") for i in range(4)], g.gives(3, "raw"), g.gives(3, "spoiled"), g.target), ([8, 10, 15, 40], [6, 7, 11, 30], 0, 0, 73))

    def test_nothing_counts_twice(self):
        g = self.cook("bun", 10)
        told = len(g.events)
        for event in ("started", "taken", "served", "tipped"):
            g.happen(event, 0)
        self.assertEqual((g.score, len(g.events)), (8, told))

    def test_the_round_is_won_with_all_portions(self):
        g = self.cook("bun", 10)
        g.happen("started", 1)
        after(g, 10)
        g.happen("taken", 1)
        g.happen("served", 1)
        self.assertTrue(g.over and g.completed and not g.timed_out)
        self.assertEqual((names(g)[-1], g.done()), ("all_served", 100))

    def test_one_cold_dish_loses_the_round_and_the_trace_says_why(self):
        g = self.cook("bun", 60)
        g.happen("started", 1)
        after(g, 10)
        g.happen("taken", 1)
        g.happen("served", 1)
        self.assertTrue(g.over and not g.completed and not g.timed_out)
        self.assertEqual(g.events[-1]["event"], "too_few_portions")
        self.assertIn("1 of 2 dishes had gone cold", g.events[-1]["why"])
        self.assertEqual((g.score, g.target, g.done()), (14, 16, 50))

    def test_the_benchmark_score_counts_warm_dishes(self):
        g = self.cook("mushroom", 80)
        self.assertEqual((g.score, g.done()), (40, 50))
        g.happen("served", 1)  # a raw one
        self.assertEqual(g.done(), 50)
        self.assertEqual(self.cook("bun", 60, off=["cold_dish"]).done(), 50)

    def test_the_fridge_opens_once_and_earns_nothing(self):
        g = Game(["bun"])
        g.opened_fridge()
        g.opened_fridge()
        self.assertEqual([(e["event"], e["score"]) for e in g.events], [("fridge_opened", 0)])

    def test_the_opening_clock(self):
        g = Game(["bun"])
        after(g, 331)
        self.assertTrue(g.timed_out and g.over and not g.completed)
        self.assertIn("1 pots not in the serving window", g.events[-1]["why"])
        g = Game(["bun"], off=["opening_clock"])
        after(g, 401)
        self.assertFalse(g.over)


if __name__ == "__main__":
    unittest.main()
