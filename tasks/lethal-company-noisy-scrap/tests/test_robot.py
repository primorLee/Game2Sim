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

    def test_drive_budget_includes_gravity_at_every_pick_step(self):
        import numpy as np

        sim = self.sim
        m, d = sim.m, sim.d
        budget = np.array((87, 87, 87, 87, 12, 12, 12))
        arm = slice(2, 2 + sim.n)
        observe = sim._observe
        torques = []

        def sample():
            # Compensation in the passive channel also consumes motor torque.
            passive = np.where(m.jnt_actgravcomp[arm], 0, d.qfrc_gravcomp[arm])
            torques.append(d.qfrc_actuator[arm] + passive)
            observe()

        sim._observe = sample
        sim.pick()
        self.assertTrue(sim.lifted[0].on)
        self.assertGreater(sim.physics_steps, 0)
        self.assertEqual(len(torques), sim.physics_steps)
        peaks = np.max(np.abs(torques), axis=0)
        self.assertTrue(np.all(peaks <= budget + 1e-8), peaks)
        self.assertTrue(m.jnt_actgravcomp[arm].all())
        self.assertTrue(m.jnt_actfrclimited[arm].all())
        np.testing.assert_array_equal(m.jnt_actfrcrange[arm, 0], -budget)
        np.testing.assert_array_equal(m.jnt_actfrcrange[arm, 1], budget)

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

    def test_loaded_bypass_has_clearance(self):
        # The support pole must not graze either shutoff on the outer lane.
        import mujoco as mj
        import numpy as np

        s = self.sim
        s.pick()
        m = s.m
        robot = m.body("base").id
        scratch = mj.MjData(m)
        scratch.qpos[:] = s.d.qpos
        hits = set()
        for y in np.linspace(-2.6, 2.6, 105):
            scratch.qpos[:2] = [-4.6, y]
            scratch.joint("cargo0").qpos[:2] = [-4.6 + 0.5545, y]
            mj.mj_forward(m, scratch)
            for a, b in scratch.contact.geom:
                if m.body_rootid[m.geom_bodyid[b]] == robot:
                    a, b = b, a
                if (
                    m.body_rootid[m.geom_bodyid[a]] == robot
                    and b != m.geom("scrap0").id
                ):
                    hits.add(m.geom(b).name)
        self.assertFalse(hits)

    def test_camera_has_clear_forward_view(self):
        import numpy as np

        s = self.sim
        m, d = s.m, s.d
        # The driver and head cameras share the mast. Neither sits inside
        # the collision hull. The wrist shows the pinch from a separate link.
        center = d.geom("mast_head").xpos
        for view in ("outbound", "inbound", "east", "west"):
            for prefix in ("", "head_"):
                cam = d.camera(prefix + view)
                offset = cam.xpos - center
                self.assertGreater(
                    np.linalg.norm(offset[:2]), m.geom("mast_head").size[0]
                )
                self.assertGreater(np.dot(offset, -cam.xmat.reshape(3, 3)[:, 2]), 0.025)
