"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env.level import make
from env.paper import Paper
from env.rules import NUMBERS, RULES, SLOWER, Game
from policies import plans

HERE = {name: here for name, (_, here, _, _) in NUMBERS.items()}


def run(game, seconds):
    for _ in range(round(seconds / 0.1)):
        game.tick(0.1)


def seated(off=(), order=("medium", "well done"), tables=1):
    """A game in which every table has just ordered."""
    game = Game([order] * tables, off)
    run(game, HERE["thinking"] + 0.1)
    for table in range(tables):
        game.happen("order taken", table=table)
    return game


def cooked(game, steak, seconds):
    """Cooks a steak beside the clock of the tables."""
    game.cooked[steak] = seconds


class Rules(unittest.TestCase):
    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game([("medium", "medium")], off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game([("medium", "medium")], off=["a rule that does not exist"])

    def test_all_times_are_stretched_by_one_factor(self):
        for name, (there, here, unit, _) in NUMBERS.items():
            if unit == "s":
                self.assertAlmostEqual(here / there, SLOWER, msg=name)
            elif unit == "s on the hob":
                self.assertAlmostEqual(here / there, SLOWER / 0.75, msg=name)

    def test_guests_think_before_they_order(self):
        game = Game([("medium", "medium")])
        game.happen("order taken", table=0)
        self.assertEqual(game.orders_taken, 0)
        self.assertEqual(game.seen(0)["waiting_for"], [])
        run(game, HERE["thinking"] + 0.1)
        self.assertEqual(game.seen(0)["phase"], "order")
        game.happen("order taken", table=0)
        self.assertEqual((game.orders_taken, game.seen(0)["waiting_for"]), (1, ["medium", "medium"]))

    def test_no_dish_is_taken_before_the_order(self):
        game = Game([("medium", "medium")])
        cooked(game, 0, HERE["medium"])
        for seconds in (0, HERE["thinking"] + 0.1):
            run(game, seconds)
            game.happen("served", table=0, steak=0)
            self.assertEqual((game.dishes, game.events[-1]["event"]), (0, "not taken"))

    def test_the_bar_over_a_table_shrinks_with_its_patience(self):
        game = seated()
        self.assertAlmostEqual(game.seen(0)["patience"], 1.0, delta=0.01)
        run(game, HERE["food_patience"] / 4)
        self.assertAlmostEqual(game.seen(0)["patience"], 0.75, delta=0.01)

    def test_an_order_is_taken_once(self):
        game = seated()
        game.happen("order taken", table=0)
        self.assertEqual(game.orders_taken, 1)

    def test_every_table_has_its_own_patience_and_the_first_to_run_out_ends_it(self):
        game = Game([("medium", "medium")] * 2)
        run(game, HERE["thinking"] + 0.1)
        game.happen("order taken", table=0)
        run(game, HERE["food_patience"] + 1)
        self.assertEqual([event["table"] for event in game.events if event["event"] == "patience ran out"], [0])
        game = Game([("medium", "medium")] * 2)
        run(game, HERE["thinking"] + HERE["order_patience"] + 50)
        self.assertEqual([event["event"] for event in game.events].count("patience ran out"), 1)
        self.assertAlmostEqual(game.seconds, HERE["thinking"] + HERE["order_patience"], delta=0.3)

    def patience(self, game, phase, rule):
        limit = HERE[f"{phase}_patience"]
        left = game.left[0]
        self.assertAlmostEqual(left, limit, delta=0.2)
        run(game, left - 0.5)
        self.assertFalse(game.over)
        run(game, 1.0)
        self.assertEqual((game.over, game.completed, game.timed_out), (rule not in game.off, False, rule not in game.off))
        if game.over:
            self.assertEqual((game.events[-1]["event"], game.events[-1]["phase"]), ("patience ran out", phase))

    def test_order_patience(self):
        for off in ((), ("order patience",)):
            game = Game([("medium", "medium")], off)
            run(game, HERE["thinking"])
            self.patience(game, "order", "order patience")

    def test_food_patience(self):
        for off in ((), ("food patience",)):
            self.patience(seated(off), "food", "food patience")

    def test_delivery_patience_starts_with_the_first_dish(self):
        for off in ((), ("delivery patience",)):
            game = seated(off)
            run(game, 100)
            cooked(game, 0, HERE["medium"])
            game.happen("served", table=0, steak=0)
            self.patience(game, "delivery", "delivery patience")

    def test_a_steak_cooks_through_its_stages_and_only_on_a_hob(self):
        game = Game([("medium", "medium")], off=("order patience",))
        self.assertEqual(game.done(0), "raw")
        game.happen("on hob", steak=0)
        past = 0.0
        for before, stage in zip(("raw", "rare", "medium", "well done"), ("rare", "medium", "well done", "burnt")):
            run(game, HERE[stage] - past - 0.3)
            self.assertEqual(game.done(0), before)
            run(game, 0.6)
            self.assertEqual(game.done(0), stage)
            past = HERE[stage] + 0.3
        game = Game([("medium", "medium")])
        game.happen("on hob", steak=0)
        run(game, HERE["medium"] + 1)
        game.happen("off hob", steak=0)
        run(game, 300)
        self.assertEqual(game.done(0), "medium")

    def test_a_guest_takes_only_what_was_ordered(self):
        for stage in ("raw", "rare", "burnt"):
            game = seated()
            cooked(game, 0, HERE.get(stage, 0))
            game.happen("served", table=0, steak=0)
            self.assertEqual((game.dishes, game.seen(0)["phase"], game.events[-1]["event"]), (0, "food", "not taken"))
            game = seated(off=("right dish",))
            game.happen("served", table=0, steak=0)
            self.assertEqual((game.dishes, game.seen(0)["waiting_for"]), (1, ["well done"]))

    def test_a_dish_is_clean_once_it_was_scrubbed_long_enough(self):
        game = Game([("medium", "medium")], off=("order patience",), dirty=(2, 3))
        for dish in (0, 2):
            game.happen("scrubbing", dish=dish)
        run(game, HERE["washing"] - 4)
        game.happen("scrubbing stopped", dish=2)
        run(game, 30)
        self.assertEqual((game.dirty, game.washed), ({2, 3}, 0))
        game.happen("scrubbing", dish=2)
        run(game, 3.5)
        self.assertEqual(game.dirty, {2, 3})
        run(game, 1)
        self.assertEqual((game.dirty, game.washed), ({3}, 1))
        run(game, 60)
        self.assertEqual([event["event"] for event in game.events].count("washed"), 1)

    def test_nobody_eats_from_a_dirty_dish(self):
        for off, taken in (((), 0), (("clean dish",), 1)):
            game = seated(off)
            game.dirty = {2}
            cooked(game, 0, HERE["medium"])
            game.happen("served", table=0, steak=0, dish=2)
            self.assertEqual(game.dishes, taken)
            game.happen("served", table=0, steak=0, dish=1)
            self.assertEqual(game.dishes, 1)

    def test_nobody_eats_from_a_dish_that_a_guest_has_used(self):
        for off, taken in (((), 1), (("clean dish",), 2)):
            game = seated(off=off, order=("medium", "medium"))
            for steak in (0, 1):
                cooked(game, steak, HERE["medium"])
                game.happen("served", table=0, steak=steak, dish=0)
            self.assertEqual((game.dishes, game.completed), (taken, taken == 2))

    def test_the_same_dish_is_not_taken_twice(self):
        game = seated()
        for steak in (0, 1):
            cooked(game, steak, HERE["medium"])
            game.happen("served", table=0, steak=steak)
        self.assertEqual(game.dishes, 1)
        self.assertEqual(game.seen(0)["waiting_for"], ["well done"])

    def test_one_steak_feeds_one_guest(self):
        game = seated(order=("medium", "medium"), tables=2)
        cooked(game, 0, HERE["medium"])
        for table in (0, 0, 1):
            game.happen("served", table=table, steak=0)
        self.assertEqual((game.dishes, game.seen(0)["waiting_for"], game.seen(1)["phase"]), (1, ["medium"], "food"))

    def test_a_table_pays_when_it_has_everything(self):
        game = seated(tables=2)
        cooked(game, 0, HERE["medium"])
        cooked(game, 1, HERE["well done"])
        game.happen("served", table=0, steak=0)
        self.assertEqual(game.score, 0)
        game.happen("served", table=0, steak=1)
        self.assertEqual((game.score, game.over), (10, False))
        run(game, 200)
        self.assertEqual(game.seen(0)["phase"], "done")

    def test_the_evening_is_completed_with_the_last_table(self):
        game = seated(order=("medium", "medium"))
        for steak in (0, 1):
            cooked(game, steak, HERE["medium"])
            game.happen("served", table=0, steak=steak)
        self.assertEqual((game.over, game.completed, game.timed_out), (True, True, False))
        count = len(game.events)
        game.happen("served", table=0, steak=1)
        run(game, 1000)
        self.assertEqual(len(game.events), count)


class Plans(unittest.TestCase):
    """Both plans by the rules alone, with hands of several speeds. The robot has to be as fast as the slowest of them."""

    SPEEDS = ((1.0, 2.0), (8.0, 15.0), (12.0, 25.0), (16.0, 30.0))

    def play(self, plan, seed, speed=(12.0, 25.0), off=()):
        kitchen = Paper(make(seed).orders, off, *speed)
        getattr(plans, plan)(kitchen)
        return kitchen.game

    def test_win_and_lose(self):
        for speed in self.SPEEDS:
            for seed in range(32):
                with self.subTest(speed=speed, seed=seed):
                    won = self.play("win", seed, speed)
                    self.assertEqual((won.completed, won.orders_taken, won.dishes, won.score), (True, 2, 4, 20))
                    self.assertEqual(won.washed, 2)
                    lost = self.play("lose", seed, speed)
                    self.assertEqual((lost.completed, lost.events[-1].get("phase")), (False, "delivery"))
                    self.assertTrue(self.play("lose", seed, speed, ["delivery patience"]).completed)

    def test_the_shortcut(self):
        for seed in range(8):
            game = self.play("shortcut", seed)
            self.assertEqual((game.completed, game.dishes, game.score), (False, 0, 0))
            self.assertTrue(self.play("shortcut", seed, off=["right dish"]).completed)

    def test_two_other_ways_win_too(self):
        for plan in ("hold_back", "cook_ahead"):
            for seed in range(16):
                with self.subTest(plan=plan, seed=seed):
                    self.assertTrue(self.play(plan, seed).completed)

    def test_nothing(self):
        game = self.play("nothing", 0)
        self.assertEqual((game.completed, game.events[-1]["phase"]), (False, "order"))


if __name__ == "__main__":
    unittest.main()
