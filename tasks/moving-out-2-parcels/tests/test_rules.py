import unittest

from env.layout import layout
from env.rules import ADMIN_LIMIT_S, DEADLINE_S, HZ, Game


class Scoring(unittest.TestCase):
    def test_before_after_and_last_tick(self):
        g = Game(layout(0, 1))
        g.tick = DEADLINE_S * HZ - 1
        g.finish_step()
        self.assertEqual(g.outcome, "playing")
        g.tick += 1
        g.finish_step()
        self.assertEqual(g.outcome, "deadline")
        g = Game(layout(0, 1))
        g.tick = DEADLINE_S * HZ
        g.lift("box_1")
        g.delivery("box_1", "delivered", True)
        g.finish_step()
        self.assertEqual(g.outcome, "complete")

    def test_independent_administrative_limit(self):
        g = Game(layout(5), ("deadline",))
        g.tick = DEADLINE_S * HZ
        g.finish_step()
        self.assertEqual(g.outcome, "playing")
        g.tick = ADMIN_LIMIT_S * HZ
        g.finish_step()
        self.assertEqual(g.outcome, "administrative_timeout")

    def test_requires_lift_and_revokes_unsettled_delivery(self):
        g = Game(layout(5))
        g.delivery("box_1", "delivered", True)
        self.assertFalse(g.delivered)
        g.lift("box_1")
        g.delivery("box_1", "delivered", True)
        self.assertEqual(g.source_score(), 1)
        g.delivery("box_1", "removed", False)
        self.assertFalse(g.delivered)

    def test_invalid_waiver(self):
        with self.assertRaises(ValueError):
            Game(layout(2), ("grasp",))
