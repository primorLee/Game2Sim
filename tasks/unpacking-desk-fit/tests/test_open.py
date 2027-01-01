"""Checks on the real joint motors and contact detectors when Bullet is installed."""

import unittest
from importlib.util import find_spec

from env.trial import Session, run


@unittest.skipUnless(
    all(find_spec(m) for m in ("numpy", "pybullet", "pybullet_data")), "Requires installed physics"
)
class Interaction(unittest.TestCase):
    def test_action_limits(self):
        with Session(7) as s:
            with self.assertRaises(ValueError):
                s.advance("move", 0.1, 0, 0.22)
            with self.assertRaises(ValueError):
                s.advance("fingers", 0.12)
            with self.assertRaises(ValueError):
                s.advance("teleport", 0)
            s.advance("wait")
            self.assertEqual(s.game.tick, 60)
            self.assertEqual(s.game.progress(), 0)

    def test_a_high_pass_leaves_cover_closed(self):
        from policies.plans import open_box

        with Session(5) as s:
            for action in open_box(high=True):
                s.advance(*action)
            self.assertFalse(s.game.touched)
            self.assertFalse(s.game.opened)
            self.assertLess(abs(s.world.cover_position()), 0.001)

    def test_cover_force_then_five_lifts(self):
        forces = []

        def trace(session):
            if not session.game.opened:
                forces.append(session.world.cover_force())

        r = run("reserve", 4201, observe=trace)
        self.assertTrue(r["completed"])
        self.assertGreater(max(forces), 0.15)
        events = [e["event"] for e in r["events"]]
        self.assertLess(events.index("opened"), events.index("lifted"))
        self.assertEqual(events.count("lifted"), 5)
        self.assertEqual(events.count("accepted"), 5)
