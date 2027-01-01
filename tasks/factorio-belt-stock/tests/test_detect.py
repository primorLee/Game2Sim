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

    def test_real_parts_and_supported_belts(self):
        from env.products import supported

        maxima = [0] * 3

        def check(s):
            w = s.world
            for i, k in enumerate(("plate", "gear", "belt")):
                maxima[i] = max(maxima[i], len(w.products[k]))
            if s.game.outcome == "complete":
                self.assertTrue(supported(w))
                self.assertGreaterEqual(w.settle, 36)

        result = run("reserve", 8101, observe=check)
        self.assertTrue(result["completed"])
        self.assertEqual(maxima, [4, 1, 2])
        events = [x["event"] for x in result["events"]]
        self.assertEqual(events.count("lifted"), 4)
        self.assertEqual(events.count("feed"), 4)
        self.assertEqual(events.count("belt_pair_supported"), 1)

    def test_above_the_key(self):
        result = run("miss_assembly", 8101)
        self.assertFalse(result["completed"])
        self.assertEqual(result["source_score"], 0)
        self.assertFalse(any(e["event"] == "assembly_started" for e in result["events"]))
