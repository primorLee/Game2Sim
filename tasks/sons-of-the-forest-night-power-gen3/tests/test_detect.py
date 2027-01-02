import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco"), "requires MuJoCo")
class ContactTests(unittest.TestCase):
    def test_teleporting_controls_does_not_engage_them(self):
        import mujoco as mj

        r = self.robot
        r.d.joint("travel").qpos[0] = 0.06
        r.d.joint("angle").qpos[0] = 1.2
        mj.mj_forward(r.m, r.d)
        for _ in range(10):
            r.detector.sample(r.d)
        self.assertFalse(any(r.detector.controls.engaged))

    def setUp(self):
        from env.trial import build

        self.robot = build(0, record=False)

    def test_pad_contact_stability_and_removal(self):
        import mujoco as mj

        from env.layout import DOCKS

        r = self.robot
        start = r.free_joints[0]
        r.d.qpos[start : start + 3] = (*DOCKS[0], 0.00058)
        mj.mj_forward(r.m, r.d)
        for _ in range(14):
            self.assertIsNone(r.detector.sample(r.d)[1])
        self.assertEqual(r.detector.sample(r.d)[1], 0)
        r.d.qpos[start + 2] = 0.0011
        mj.mj_forward(r.m, r.d)
        self.assertIsNone(r.detector.sample(r.d)[1])

    def test_travel_alone_does_not_switch(self):
        import mujoco as mj

        r = self.robot
        r.d.joint("plunger").qpos[0] = 0.008
        mj.mj_forward(r.m, r.d)
        for _ in range(10):
            self.assertFalse(r.detector.sample(r.d)[-1])

    def test_lost_part_cannot_score(self):
        r = self.robot
        r.d.qpos[r.free_joints[0] + 2] = -0.3
        r.wait(0.02)
        self.assertTrue(r.game.over)
        self.assertIn("part_lost", [e["event"] for e in r.game.events])

    def test_dock_choice_uses_pixels(self):
        import numpy as np

        from policies.plans import dock_from_rgb

        rgb = np.zeros((540, 960, 3), dtype=np.uint8)
        rgb[250:300, 632:638] = (218, 168, 92)
        self.assertEqual(dock_from_rgb(rgb), 1)
        rgb[250:300, 632:638] = (195, 57, 23)
        self.assertEqual(dock_from_rgb(rgb), 0)
