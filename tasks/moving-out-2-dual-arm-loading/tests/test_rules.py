"""Ideal event sequences for the timed objective. Runs with python -S."""

import unittest

from env.layout import DT, ITEMS
from env.rules import DEADLINE, DWELL, LIMIT, Game

ALL = frozenset(ITEMS)
LAST = ITEMS[-1]
REST = ALL - {LAST}
END = round(DEADLINE / DT)
CAP = round(LIMIT / DT)


def names(game):
    return [row["event"] for row in game.events]


class Delivery(unittest.TestCase):
    def test_only_known_switches_are_accepted(self):
        Game(("deadline", "delivery"))
        with self.assertRaises(ValueError):
            Game(("deadlien",))

    def test_dwell_measures_elapsed_intervals_and_awards_once(self):
        game = Game()
        self.assertEqual(len(ALL), 5)
        self.assertAlmostEqual(DWELL * DT, 0.250)
        for k in range(DWELL):
            game.tick(k, {LAST}, {LAST})
        self.assertFalse(game.credit)
        game.tick(DWELL, {LAST}, {LAST})
        self.assertEqual(game.credit, {LAST})
        for k in range(DWELL + 1, 2 * DWELL + 1):
            game.tick(k, {LAST}, {LAST})
        self.assertEqual(names(game).count("credit"), 1)
        self.assertEqual(game.result()["benchmark_score"], 20)
        self.assertEqual(game.result()["source_score"], 0)
        self.assertFalse(game.over)

    def test_one_bad_sample_resets_only_that_item(self):
        game = Game()
        for k in range(DWELL):
            game.tick(k, ALL, ALL)
        game.tick(DWELL, ALL, REST)
        self.assertEqual(game.credit, REST)
        for k in range(DWELL + 1, 2 * DWELL + 1):
            game.tick(k, ALL, ALL)
        self.assertFalse(game.completed)
        game.tick(2 * DWELL + 1, ALL, ALL)
        self.assertTrue(game.completed)

    def test_lost_support_or_exit_revokes_and_prevents_cumulative_win(self):
        displaced = ITEMS[0]
        others = ALL - {displaced}
        for inside in (ALL, others):
            with self.subTest(inside=inside):
                game = Game()
                for k in range(DWELL + 1):
                    game.tick(k, REST, REST)
                game.tick(DWELL + 1, inside, others if inside == ALL else ALL)
                self.assertNotIn(displaced, game.credit)
                for k in range(DWELL + 2, 2 * DWELL + 2):
                    game.tick(k, others, others)
                self.assertEqual(game.credit, others)
                self.assertEqual(names(game).count("revoke"), 1)
                self.assertFalse(game.completed)
                for k in range(2 * DWELL + 2, 3 * DWELL + 3):
                    game.tick(k, ALL, ALL)
                self.assertTrue(game.completed)
                self.assertNotIn("invalid_credit", names(game))

    def test_held_entry_only_wins_against_weakened_detector(self):
        for switches in ((), ("deadline",), ("delivery",)):
            with self.subTest(off=switches):
                game = Game(switches)
                for k in range(DWELL + 1):
                    game.tick(k, REST, REST)
                game.tick(DWELL + 1, ALL, REST)
                if "delivery" in switches:
                    self.assertTrue(game.completed)
                    invalid = {
                        e["item"] for e in game.events if e["event"] == "invalid_credit"
                    }
                    self.assertIn(LAST, invalid)
                else:
                    game.tick(DWELL + 2, REST, REST)
                    game.tick(CAP if switches else END, REST, REST)
                    self.assertFalse(game.completed)
                    self.assertTrue(game.timed_out)
                    self.assertEqual(game.result()["benchmark_score"], 80)
                    self.assertNotIn("invalid_credit", names(game))


class Clock(unittest.TestCase):
    def finish_at(self, tick, switches=()):
        game = Game(switches)
        for k in range(tick - DWELL, tick + 1):
            game.tick(k, ALL, ALL)
            if game.over:
                break
        return game

    def test_final_tick_is_inclusive(self):
        game = self.finish_at(END)
        self.assertEqual(game.result()["seconds"], DEADLINE)
        self.assertTrue(game.completed)
        self.assertFalse(game.timed_out)
        self.assertEqual(game.result()["source_score"], 1)
        self.assertEqual(game.result()["benchmark_score"], 100)
        self.assertEqual(names(game)[-1], "complete")
        with self.assertRaises(RuntimeError):
            game.tick(END + 1, set(), set())

    def test_one_tick_late_loses_and_only_removing_deadline_rescues_it(self):
        on = self.finish_at(END + 1)
        self.assertFalse(on.completed)
        self.assertTrue(on.timed_out)
        self.assertEqual(names(on)[-1], "deadline")
        self.assertEqual(on.result()["seconds"], DEADLINE)
        self.assertTrue(self.finish_at(END + 1, ("deadline",)).completed)
        with self.assertRaises(RuntimeError):
            on.tick(END + 1, ALL, ALL)

    def test_no_action_hits_the_correct_clock(self):
        self.assertLess(END, CAP)
        for off, stop, event in (
            ((), END, "deadline"),
            (("deadline",), CAP, "administrative_cap"),
        ):
            with self.subTest(off=off):
                game = Game(off)
                game.tick(0, set(), set())
                game.tick(stop - 1, set(), set())
                self.assertFalse(game.over)
                game.tick(stop, set(), set())
                self.assertEqual(names(game)[-1], event)
                self.assertEqual(game.events[-1]["missing"], sorted(ITEMS))
                self.assertTrue(game.timed_out)
                self.assertFalse(game.completed)
                self.assertEqual(game.result()["benchmark_score"], 0)
