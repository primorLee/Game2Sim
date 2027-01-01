"""Independent clocks, terminal support and paired control."""

import unittest

from env.layout import layout
from env.rules import Game


class Rules(unittest.TestCase):
    def test_thresholds(self):
        for i, cook, burn in [(0, 2500, 5000), (1, 6000, 12000)]:
            g = Game()
            for ticks, edible in [
                (cook - 1, False),
                (cook, True),
                (burn - 1, True),
                (burn, False),
            ]:
                g.heat[i] = ticks - 1
                g.sample(i, 0, False, False)
                self.assertEqual(g.edible(i), edible)

    def test_off(self):
        g = Game(["burn"])
        g.heat[0] = 4999
        g.sample(0, -2, False, False)
        self.assertTrue(g.edible(0))
        self.assertFalse(g.edible(2))
        self.assertEqual(g.score, 0)
        with self.assertRaises(ValueError):
            Game(["time"])

    def test_pause(self):
        g = Game()
        for k in range(8):
            g.sample(1, None if k % 2 else 0, False, False)
        self.assertEqual(g.heat, [0, 4, 0, 0, 0])

    def test_transport(self):
        g = Game()
        g.heat[0] = 2720
        for _ in range(45):
            g.sample(0, None, True, False)
        self.assertEqual(g.score, 0)
        for j in range(2):
            g.sample(0, None, False, True)
            self.assertEqual(g.score, 0)
            for _ in range(39):
                g.sample(0, None, True, False)
            self.assertEqual(g.score, 0)
            g.sample(0, None, True, False)
            self.assertEqual(g.score, 1)
        self.assertEqual(sum(e["event"] == "delivered" for e in g.events), 1)

    def test_bad_food(self):
        g = Game()
        g.heat[0] = 5000
        for i in range(5):
            g.sample(i, None, False, True)
            for _ in range(50):
                g.sample(i, None, True, False)
        self.assertEqual(g.score, 0)

    def test_layout(self):
        self.assertEqual(len({repr(layout(i)) for i in range(16)}), 16)
        for i in range(16):
            self.assertEqual(layout(i), layout(i))
            for _, _, y in layout(i)["raw"]:
                self.assertLess(-y - 0.121, 0.52)
