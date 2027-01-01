"""Short MuJoCo regressions. The repository's standard-library jobs skip these."""

import importlib.util
import unittest
from pathlib import Path

HAS_MODEL = (
    Path(__file__).resolve().parents[1]
    / "downloads"
    / "hello_robot_stretch_3"
    / "stretch.xml"
).is_file()
HAS_SIM = all(
    importlib.util.find_spec(name) is not None for name in ("mujoco", "numpy")
)


@unittest.skipUnless(HAS_MODEL and HAS_SIM, "needs the Stretch 3 model and simulator")
class Physics(unittest.TestCase):
    def make(self, seed=39):
        from env.detect import Batch
        from env.rules import Game

        r = Batch(seed, Game())
        self.addCleanup(r.close)
        return r

    def test_fresh_reset_and_conservation(self):
        import numpy as np

        r = self.make()
        initial = r.d.qpos.copy()
        self.assertEqual(len(r.tips), 2)
        r.move("settle", 0.65)
        self.assertEqual(r.game.score, 0)
        self.assertEqual(r.game.ticks, 65)
        clone = self.make()
        self.assertEqual(clone.game.ticks, 0)
        self.assertTrue(np.array_equal(initial, clone.d.qpos))
        clone.move("settle", 0.65)
        self.assertTrue(np.array_equal(r.d.qpos, clone.d.qpos))
        self.assertEqual(r.contacts, clone.contacts)

    def test_policy_returns_copies_and_respects_limits(self):
        import numpy as np

        from env.agent import Player

        r = self.make()
        p = Player(r, "test")
        self.assertEqual(len(p.actuators), 10)
        state = p.sensors()
        self.assertEqual(
            set(state), {"t", "score", "joints", "velocity", "controls", "fingertips"}
        )
        self.assertLess(len(state["joints"]), r.m.nq)
        self.assertLess(len(state["velocity"]), r.m.nv)
        state["joints"][:] = 123
        self.assertNotEqual(r.d.qpos[0], 123)
        state["controls"][:] = 1e6
        self.assertFalse(np.any(r.d.ctrl == 1e6))
        p.step(state["controls"])
        np.testing.assert_array_equal(r.d.ctrl, p.limits[:, 1])
        for bad in [[0] * 9, [np.nan] * 10, [np.inf] * 10, [[0.0] * 10]]:
            with self.assertRaises(ValueError):
                p.step(bad)
        for bad in [0, -1, float("nan"), 1e8]:
            with self.assertRaises(ValueError):
                p.hold(bad)
        with self.assertRaises(ValueError):
            p.move(0.2, y=-0.8)
        p.hold(0.19)
        self.assertEqual(p.sensors()["t"], 0.2)
        self.assertTrue(np.all(r.d.ctrl[:2] == 0))

    def test_transport_rejects_a_missing_contact(self):
        from env.detect import End

        r = self.make()
        r.in_transit = 0
        with self.assertRaises(End):
            r.step(r.d.ctrl)
        self.assertIn("lost_grip", [e["event"] for e in r.game.events])
        self.assertEqual(r.game.score, 0)

    def test_sole_tray_support_cannot_replace_a_carry(self):
        import mujoco as mj

        from env.hearth import TRAY

        r = self.make(0)
        # Test fixture only. Policy observations exclude item coordinates.
        r.d.qpos[-35:-32] = [-0.75, -0.59, TRAY + 0.031]
        mj.mj_forward(r.m, r.d)
        r.game.heat[0] = 3100
        r.move("settle", 0.72)
        self.assertEqual(r.contacts[0], {"tray"})
        self.assertGreaterEqual(r.game.settled[0], 40)
        self.assertEqual(r.game.score, 0)

    def test_heat_follows_actual_support_and_is_paused_by_a_conflict(self):
        import mujoco as mj

        from env.hearth import GRILL

        r = self.make(0)
        r.d.qpos[-35:-32] = [0, -0.482, GRILL + 0.031]
        r.d.qpos[-28:-25] = [0, -0.618, GRILL + 0.031]
        mj.mj_forward(r.m, r.d)
        r.move("settle", 0.52)
        self.assertTrue(
            all(any(c.startswith("grate_0_") for c in r.contacts[i]) for i in [0, 1])
        )
        self.assertEqual(r.game.heat[:2], [0, 0])
        r.d.qpos[-28] = 0.15
        mj.mj_forward(r.m, r.d)
        r.move("settle", 0.52)
        self.assertTrue(all(t > 45 for t in r.game.heat[:2]))
