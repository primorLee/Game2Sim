import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco"), "requires MuJoCo")
class Measurements(unittest.TestCase):
    def setUp(self):
        from env.trial import build

        self.r = build(0, record=False)

    def sample(self, position):
        import mujoco as mj

        self.r.d.joint("tool_pose").qpos[:3] = position
        mj.mj_forward(self.r.m, self.r.d)
        return self.r.detector.sample(self.r.d)

    def test_real_tray_contact_and_duration(self):
        self.r.d.qpos[[0, 10]] = 3.0
        pos = (self.r.tray[0], self.r.tray[1] - 3.0, 0.00399)
        for _ in range(19):
            self.assertFalse(self.sample(pos)["rest"])
        self.assertTrue(self.sample(pos)["rest"])
        self.assertFalse(
            self.sample((self.r.tray[0], self.r.tray[1] - 3, 0.005))["rest"]
        )

    def test_aisle_visibility(self):
        x, y = self.r.tray
        self.sample((x, y - 3, 0.004))
        self.assertTrue(self.r.detector.concealed(self.r.d))
        self.sample((x, y - 3, 0.09))
        self.assertFalse(self.r.detector.concealed(self.r.d))
        self.sample((x, y - 3.22, 0.004))
        self.assertFalse(self.r.detector.concealed(self.r.d))

    def test_ports_follow_layout(self):
        from env.layout import LANE

        y = self.r.sign * LANE
        self.assertEqual(self.sample((0, y, 0.1))["opening"], "vent")
        self.assertEqual(self.sample((0, -y, 0.1))["opening"], "scanner")
        self.assertEqual(self.sample((0, y, 0.29))["opening"], "outside")
        self.assertIsNone(self.sample((-0.18, y, 0.1))["opening"])

    def test_sill_cannot_fake_shared_grasp(self):
        from env.layout import LANE

        for _ in range(15):
            sample = self.sample((0, self.r.sign * LANE, 0.05199))
        self.assertTrue(sample["unattended"])
        self.assertFalse(sample["shared"])

    def test_bin_clearance(self):
        for distance, valid in ((0.189, False), (0.191, True)):
            self.r.d.joint("slide").qpos[0] = distance
            self.assertEqual(self.r.detector.sample(self.r.d)["clear"], valid)

    def test_opening_needs_handle_contact(self):
        self.r.d.joint("shutter").qpos[0] = 0.255
        for _ in range(8):
            self.assertFalse(self.r.detector.sample(self.r.d)["opened"])

    def test_object_loss(self):
        self.assertTrue(self.sample((-0.90, 0.02, -0.06))["lost"])
