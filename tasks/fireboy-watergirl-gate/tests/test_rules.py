"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env.rules import FOULS, RULES, Game


def play(game, *events):
    for event, facts in events:
        game.tick(1.0)
        game.happen(event, **facts)
        game.settle()
    return game


def gems(robot):
    return [("gem_collected", dict(robot=robot, gem=f"{robot}_{room}")) for room in ("near", "far")]


NEAR, FAR = dict(button="near"), dict(button="far")
# red holds the near button, blue goes through, with what happens in the order of the two plans
OPENING = [("button_pressed", NEAR), ("gate_open", {}), ("crossed", dict(robot="blue"))]
HELPED = [("button_pressed", FAR), ("button_released", NEAR), ("crossed", dict(robot="red")), ("button_released", FAR), ("gate_shut", {})]


class Rules(unittest.TestCase):
    def test_the_winning_plan_wins_by_the_rules_alone(self):
        game = play(Game(), *OPENING, *HELPED, *gems("blue"), ("docked", dict(robot="blue")), *gems("red"), ("docked", dict(robot="red")))
        self.assertTrue(game.over and game.completed)
        self.assertEqual((game.score, game.sub_goals(), game.benchmark()), (4, 8, 100.0))
        self.assertEqual(game.events[-1]["event"], "both_robots_are_out")

    def test_the_losing_plan_loses_by_the_rules_alone(self):
        game = play(Game(), *OPENING, *gems("blue"), ("docked", dict(robot="blue")))
        self.assertFalse(game.over, "the partner still holds the near button")
        play(game, ("button_released", NEAR), ("gate_shut", {}))
        self.assertTrue(game.over)
        self.assertFalse(game.completed or game.timed_out)
        self.assertEqual(game.events[-1]["event"], "nobody_can_open_the_gate")

    def test_the_gate_is_open_only_while_a_button_is_held(self):
        game = play(Game(), ("button_pressed", NEAR))
        self.assertTrue(game.gate_wants_open())
        play(game, ("button_pressed", FAR), ("button_released", NEAR))
        self.assertTrue(game.gate_wants_open(), "either button will do")
        play(game, ("button_released", FAR))
        self.assertFalse(game.gate_wants_open())

    def test_with_the_tested_rule_off_one_press_is_enough(self):
        game = play(Game(off=["button_must_be_held"]), *OPENING, *gems("blue"), ("docked", dict(robot="blue")), ("button_released", NEAR))
        self.assertTrue(game.gate_wants_open())
        self.assertFalse(game.over)
        play(game, ("crossed", dict(robot="red")), *gems("red"), ("docked", dict(robot="red")))
        self.assertTrue(game.completed)

    def test_an_exit_takes_only_a_robot_with_both_gems(self):
        game = Game()
        self.assertFalse(game.may_dock("red"))
        play(game, *gems("red"))
        self.assertTrue(game.may_dock("red"))
        play(game, ("gem_lost", dict(robot="red", gem="red_near")))
        self.assertFalse(game.may_dock("red"))
        self.assertEqual(game.score, 1)

    def test_an_exit_keeps_its_robot_unless_the_rule_is_off(self):
        for off in ((), ("exit_keeps_robot",)):
            game = play(Game(off), ("docked", dict(robot="blue")))
            self.assertEqual(game.parked("blue"), not off)
            self.assertEqual(game.over, not off, "the gate is shut and the partner is in the near room")
        play(game, ("left_exit", dict(robot="blue")))
        self.assertEqual(game.sub_goals(), 0)

    def test_a_gem_and_a_crossing_count_once(self):
        game = play(Game(), *OPENING, ("went_back", dict(robot="blue")), ("crossed", dict(robot="blue")), gems("red")[0], gems("red")[0])
        self.assertEqual(game.sub_goals(), 2)

    def test_each_foul_loses_the_level_and_is_still_reported_with_its_rule_off(self):
        for event, rule in FOULS.items():
            game = play(Game(), (event, dict(robot="red")))
            self.assertTrue(game.over and not game.completed, event)
            self.assertEqual(game.events[-1]["event"], event)
            if rule:
                game = play(Game(off=[rule]), (event, dict(robot="red")))
                self.assertFalse(game.over, event)
                self.assertEqual(game.events[-1]["event"], event)

    def test_a_round_that_never_ends_is_stopped(self):
        game = Game()
        for _ in range(23999):
            game.tick(0.01)
            game.settle()
        self.assertFalse(game.over)
        game.tick(0.01)
        game.settle()
        self.assertEqual(game.seconds, 240.0)
        self.assertTrue(game.over and game.timed_out and not game.completed)
        self.assertEqual(game.events[-1]["event"], "round_too_long")

    def test_what_goes_wrong_in_the_last_moment_counts_before_the_win(self):
        for event, facts, over in (("gem_lost", dict(robot="blue", gem="blue_far"), False), ("gem_thrown", dict(gem="blue_far"), True)):
            game = play(Game(), *OPENING, *HELPED, *gems("blue"), ("docked", dict(robot="blue")), *gems("red"))
            game.tick(0.01)
            game.happen("docked", robot="red")
            game.happen(event, **facts)  # in the same moment
            game.settle()
            self.assertEqual((game.over, game.completed), (over, False), event)
        # a gem that is on its way out of a bin does not count as lost yet, and the win waits for it
        game = play(Game(), *OPENING, *HELPED, *gems("blue"), ("docked", dict(robot="blue")), *gems("red"))
        game.happen("docked", robot="red")
        game.settle(loose={"red_near"})
        self.assertFalse(game.over)
        game.settle()
        self.assertTrue(game.completed)

    def test_a_gate_that_is_still_closing_is_not_shut(self):
        game = play(Game(), ("button_pressed", NEAR), ("crossed", dict(robot="blue")), *gems("blue"), ("docked", dict(robot="blue")))
        game.happen("button_released", button="near")  # the gate never opened all the way, so there was no gate_open
        game.settle(shut=False)
        self.assertFalse(game.over)
        game.settle(shut=True)
        self.assertEqual(game.events[-1]["event"], "nobody_can_open_the_gate")

    def test_a_partner_that_is_already_behind_the_gate_is_not_shut_out(self):
        game = play(Game(), ("button_pressed", NEAR), ("gate_open", {}), ("crossed", dict(robot="blue")), *gems("blue"), ("docked", dict(robot="blue")))
        game.happen("button_released", button="near")
        game.settle(shut=True, beyond={"red", "blue"})
        self.assertFalse(game.over)

    def test_lifting_a_gem_is_reported_and_earns_nothing(self):
        game = play(Game(), ("gem_lifted", dict(robot="red", gem="red_near")))
        self.assertEqual((len(game.events), game.score, game.sub_goals()), (1, 0, 0))

    def test_an_unknown_event_is_refused(self):
        with self.assertRaises(ValueError):
            Game().happen("something else")

    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game(off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["a rule that does not exist"])


if __name__ == "__main__":
    unittest.main()
