import unittest
from importlib.util import find_spec

from env.layout import describe, inspect, layout


class LayoutTests(unittest.TestCase):
    def test_paired_wiring(self):
        for i in range(0, 100, 2):
            left, b0 = layout(i)
            right, b1 = layout(i + 1)
            self.assertEqual(left, right)
            self.assertNotEqual(b0, b1)
            self.assertFalse(describe(i)["problems"])

    def test_invalid_layouts_detected(self):
        points, bus = layout(0)
        points[0] = points[1]
        self.assertIn("too little clearance", inspect(points, bus)["problems"])
        points[0] = (2, 0)
        self.assertIn("outside preflight annulus", inspect(points, bus)["problems"])

    @unittest.skipUnless(find_spec("mujoco"), "requires MuJoCo")
    def test_stationary_reset(self):
        import numpy as np

        from env.trial import build

        a, b = build(1, record=False), build(1, record=False)
        self.assertEqual(a.start, b.start)
        a.wait(1.5)
        np.testing.assert_allclose(a.d.qpos[9:-1], b.d.qpos[9:-1], atol=0.0005)
        self.assertEqual(a.game.score, 0)
        self.assertFalse(a.game.over)
