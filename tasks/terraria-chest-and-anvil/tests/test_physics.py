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
        from env.detect import Forge
        from env.rules import Game

        r = Forge(seed, Game())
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
            set(state), {"t", "recipes", "joints", "velocity", "controls", "fingertips"}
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
        r.in_transit = "ore1"
        with self.assertRaises(End):
            r.step(r.d.ctrl)
        self.assertIn("lost_grip", [e["event"] for e in r.game.events])
        self.assertEqual(r.game.score, 0)

    def test_unhandled_ore_cannot_create_a_product(self):
        import mujoco as mj

        from env.layout import FORGE, HALF, TOP

        r = self.make(0)
        # Detector fixture only. Policies can never reposition a body.
        z = TOP + HALF["ore1"][2]
        r.d.joint("ore1_joint").qpos[:3] = [*FORGE, z]
        mj.mj_forward(r.m, r.d)
        r.move("settle", 0.38)
        self.assertNotIn("ore1", r.desk)
        r.move("settle", 0.31)
        self.assertIn("ore1", r.desk)
        self.assertEqual(r.game.score, 0)
        self.assertNotIn("Fe3", r.game.live)
        self.assertLess(r.at("Fe3")[2], 0)
        self.assertEqual(r.contacts["ore1"], {"tray"})

    def test_unique_anvil_colliders(self):
        r = self.make()
        names = {r.names[k] for k, owner in r.owners.items() if owner == "anvil"}
        self.assertEqual(names, {"anvil_foot", "anvil_web", "anvil_face"})
        self.assertAlmostEqual(float(r.m.body("anvil").mass[0]), 0.319)
