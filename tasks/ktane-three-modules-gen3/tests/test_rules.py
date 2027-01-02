"""One test for each row of RULES.md. Needs no simulator."""

import itertools
import json
import unittest
from importlib.util import find_spec

from env.manual import answers, key_of_the_digit, looks_back, right_key
from env.rules import GOALS, Game


def views(*rows):
    return [{"stage": k, "display": d, "labels": list(labels)} for k, (d, *labels) in enumerate(rows, 1)]


ROUND = views((3, 1, 4, 2, 3), (2, 1, 3, 4, 2), (2, 3, 4, 2, 1), (3, 3, 1, 2, 4), (3, 1, 4, 3, 2))  # right: 3 3 3 3 4
OTHER = views((1, 2, 1, 4, 3), (4, 2, 1, 4, 3), (1, 2, 1, 4, 3), (1, 1, 4, 2, 3), (1, 3, 1, 4, 2))


def bomb(**more):
    return {"serial": "AB1CD2", "batteries": 0, "indicators": [], "wires": ["red", "black", "yellow", "black", "black"], "button": {"color": "blue", "word": "PRESS"}, "strip": ["blue", "white", "red"], "memory": [ROUND, OTHER, OTHER], **more}


def wait(game, seconds):
    for _ in range(round(seconds * 100)):
        game.tick(0.01)


def remember(game):
    """Plays Memory as the manual says."""
    book = {}
    while "memory" not in game.solved and not game.over:
        view = game.view()
        if view:
            at = right_key(view, book)
            book[view["stage"]] = (at, view["labels"][at - 1])
            game.keys({at})
        game.tick(0.01)


class Bomb(unittest.TestCase):
    def test_three_modules_defuse_it(self):
        game = Game(bomb())
        game.cut(1)
        remember(game)
        game.button_down()
        wait(game, 1.0)
        while "4" not in game.clock():
            game.tick(0.01)
        self.assertFalse(game.over)
        game.button_up()
        self.assertTrue(game.over and game.completed)
        self.assertEqual((game.score(), game.benchmark(), game.events[-1]["event"], tuple(sorted(game.done))), (3, 100.0, "bomb_defused", tuple(sorted(GOALS))))

    def test_any_order(self):
        game = Game(bomb(button={"color": "red", "word": "HOLD"}))
        remember(game)
        game.button_down(), game.tick(0.1), game.button_up()
        game.cut(1)
        self.assertTrue(game.completed)

    def test_third_strike_explodes(self):
        game = Game(bomb())
        for wire in (2, 3):
            game.cut(wire)
            self.assertFalse(game.over)
        game.cut(4)
        self.assertTrue(game.over and not game.completed and not game.timed_out)
        self.assertEqual((game.strikes, game.events[-1]["event"]), (3, "bomb_exploded"))

    def test_five_minutes(self):
        game = Game(bomb())
        wait(game, 299.9)
        self.assertEqual((game.over, game.clock()), (False, "0:01"))
        wait(game, 0.2)
        self.assertTrue(game.over and game.timed_out)

    def test_clock_runs_faster_after_strikes(self):
        game = Game(bomb())
        wait(game, 10)
        self.assertAlmostEqual(game.left, 290, 5)
        game.cut(2)
        wait(game, 10)
        self.assertAlmostEqual(game.left, 277.5, 5)
        game.cut(3)
        wait(game, 10)
        self.assertAlmostEqual(game.left, 262.5, 5)

    def test_nothing_counts_after_the_end(self):
        game = Game(bomb())
        for wire in (2, 3, 4, 1):
            game.cut(wire)
        self.assertEqual((game.score(), game.strikes), (0, 3))


class Wires(unittest.TestCase):
    def test_wrong_wire_is_a_strike_and_the_right_one_still_solves(self):
        game = Game(bomb())
        game.cut(5)
        self.assertEqual((game.strikes, game.score()), (1, 0))
        game.cut(1)
        self.assertEqual((game.strikes, game.score()), (1, 1))

    def test_a_cut_after_the_solution_changes_nothing(self):
        game = Game(bomb())
        game.cut(1), game.cut(2), game.cut(1)
        self.assertEqual((game.strikes, game.score(), game.cuts), (0, 1, {1, 2}))


