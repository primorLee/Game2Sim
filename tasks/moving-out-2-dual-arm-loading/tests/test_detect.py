"""Geometric and dynamic gates on an individual credit."""

import importlib.util
import unittest

from env.detect import steady, within
from env.layout import DECKS, GOAL, H

HAS_MJ = all(importlib.util.find_spec(m) for m in ("mujoco", "numpy"))


class TestGates(unittest.TestCase):
    def test_extents(self):
        for name, (_, y, w, h) in DECKS.items():
            self.assertTrue(within(name, 0, y, w / 2, h / 2))
            self.assertFalse(within(name, 0.0001, y, w / 2, h / 2))
            self.assertFalse(within(name, 0, y - 0.0001, w / 2, h / 2))

    def test_limits_are_strict(self):
        self.assertTrue(steady(True, False, 0.0, 0.0))
        for support, held, v, w in [
            (False, False, 0.0, 0.0),
            (True, True, 0.0, 0.0),
            (True, False, 0.01, 0.0),
            (True, False, 0.0, 0.1),
        ]:
            self.assertFalse(steady(support, held, v * v, w * w))


@unittest.skipUnless(HAS_MJ, "needs MuJoCo")
class TestDeck(unittest.TestCase):
    def setUp(self):
        import mujoco as mj

        from env.detect import Detector
        from env.layout import layout
        from env.scene import scene

        m = scene()
        self.sensor = Detector(m)
        self.d = mj.MjData(m)
        self.m = m
        self.d.qpos[24:].reshape(-1, 7)[:, :3] = layout(5400)[0]
        self.d.qpos[24:27] = [0, GOAL, H + 0.08995]

    def observe(self):
        import mujoco as mj

        mj.mj_forward(self.m, self.d)
        return self.sensor.sense(self.d, self.d.qvel)

    def test_free_flight_is_not_delivery(self):
        self.assertIn("cabinet", self.observe()[1])
        self.d.qpos[26] += 0.2
        inside, eligible, _, _ = self.observe()
        self.assertIn("cabinet", inside)
        self.assertNotIn("cabinet", eligible)

    def test_overhang_and_yaw(self):
        from math import cos, sin

        self.d.qpos[24] = 0.04
        self.assertNotIn("cabinet", self.observe()[0])
        self.d.qpos[24] = 0
        self.d.qpos[27:31] = [cos(0.25), 0, 0, sin(0.25)]
        self.assertNotIn("cabinet", self.observe()[0])

    def test_landing_lip_is_supported_but_outside_scoring_zone(self):
        from env.layout import LIP

        self.d.qpos[25] = LIP
        inside, eligible, _, _ = self.observe()
        self.assertTrue(self.sensor.cabinet_on_target)
        self.assertNotIn("cabinet", inside)
        self.assertNotIn("cabinet", eligible)
