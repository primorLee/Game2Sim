import unittest
from importlib.util import find_spec

from env.layout import describe, inspect, layout


class LayoutTests(unittest.TestCase):
    def test_repeatable_layout(self):
        for seed in range(100):
            self.assertEqual(layout(seed), layout(seed))
            self.assertFalse(describe(seed)["problems"])

    def test_invalid_layouts_detected(self):
        points, plate = layout(0)
        points[0] = points[1]
        self.assertTrue(inspect(points, plate)["problems"])
        points, plate = layout(0)
        self.assertTrue(inspect(points, (2, 0))["problems"])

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
