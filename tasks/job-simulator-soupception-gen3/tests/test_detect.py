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

    def test_containment_needs_support_and_time(self):
        import mujoco as mj

        from env.layout import FLOOR, POT

        r = self.robot
        start = r.free_joints[0]
        r.d.qpos[start : start + 3] = (*POT, FLOOR - 0.00001)
        mj.mj_forward(r.m, r.d)
        for _ in range(14):
            self.assertEqual(r.detector.sample(r.d)[0], [])
        self.assertEqual(r.detector.sample(r.d)[0], [0])
        r.d.qpos[start + 2] = FLOOR + 0.001
        mj.mj_forward(r.m, r.d)
        self.assertEqual(r.detector.sample(r.d)[0], [])

    def test_travel_alone_cannot_fill(self):
        import mujoco as mj

        r = self.robot
        r.d.joint("plunger").qpos[0] = 0.008
        mj.mj_forward(r.m, r.d)
        for _ in range(10):
            self.assertFalse(r.detector.sample(r.d)[-1])

    def test_single_stroke_one_fill(self):
        from env.layout import TAP

        r = self.robot
        from policies.plans import pull

        pull(r)
        r.press(TAP)
        self.assertTrue(r.game.cup)
        self.assertFalse(r.game.water)
        self.assertEqual(sum(e["event"] == "pitcher_filled" for e in r.game.events), 1)

    def test_recipe_swap_preserves_arm_and_third_food(self):
        import numpy as np

        from env.layout import FLOOR, POT
        from env.physics import transform

        d = self.robot.d
        initial = d.qpos.copy()
        transform(d, (0, 1), 3)
        np.testing.assert_equal(d.qpos[:9], initial[:9])
        np.testing.assert_equal(d.qpos[23:30], initial[23:30])
        np.testing.assert_allclose(d.qpos[30:33], [*POT, FLOOR + 0.0002])
        self.assertLess(d.qpos[11], -0.5)
        self.assertLess(d.qpos[18], -0.5)
