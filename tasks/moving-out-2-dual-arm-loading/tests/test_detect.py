"""Contact, pose and velocity checks, independent of the clock."""

import math
import unittest
from importlib.util import find_spec

from env.detect import Detector, steady, within
from env.layout import BAY, ITEMS


class DeliveryChecks(unittest.TestCase):
    def test_point_on_edge_fits_but_overhang_fails_on_every_side(self):
        left, right, near, far = BAY
        cx, cy = (left + right) / 2, (near + far) / 2
        self.assertTrue(within(cx, cy, 0.01, 0.01))
        for x, y in ((left, cy), (right, cy), (cx, near), (cx, far)):
            with self.subTest(edge=(x, y)):
                self.assertTrue(within(x, y, 0, 0))
                self.assertFalse(within(x, y, 0.0001, 0.0001))

    def test_still_airborne_or_still_held_is_insufficient(self):
        self.assertTrue(steady(True, False, 0, 0))
        self.assertFalse(steady(False, False, 0, 0))
        self.assertFalse(steady(True, True, 0, 0))

    def test_speed_limits_are_strict_and_independent(self):
        # Inputs are squared norms, the documented limits are speeds.
        self.assertTrue(steady(True, False, 0.00999**2, 0.09999**2))
        self.assertFalse(steady(True, False, 0.010**2, 0))
        self.assertFalse(steady(True, False, 0, 0.10**2))


@unittest.skipUnless(
    find_spec("mujoco") and find_spec("numpy"), "needs MuJoCo and NumPy"
)
class PhysicalDetector(unittest.TestCase):
    """An inline contact fixture needs no downloads or renderer."""

    @classmethod
    def setUpClass(cls):
        import mujoco as mj

        cls.cy = (BAY[2] + BAY[3]) / 2
        # A fixed pad can press a resting carton against the deck. A second
        # shape on the rail sticks out past its main box to test compound bounds.
        loads = []
        for i, item in enumerate(ITEMS):
            extra = (
                '<geom type="box" pos=".06 0 .03" size=".01 .01 .01"/>'
                if item == "bar"
                else ""
            )
            loads.append(f"""
                <body name="{item}" pos="{i * 0.2} -1 .2">
                  <freejoint name="{item}"/>
                  <geom type="box" size=".04 .02 .02"/>
                  {extra}
                </body>""")
        cls.model = mj.MjModel.from_xml_string(f"""
            <mujoco>
              <option cone="elliptic"/>
              <worldbody>
                <geom name="deck" type="box" pos="0 0 -.02" size="1 1 .02"/>
                <body name="Lfinger" pos="0 {cls.cy} .0595">
                  <geom type="box" size=".01 .01 .02"/>
                </body>
                {"".join(loads)}
              </worldbody>
            </mujoco>""")
        cls.sensor = Detector(cls.model)

    def sample(self, x, y, z=0.0199, yaw=0, item="L1", velocity=None):
        import mujoco as mj
        import numpy as np

        data = mj.MjData(self.model)
        data.joint(item).qpos[:] = x, y, z, math.cos(yaw / 2), 0, 0, math.sin(yaw / 2)
        mj.mj_forward(self.model, data)
        # The full scene has 18 arm/finger velocities before the five free bodies.
        if velocity is not None:
            data.joint(item).qvel[:] = velocity
        return self.sensor.sense(data, np.r_[np.zeros(18), data.qvel])

    def test_quarter_turn_moves_one_corner_outside(self):
        y = BAY[2] + 0.03
        straight = self.sample(0.1, y)
        turned = self.sample(0.1, y, yaw=math.pi / 2)
        self.assertIn("L1", straight[1])
        self.assertNotIn("L1", turned[0])
        self.assertNotIn("L1", turned[1])

    def test_every_shape_must_fit(self):
        self.assertIn("bar", self.sample(BAY[1] - 0.08, self.cy, item="bar")[0])
        self.assertNotIn("bar", self.sample(BAY[1] - 0.05, self.cy, item="bar")[0])

    def test_contact_blocks_delivery_even_on_the_deck(self):
        inside, eligible, deck, touch, _ = self.sample(0, self.cy)
        self.assertIn("L1", inside & deck & touch)
        self.assertNotIn("L1", eligible)
        self.assertIn("L1", self.sample(0.1, self.cy)[1])
        self.assertNotIn("L1", self.sample(0.1, self.cy, z=0.12)[1])

    def test_speed_uses_the_norm_across_axes_of_the_correct_item(self):
        for vel in ((0.008, 0.008, 0, 0, 0, 0), (0, 0, 0, 0.08, 0, 0.08)):
            with self.subTest(velocity=vel):
                self.assertNotIn("L1", self.sample(0.1, self.cy, velocity=vel)[1])
