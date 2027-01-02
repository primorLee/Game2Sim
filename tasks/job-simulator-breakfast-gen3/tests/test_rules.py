"""The rules on their own. No robot, no scene, no simulator. One test per row of RULES.md."""

import unittest

from env.rules import NUMBERS, RULES, Game

N = {name: here for name, (_, here, _, _) in NUMBERS.items()}
STEP = 0.01


def cook(game, seconds):
    for _ in range(round(seconds / STEP)):
        game.tick(STEP)


def crack(game):
    game.happen("egg hit", speed=N["crack_speed"] + 0.1, at=(0, 0, 0))


def win(game):
    """The winning plan by the rules alone, with ideal movements: pull, heat, cook both, plate both, ring."""
    game.happen("ticket pulled")
    game.happen("dial on")
    game.happen("on grill", item="bacon")
    crack(game)
    game.happen("on grill", item="egg")
    cook(game, max(N["bacon_cooked"], N["egg_cooked"]) + 0.5)
    for item in ("bacon", "egg"):
        game.happen("off grill", item=item)
        game.happen("on plate", item=item)
    game.happen("bell pressed")


def shortcut(game):
    """The shortcut by the rules alone: raw bacon and the whole egg go straight onto the plate."""
    game.happen("ticket pulled")
    game.happen("on plate", item="bacon")
    game.happen("on plate", item="egg")
    game.happen("bell pressed")


class Rules(unittest.TestCase):
    # ticket
    def test_nothing_counts_before_the_ticket_is_pulled(self):
        game = Game()
        game.happen("dial on")
        self.assertEqual(game.score, 0)
        game.happen("ticket pulled")
        self.assertEqual(game.done, ["ticket", "grill on"])

    # dial
    def test_the_dial_heats_the_grill_and_food_cooks_only_then(self):
        game = Game()
        game.happen("on grill", item="bacon")
        cook(game, 2 * N["bacon_burnt"])
        self.assertEqual(game.doneness("bacon"), "raw")
        game.happen("dial on")
        cook(game, N["bacon_cooked"] + STEP)
        self.assertEqual(game.doneness("bacon"), "cooked")
        game.happen("dial off")
        cook(game, 2 * N["bacon_burnt"])
        self.assertEqual(game.doneness("bacon"), "cooked")

    # bacon_cooked, bacon_burnt
    def test_bacon_cooks_and_then_burns_with_time_on_the_grill(self):
        game = Game()
        game.happen("dial on")
        game.happen("on grill", item="bacon")
        cook(game, N["bacon_cooked"] - 0.1)
        self.assertEqual(game.doneness("bacon"), "raw")
        cook(game, 0.2)
        self.assertEqual(game.doneness("bacon"), "cooked")
        cook(game, N["bacon_burnt"] - N["bacon_cooked"])
        self.assertEqual(game.doneness("bacon"), "burnt")

    def test_time_on_the_grill_adds_up_when_the_food_is_lifted(self):
        game = Game()
        game.happen("dial on")
        game.happen("on grill", item="bacon")
        cook(game, N["bacon_cooked"] / 2 + STEP)
        game.happen("off grill", item="bacon")
        cook(game, 10)
        game.happen("on grill", item="bacon")
        cook(game, N["bacon_cooked"] / 2 + STEP)
        self.assertEqual(game.doneness("bacon"), "cooked")

    # crack_speed
    def test_the_egg_cracks_only_when_it_hits_hard_enough(self):
        game = Game()
        game.happen("egg hit", speed=N["crack_speed"] - 0.1, at=(0, 0, 0))
        self.assertEqual(game.doneness("egg"), "whole")
        game.happen("egg hit", speed=N["crack_speed"], at=(0.1, 0.2, 0.9))
        self.assertEqual(game.doneness("egg"), "raw")
        self.assertEqual(game.changes, [{"do": "crack", "at": (0.1, 0.2, 0.9)}])
        game.happen("egg hit", speed=5.0, at=(0, 0, 0))
        self.assertEqual(len(game.changes), 1, "it cracks once")

    def test_a_whole_egg_does_not_cook(self):
        game = Game()
        game.happen("dial on")
        game.happen("on grill", item="egg")
        cook(game, 2 * N["egg_burnt"])
        self.assertEqual(game.doneness("egg"), "whole")

    # egg_cooked, egg_burnt
    def test_a_cracked_egg_cooks_and_then_burns(self):
        game = Game()
        game.happen("dial on")
        crack(game)
        game.happen("on grill", item="egg")
        cook(game, N["egg_cooked"] + STEP)
        self.assertEqual(game.doneness("egg"), "cooked")
        cook(game, N["egg_burnt"] - N["egg_cooked"])
        self.assertEqual(game.doneness("egg"), "burnt")

    # board
    def test_the_board_counts_four_steps(self):
        game = Game()
        win(game)
        self.assertEqual(game.done, ["ticket", "grill on", "bacon cooked", "egg cooked"])
        self.assertEqual(game.score, 4)

    # cooked_first, bell
    def test_raw_food_on_the_plate_brings_no_bell(self):
        game = Game()
        shortcut(game)
        self.assertFalse(game.bell)
        self.assertFalse(game.completed)

    def test_the_bell_comes_up_when_both_cooked_items_lie_on_the_plate_and_goes_down_when_one_leaves(self):
        game = Game()
        game.happen("ticket pulled")
        game.happen("dial on")
        crack(game)
        for item in ("bacon", "egg"):
            game.happen("on grill", item=item)
        cook(game, max(N["bacon_cooked"], N["egg_cooked"]) + STEP)
        game.happen("on plate", item="bacon")
        self.assertFalse(game.bell)
        game.happen("on plate", item="egg")
        self.assertTrue(game.bell)
        game.happen("off plate", item="egg")
        self.assertFalse(game.bell)
        self.assertEqual([c["do"] for c in game.changes], ["crack", "bell up", "bell down"])

    def test_burnt_food_is_served_too(self):
        game = Game()
        game.happen("ticket pulled")
        game.happen("dial on")
        crack(game)
        for item in ("bacon", "egg"):
            game.happen("on grill", item=item)
        cook(game, N["egg_burnt"] + STEP)
        for item in ("bacon", "egg"):
            self.assertEqual(game.doneness(item), "burnt")
            game.happen("on plate", item=item)
        game.happen("bell pressed")
        self.assertTrue(game.completed)

    def test_the_bell_does_nothing_while_it_is_down(self):
        game = Game()
        game.happen("ticket pulled")
        game.happen("bell pressed")
        self.assertFalse(game.over)

    # served
    def test_the_winning_plan_serves_the_order(self):
        game = Game()
        win(game)
        self.assertTrue(game.completed)
        self.assertEqual(game.changes[-1], {"do": "serve"})
        self.assertEqual(game.events[-1]["event"], "served")

    def test_the_shortcut_is_served_only_with_the_rule_off(self):
        game = Game(off=["cooked_first"])
        shortcut(game)
        self.assertTrue(game.completed, "with cooked_first off, raw food is served, so the shortcut tests this rule")

    # time_limit
    def test_our_time_limit_ends_the_trial_and_can_be_switched_off(self):
        game = Game()
        cook(game, N["time_limit"])
        self.assertTrue(game.timed_out)
        self.assertEqual(game.events[-1]["event"], "time is up")
        game = Game(off=["time_limit"])
        cook(game, N["time_limit"] + 1)
        self.assertFalse(game.over)

    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game(off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["a rule that does not exist"])


if __name__ == "__main__":
    unittest.main()
