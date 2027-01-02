import unittest
from itertools import combinations

from env.rules import PANTRY, RULES, Game, resolve

SPLIT = (0, 2, 3, 4)
GROUP = (0, 1, 3, 4)


def cook(first, off=(), skip=False):
    g = Game(PANTRY, off)
    second = tuple(i for i in range(8) if i not in first)
    for p, ids in enumerate([first, second]):
        for k, item in enumerate(ids[:3] if skip else ids):
            g.happen("placed", cell=4 * p + k, item=item)
        g.happen("press", pot=p)
    return g


class Rules(unittest.TestCase):
    def test_each_partition(self):
        outcomes = []
        for a in combinations(range(8), 4):
            g = cook(a)
            g.tick(30.0)
            self.assertEqual(g.completed, len(set(a) & {0, 1}) == 1)
            outcomes.append(g.completed)
        self.assertEqual((sum(outcomes), len(outcomes)), (40, 70))

    def test_single_rule(self):
        a, b, c = cook(SPLIT), cook(GROUP), cook(GROUP, ["monster_recipe"])
        for g in (a, b, c):
            g.tick(10.0)
        self.assertEqual(b.ready, {0: "Monster Lasagna"})
        self.assertEqual(a.ready, {})
        for g in (a, b, c):
            g.tick(5.0)
        self.assertEqual(
            [(g.completed, g.score) for g in (a, b, c)], [(True, 125.0), (False, 100.0), (True, 125.0)]
        )

    def test_other_output(self):
        self.assertEqual(resolve(["berries"] * 4), "Fist Full of Jam")
        with self.assertRaises(ValueError):
            resolve(["morsel"] * 4)
        g = cook((3, 4, 5, 6))
        g.tick(10.0)
        self.assertFalse(g.completed)
        self.assertEqual(g.score, 75.0)

    def test_shortcut(self):
        bad, weak = cook(SPLIT, skip=True), cook(SPLIT, ["four_slots"], skip=True)
        for g in (bad, weak):
            g.tick(180.0)
        self.assertTrue(bad.timed_out)
        self.assertEqual(bad.score, 0.0)
        self.assertTrue(weak.completed)
        self.assertEqual(weak.seconds, 15.0)

    def test_no_reuse(self):
        g = Game(PANTRY)
        g.happen("placed", item=1, cell=3)
        with self.assertRaises(ValueError):
            g.happen("placed", item=1, cell=5)
        g.happen("removed", item=1, cell=3)
        self.assertEqual(g.board, {})
        busy = cook(SPLIT)
        busy.happen("removed", item=0, cell=0)
        self.assertTrue(busy.over)
        self.assertEqual(busy.events[-1]["event"], "batch_disturbed")

    def test_repeat_start(self):
        g = cook(SPLIT)
        g.tick(12.0)
        g.happen("press", pot=0)
        g.tick(3.0)
        self.assertTrue(g.completed)
        self.assertEqual(g.seconds, 15.0)

    def test_deadline_and_tie(self):
        g = Game(PANTRY)
        g.tick(150.0)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.events[-1]["event"], "simulation_watchdog")
        g = cook(SPLIT)
        g.tick(15.0)
        g.tick(200.0)
        self.assertFalse(g.timed_out)

    def test_incomplete_without_time_limit(self):
        game = cook(SPLIT, ["watchdog"], skip=True)
        game.tick(300.0)
        self.assertFalse(game.over)
        self.assertFalse(game.completed)
        self.assertEqual(game.score, 0.0)
        self.assertEqual(game.cooking, {})
        self.assertEqual(game.events[-1]["event"], "incomplete_start")

    def test_config(self):
        for key in RULES:
            Game(PANTRY, [key])
        with self.assertRaises(ValueError):
            Game(PANTRY, ["typo"])
