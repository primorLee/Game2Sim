"""Rules and adversarial controls independent of Bullet."""

import unittest

from env.layout import layout
from env.rules import Game


class Rules(unittest.TestCase):
    def test_unknown_control_is_rejected(self):
        with self.assertRaises(ValueError):
            Game(layout(5), ("unknown",))

    def assembled(self, i=0, off=()):
        g = Game(layout(5), off)
        g.release()
        g.extract()
        g.placement(True, i)
        g.latched = True
        return g

    def test_locked(self):
        g = Game(layout(3))
        g.extract()
        self.assertEqual(g.outcome, "invalid_order")
        self.assertFalse(g.removed)

    def test_capacity_cross_over(self):
        for index, off, expected in [
            (0, (), "complete"),
            (1, (), "failed_test"),
            (1, ("capacity",), "complete"),
        ]:
            g = self.assembled(index, off)
            g.test(True)
            self.assertEqual(g.outcome, expected)

    def test_return_and_seat_can_be_lost(self):
        for readings in [(False, 0), (True, None)]:
            g = self.assembled(off=("capacity",))
            g.placement(*readings)
            self.assertIsNone(g.installed)
            g.test(True)
            self.assertEqual(g.outcome, "failed_test")

    def test_unlatched_module_fails(self):
        g = self.assembled()
        g.latched = False
        g.test(True)
        self.assertEqual(g.outcome, "failed_test")

    def test_power_is_mandatory(self):
        g = self.assembled()
        g.test(False)
        self.assertFalse(g.tested)
        self.assertEqual(g.outcome, "playing")
        g = self.assembled(off=("press",))
        g.test(False)
        self.assertIn("power_without_press", [e["event"] for e in g.events])
        self.assertEqual(g.outcome, "complete")
