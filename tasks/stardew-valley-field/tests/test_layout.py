"""The layouts and the ways, without a simulator."""

import math
import unittest

from env.layout import BIN_BACK, LANES, STAND, layout, route
from env.rules import Game
from env.trial import describe


class Layouts(unittest.TestCase):
    def test_a_seed_gives_one_layout(self):
        self.assertEqual(layout(5), layout(5))
        self.assertNotEqual(layout(5), layout(6))

    def test_work_is_split(self):
        for seed in range(50):
            lay = layout(seed)
            self.assertEqual((len(lay["ripe"]), sorted(lay["ripe"] + lay["dry"])), (3, list(range(9))))

    def test_no_way_crosses_a_plot(self):
        """The base is 0.25 m wide from its middle, and a plot 0.15 m."""
        for seed in range(30):
            lay = layout(seed)
            stands = [lay["start"], (lay["pump"][0] + STAND, lay["pump"][1]), (lay["bin"][0] - BIN_BACK, lay["bin"][1])] + [(x, y - STAND) for x, y in lay["plots"]]
            for a in stands:
                for b in stands:
                    at = a
                    for point in route(a, b):
                        for k in range(21):
                            x, y = (at[i] + (point[i] - at[i]) * k / 20 for i in (0, 1))
                            self.assertTrue(all(abs(x - px) > .4 or abs(y - py) > .4 for px, py in lay["plots"]), (seed, a, b))
                        at = point
                    self.assertLess(math.dist(at, b), 0.011)

    def test_lanes_lie_between_the_columns(self):
        self.assertTrue(all(abs(lane - column) >= 0.69 for lane in LANES for column in (-1.4, 0, 1.4)))

    def test_every_layout_tells_the_plans_apart(self):
        for seed in range(50):
            self.assertEqual(describe(seed)["problems"], [])


class Plans(unittest.TestCase):
    """The plans, played by the rules alone."""

    def play(self, refill_when, off=()):
        g = Game(range(6), range(6, 9), off, day_seconds=0)
        for plot in range(6):
            if refill_when(g):
                g.happen("refilled")
            g.happen("sprayed", plot=plot)
        for crop in range(6, 9):
            g.happen("harvested", crop=crop)
            g.happen("shipped", crop=crop)
        return g

    def test_fillings(self):
        count = lambda g: sum(e["event"] == "refilled" for e in g.events)
        win, lose = self.play(lambda g: g.can == 0), self.play(lambda g: True)
        self.assertEqual((win.completed, count(win), lose.completed, count(lose)), (True, 2, True, 6))

    def test_the_shortcut_needs_the_rule_switched_off(self):
        g = self.play(lambda g: False)
        self.assertFalse(g.completed)
        self.assertAlmostEqual(g.done(), 100 / 3)
        self.assertTrue(self.play(lambda g: False, off=["can_runs_dry"]).completed)


if __name__ == "__main__":
    unittest.main()
