import math
import unittest

from env.rules import Game, DEADLINE, WATCHDOG, RANGE


class Rules(unittest.TestCase):
    def test_contact_overrides_departure(self):
        game = Game()
        for i in range(5):
            game.cargo(i, True)
        game.step(1, contact=True, pushed=True, robot_aboard=True)
        self.assertFalse(game.completed)
        self.assertEqual(game.events[-1]["event"], "captured")
        game.step(2, pushed=True, robot_aboard=True)
        self.assertEqual(game.seconds, 1)

    def test_requires_robot_and_five_distinct_items(self):
        for aboard in [True, False]:
            for count in [4, 5]:
                game = Game()
                for i in range(count):
                    game.cargo(i, True)
                    game.cargo(i, True)
                game.sealed = True
                game.step(10, pushed=True, robot_aboard=aboard)
                self.assertEqual(game.completed, aboard and count == 5)
                self.assertEqual(len(game.aboard), count)
                self.assertEqual(
                    game.score, (183 if count == 4 else 240) if aboard else 0
                )
                self.assertFalse(game.timed_out)

    def test_removal_no_duplicate_credit(self):
        for off in [(), ("manifest",)]:
            game = Game(off)
            for _ in range(4):
                game.cargo(0, True)
                game.cargo(0, False)
            game.cargo(0, True)
            game.sealed = True
            game.step(5, pushed=True, robot_aboard=True)
            self.assertEqual(game.completed, bool(off))
            self.assertEqual(game.score, 30)
            self.assertEqual(game.benchmark, 30 if off else 10)
            self.assertEqual(
                any(e["event"] == "duplicate_credit" for e in game.events), bool(off)
            )

    def test_clocks(self):
        game = Game()
        game.step(DEADLINE - 0.001)
        self.assertFalse(game.over)
        game.step(DEADLINE, pushed=True, robot_aboard=True)
        self.assertTrue(game.timed_out)
        self.assertEqual(game.events[-1]["event"], "departure_timeout")
        game = Game(["departure"])
        game.step(DEADLINE)
        self.assertFalse(game.over)
        game.step(WATCHDOG)
        self.assertTrue(game.timed_out)
        self.assertEqual(game.events[-1]["event"], "watchdog_timeout")

    def test_hearing_is_local_and_capture_is_independent(self):
        g = Game()
        self.assertFalse(g.heard((0, 0), None))
        self.assertTrue(g.heard((0, 0), (0, RANGE)))
        self.assertFalse(g.heard((0, 0), (0, RANGE + 0.001)))
        off = Game(["hearing"])
        self.assertFalse(off.heard((0, 0), (0, 0)))
        off.step(1, contact=True)
        self.assertTrue(off.over)
        self.assertEqual(off.events[-1]["event"], "captured")

    def test_reject_bad_inputs(self):
        with self.assertRaises(ValueError):
            Game(["anything"])
        with self.assertRaises(ValueError):
            Game().cargo(5, True)
        for value in (-1, math.nan, math.inf):
            with self.assertRaises(ValueError):
                Game().step(value)
