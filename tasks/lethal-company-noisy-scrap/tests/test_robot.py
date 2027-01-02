"""Physical and optical contracts for the mobile arm."""

import unittest
from env.hardware import MOUNT
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco"), "needs MuJoCo")
class Robot(unittest.TestCase):
    def setUp(self):
        from env.rules import Game
        from env.sim import Simulation
        from env.trial import layout

        self.sim = Simulation(layout(100), Game())
        self.addCleanup(self.sim.close)

    def test_vertical_path_and_dynamic_pick(self):
        import mujoco as mj
        import numpy as np

        sim = self.sim
        m = sim.m
        self.assertEqual(mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, "lift"), -1)
        self.assertEqual(m.body(MOUNT).parentid[0], m.body("base").id)
        scratch = mj.MjData(m)
        for path, low in (
            (sim.lower, 0),
            (sim.raise_load[::-1], 0),
            (sim.release, 0.008),
        ):
            tips = []
            for q in path:
                scratch.qpos[2 : sim.n + 2] = q
                mj.mj_kinematics(m, scratch)
                hand = scratch.body("hand")
                tips.append(hand.xpos + 0.103 * hand.xmat.reshape(3, 3)[:, 2])
            tips = np.array(tips)
            self.assertLess(np.max(np.abs(tips[:, :2] - [0.5545, 0])), 1e-6)
            self.assertAlmostEqual(tips[0, 2], 0.9315, places=6)
            self.assertAlmostEqual(tips[-1, 2], 0.8015 + low, places=6)
            self.assertTrue((np.diff(tips[:, 2]) < 0).all())
        mount = sim.d.body(MOUNT).xpos.copy()
        sim.pick()
        self.assertTrue(sim.lifted[0].on)
        self.assertAlmostEqual(sim.cargo[0].qpos[2], 0.9315, delta=0.002)
        self.assertAlmostEqual(sim.d.body(MOUNT).xpos[2], mount[2], places=8)

    def test_sensor_mounts_and_visible_meshes(self):
        import mujoco as mj
        import numpy as np

        from env.sim import Tools

        m = self.sim.m
        for direction in ("outbound", "inbound", "west", "east"):
            self.assertEqual(
                m.cam_bodyid[m.camera("head_" + direction).id], m.body("base").id
            )
        self.assertEqual(m.cam_bodyid[m.camera("wrist").id], m.body("hand").id)
        with self.assertRaises(ValueError):
            Tools(self.sim).observe("guard")
        # A mesh reference by itself falls back to a sphere on an untyped geom.
        visuals = (m.geom_dataid >= 0) & (m.geom_group == 1)
        self.assertGreater(np.count_nonzero(visuals), 0)
        self.assertTrue((m.geom_type[visuals] == mj.mjtGeom.mjGEOM_MESH).all())
