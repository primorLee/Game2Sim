"""Rules and adversarial controls independent of Bullet."""

import unittest

from env.layout import layout
from env.rules import Game


class Rules(unittest.TestCase):
    def test_unknown_control_is_rejected(self):
        with self.assertRaises(ValueError):
            Game(layout(5), ("unknown",))

    def stock(self, off=()):
        g = Game(layout(5), off)
        for i in range(4):
            g.load(str(i))
        g.tick = 767
        g.advance()
        self.assertEqual(g.plates, 0)
        g.tick += 1
        g.advance()
        self.assertEqual(g.plates, 4)
        return g

    def gear(self, g):
        before = g.gears
        g.request("gear", True)
        g.tick += 119
        g.advance()
        self.assertEqual(g.gears, before)
        g.tick += 1
        g.advance()
        self.assertEqual(g.gears, before + 1)

    def test_duplicate_feed(self):
        g = self.stock()
        g.load("2")
        self.assertEqual(g.outcome, "invalid_batch")
        self.assertEqual(g.plates, 4)

    def test_support_is_still_required(self):
        g = self.stock()
        self.gear(g)
        g.request("belt", False)
        self.assertFalse(g.ready)
        g.request("belt", True)
        self.assertEqual((g.gears, g.plates), (0, 1))
        g.tick += 119
        g.advance()
        self.assertEqual(g.belts, 0)
        g.tick += 1
        g.advance()
        self.assertEqual(g.belts, 2)
        self.assertEqual(g.outcome, "playing")
        self.assertLess(g.progress(), 100)

    def test_extra_gear_costs_the_plate(self):
        for off in [(), ("plate_cost",)]:
            g = self.stock(off)
            for _ in range(2):
                self.gear(g)
            self.assertEqual((g.gears, g.plates), (2, 0))
            g.request("belt", True)
            g.tick += 120
            g.advance()
            self.assertEqual(g.belts, 2 if off else 0)

    def test_contact_relaxation_does_not_bypass_resources(self):
        g = Game(layout(1), ("press",))
        g.request("belt", False)
        self.assertIn("assembly_without_press", [e["event"] for e in g.events])
        self.assertEqual(g.ready, 0)
