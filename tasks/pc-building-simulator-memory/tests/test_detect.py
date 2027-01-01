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

    def test_physical_sequence(self):
        stroke = [0, 0, 0]

        def check(s):
            w = s.world
            for i, v in enumerate((w.buttons["unlatch"], w.gate, w.buttons["power"])):
                stroke[i] = max(stroke[i], w.b.getJointState(v, 0)[0])

        result = run("capacity_first", 7101, observe=check)
        self.assertTrue(result["completed"])
        self.assertTrue(all(x >= y for x, y in zip(stroke, (0.003, 0.018, 0.003))), stroke)
        events = [e["event"] for e in result["events"]]
        required = [
            "retainer_open",
            "failed_module_extracted",
            "returned",
            "spare_lifted",
            "seated",
            "retainer_closed",
            "power_test",
            "complete",
        ]
        self.assertEqual([event for event in events if event in required], required)

    def test_above_the_key(self):
        result = run("miss_power", 7101)
        self.assertFalse(result["completed"])
        self.assertFalse(any(e["event"] == "power_test" for e in result["events"]))
        self.assertEqual(result["benchmark_score"], 80)
