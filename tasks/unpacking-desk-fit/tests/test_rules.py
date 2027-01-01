import unittest

from env.layout import NAMES, layout
from env.rules import DWELL, Game


class Rules(unittest.TestCase):
    def test_movement_without_contact_cannot_open(self):
        g = Game(layout(11))
        g.cover(0.18, 0)
        self.assertFalse(g.opened)
        g.lift("memo")
        self.assertFalse(g.lifted)
        g.cover(0.11, 1.2)
        self.assertFalse(g.opened)
        g.cover(0.175, 0)
        self.assertTrue(g.opened)

    def test_success_needs_lifts(self):
        g = Game(layout(11))
        g.cover(0.17, 1.0)
        readings = {name: (True, i, True) for i, name in enumerate(NAMES)}
        for _ in range(DWELL):
            g.evaluate(readings)
        self.assertEqual(g.source_score(), 0)
        for name in NAMES:
            g.lift(name)
        for _ in range(DWELL):
            g.evaluate(readings)
        self.assertEqual(g.source_score(), 1)
        self.assertEqual(g.progress(), 100)

    def test_unknown_ablation(self):
        with self.assertRaises(ValueError):
            Game(layout(12), ("contact",))
