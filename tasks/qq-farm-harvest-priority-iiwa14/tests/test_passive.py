"""Check spring mechanics on fixtures and map state vectors across render modes."""

import unittest

from tests.test_vine import READY


@unittest.skipUnless(READY, "requires MuJoCo and the local robot assets")
class PassiveContacts(unittest.TestCase):
    def test_camera_and_trial_share_physics(self):
        import numpy as np

        from env.layout import layout
        from env.scene import build

        trial, camera = (build(layout(6), visual) for visual in (False, True))
        self.assertEqual((trial.nq, trial.nv), (camera.nq, camera.nv))
        for key in ("qpos0", "jnt_qposadr", "jnt_dofadr", "body_mass", "jnt_stiffness"):
            np.testing.assert_array_equal(getattr(trial, key), getattr(camera, key))
        for model in (trial, camera):
            self.assertTrue(model.geom("yield4_4").conaffinity[0])
            self.assertTrue(model.geom("guide1").conaffinity[0])
            self.assertTrue(model.geom("guard_handle").contype[0])
            self.assertTrue(model.geom("start_key").contype[0])
        self.assertEqual(
            [trial.joint(i).name for i in range(trial.njnt)],
            [camera.joint(i).name for i in range(camera.njnt)],
        )

    def test_compression_and_recovery(self):
        import mujoco as mj

        from env.layout import layout
        from env.sim import Sim

        sim = Sim(layout(6))
        m, d = sim.m, sim.d
        self.assertEqual(d.ncon, 0)
        for i in range(5):
            self.assertAlmostEqual(m.body_subtreemass[m.body(f"crop{i}").id], 0.086)

        for pair in (("north0", "south0"), ("east0", "west0")):
            for name in pair:
                d.joint(name).qfrc_applied[0] = -10
            mj.mj_step(m, d, nstep=100)
            for name in pair:
                self.assertAlmostEqual(d.joint(name).qpos[0], -0.0004, places=6)
                d.joint(name).qfrc_applied[0] = 0
            mj.mj_step(m, d, nstep=100)
            for name in pair:
                self.assertAlmostEqual(d.joint(name).qpos[0], 0, places=6)

    def test_bending_reverses_under_opposite_loads(self):
        import mujoco as mj

        from env.layout import layout
        from env.sim import Sim

        sim = Sim(layout(6))
        m, d = sim.m, sim.d
        for sign in (1, -1):
            for name in ("shoot1", "plant1", "sunflower0"):
                d.joint(name).qfrc_applied[0] = sign * 0.02 * m.joint(name).stiffness[0]
            mj.mj_step(m, d, nstep=200)
            for name in ("shoot1", "plant1", "sunflower0"):
                self.assertGreater(sign * d.joint(name).qpos[0], 0.009)