class Button(unittest.TestCase):
    def press(self, game, seconds):
        game.button_down()
        wait(game, seconds)
        strip = game.strip()
        game.button_up()
        return strip

    def test_short_press(self):
        game = Game(bomb(button={"color": "red", "word": "HOLD"}))
        self.assertIsNone(self.press(game, 0.3))
        self.assertEqual(game.solved, {"button"})

    def test_short_press_held_too_long(self):
        game = Game(bomb(button={"color": "red", "word": "HOLD"}))
        self.assertEqual(self.press(game, 0.6), "blue")
        self.assertEqual((game.solved, game.strikes), (set(), 1))

    def test_hold_let_go_too_early(self):
        game = Game(bomb())
        self.press(game, 0.3)
        self.assertEqual(game.strikes, 1)

    def test_release_needs_the_digit(self):
        game = Game(bomb())
        wait(game, 13)
        self.press(game, 1.5)  # 4:46 has a 4
        self.assertEqual((game.solved, game.strikes), ({"button"}, 0))
        game = Game(bomb(strip=["yellow", "white", "red"]))
        wait(game, 13)
        self.press(game, 1.5)  # 4:46 has no 5
        self.assertEqual((game.solved, game.strikes), (set(), 1))

    def test_the_plan_lets_go_in_time(self):
        """The button comes up some time after the decision. Whenever the robot begins to watch, the digit has to be there still, also where the countdown runs faster."""
        from policies.plans import Countdown

        for strikes in (0, 1, 2):
            for digit, begin in itertools.product("145", range(0, 1000, 30)):
                game = Game(bomb())
                game.left, game.strikes = 220.0 + begin / 100, strikes
                watch, need, waited = Countdown(0.02), 0.26, 0
                while watch.sees({"clock": game.clock(), "strikes": strikes})(digit) < need:
                    game.tick(0.02)
                    waited += 0.02
                self.assertLess(waited, 70)
                for _ in range(11):  # 0.22 s, the slowest of the three robots
                    game.tick(0.02)
                    self.assertIn(digit, game.clock(), (strikes, digit, begin))

    def test_a_hidden_countdown_is_no_basis(self):
        from policies.plans import Countdown

        watch = Countdown(0.02)
        self.assertEqual(watch.sees({"clock": "3:40", "strikes": 0})("4"), 0.0)  # nobody knows how old this second is
        self.assertEqual(watch.sees({"clock": "3:44", "strikes": 0})("4"), 5 - 0.02)
        self.assertEqual(watch.sees({})("4"), 0.0)
        self.assertEqual(watch.sees({"clock": "3:41", "strikes": 2})("4"), 1 / 1.5)

    def test_every_hold_has_its_own_strip(self):
        game = Game(bomb(strip=["yellow", "white", "red"]))
        wait(game, 13)
        self.assertEqual([self.press(game, 1.0), self.press(game, 1.0)], ["yellow", "white"])


class Memory(unittest.TestCase):
    def test_wrong_key_goes_back_to_stage_1_with_new_numbers(self):
        game = Game(bomb())
        game.keys({3})
        wait(game, 2)
        self.assertEqual(game.view()["stage"], 2)
        game.keys({1})
        self.assertEqual((game.strikes, game.stage, game.view()), (1, 1, None))
        wait(game, 2)
        self.assertEqual(game.view(), OTHER[0])

    def test_no_press_counts_while_it_is_dark(self):
        game = Game(bomb())
        game.keys({3})
        wait(game, 1)
        game.keys({1})
        self.assertEqual((game.strikes, game.stage), (0, 2))

    def test_all_four_keys_at_once_are_three_strikes(self):
        game = Game(bomb())
        game.keys({1, 2, 3, 4})
        self.assertTrue(game.over and game.strikes == 3)

    def test_sub_goals_count_once(self):
        game = Game(bomb())
        game.keys({3}), wait(game, 2), game.keys({1}), wait(game, 2)
        remember(game)
        self.assertEqual(sorted(game.done), [f"memory_stage_{k}" for k in range(1, 6)])

    def test_without_the_rule_the_digit_is_right(self):
        game = Game(bomb(), off=("earlier_presses_count",))
        while "memory" not in game.solved:
            view = game.view()
            if view:
                game.keys({key_of_the_digit(view) if looks_back(view) else right_key(view, {})})
            game.tick(0.01)
        self.assertEqual(game.strikes, 0)
        with self.assertRaises(ValueError):
            Game(bomb(), off=("no such rule",))

    def test_right_keys_of_the_example(self):
        self.assertEqual(answers(ROUND), [3, 3, 3, 3, 4])


@unittest.skipUnless(find_spec("numpy"), "needs NumPy")
class NoMemory(unittest.TestCase):
    def test_the_kept_player_wins_as_often_as_it_says(self):
        """policies/no_memory.json against the exact chance, and against many seeds."""
        import numpy as np

        import luck

        kept = json.loads(luck.KEPT.read_text(encoding="utf-8"))
        table = {stage: np.array([int(at) - 1 for at in kept["positions"][str(stage)]]) for stage in luck.LATER}
        once = luck.Rounds(True).chance(table)
        self.assertAlmostEqual(once, kept["chance_in_one_try"], places=5)
        won = sum(luck.wins(table, seed) for seed in range(1000, 4000)) / 3000
        self.assertLess(abs(won - (1 - (1 - once) ** 3)), 0.03)


if __name__ == "__main__":
    unittest.main()
