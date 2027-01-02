"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env.rules import RULES, TASKS, Game


def alarm(off=()):
    game = Game(off)
    game.happen("sabotage", what="reactor")
    return game


def work(game, skip=()):
    """All tasks of the crew, done in the right way."""
    if "card" not in skip:
        game.happen("card swiped", speed=0.11)
    if "buttons" not in skip:
        for number in (1, 2, 3):
            game.happen("button pressed", number=number)
    if "breaker" not in skip:
        game.happen("breaker down")
    if "garbage" not in skip:
        game.happen("chute emptied")


def hold_both(game):
    for scanner in ("upper", "lower"):
        game.happen("scanner held", scanner=scanner)


class Rules(unittest.TestCase):
    def test_all_tasks_and_a_stable_reactor_win(self):
        game = alarm()
        hold_both(game)
        self.assertFalse(game.over)
        work(game)
        self.assertTrue(game.completed)
        self.assertEqual(game.score, len(TASKS) + 1)

    def test_the_order_does_not_matter(self):
        game = alarm()
        work(game)
        self.assertFalse(game.over)
        hold_both(game)
        self.assertTrue(game.completed)

    def test_one_missing_task_is_not_a_win(self):
        for task in TASKS:
            game = alarm()
            hold_both(game)
            work(game, skip=[task])
            self.assertFalse(game.over, task)

    def test_a_task_counts_once(self):
        game = Game()
        game.happen("breaker down")
        game.happen("breaker down")
        self.assertEqual(game.score, 1)

    def test_the_card_needs_the_right_speed(self):
        game = Game()
        for speed in (game.number["swipe_min"] - 0.01, game.number["swipe_max"] + 0.01):
            game.happen("card swiped", speed=speed)
            self.assertNotIn("card", game.done)
        game.happen("card swiped", speed=game.number["swipe_min"])
        self.assertIn("card", game.done)

    def test_the_buttons_need_the_right_order(self):
        game = Game()
        for number in (1, 3, 2, 3):
            game.happen("button pressed", number=number)
        self.assertNotIn("buttons", game.done)
        for number in (1, 2, 3):
            game.happen("button pressed", number=number)
        self.assertIn("buttons", game.done)

    def test_a_robot_that_is_caught_loses_the_level(self):
        game = Game()
        game.happen("caught", robot="red")
        self.assertTrue(game.over and not game.completed and not game.timed_out)

    def test_with_the_impostor_off_nobody_is_caught(self):
        game = Game(["impostor"])
        game.happen("caught", robot="red")
        self.assertFalse(game.over)

    def test_one_scanner_after_the_other_is_not_enough(self):
        game = alarm()
        for scanner in ("upper", "lower"):
            game.happen("scanner held", scanner=scanner)
            game.happen("scanner released", scanner=scanner)
        self.assertFalse(game.stable)

    def test_two_hands_on_one_scanner_are_not_enough(self):
        game = alarm()
        for _ in range(2):
            game.happen("scanner held", scanner="upper")
        self.assertFalse(game.stable)

    def test_with_two_hands_off_one_scanner_is_enough(self):
        game = alarm(["two_hands"])
        game.happen("scanner held", scanner="upper")
        self.assertTrue(game.stable)

    def test_the_reactor_melts_down_when_the_time_is_up(self):
        game = alarm()
        game.tick(game.number["meltdown"] - 0.1)
        self.assertFalse(game.over)
        game.tick(0.2)
        self.assertTrue(game.timed_out and not game.completed)

    def test_without_an_alarm_there_is_no_clock_and_nothing_to_save(self):
        game = Game()
        game.tick(1000)
        hold_both(game)
        self.assertFalse(game.over or game.stable)

    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game(off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["a rule that does not exist"])


if __name__ == "__main__":
    unittest.main()
