"""The 49-component gravity result starts with a wrench, regardless of joint order."""
import unittest

from env.walk import joint_gravity


class GravityTest(unittest.TestCase):
    def test_root_and_arm_order(self):
        raw = [0., 0., 337.407, -0.01, 0.02, 0.] + list(range(43))
        joints = joint_gravity(raw, 43)
        order = (1, 4, 7, 11, 15, 19, 23)
        self.assertEqual([joints[i] for i in order], list(order))

    def test_reject_fixed_or_truncated_vectors(self):
        for width in (43, 48, 50):
            with self.assertRaises(ValueError):
                joint_gravity([0.] * width, 43)
