import unittest
from importlib.util import find_spec

from env.layout import describe, inspect, layout


class Layouts(unittest.TestCase):
    def test_swapped_ports(self):
        for i in range(0, 100, 2):
            a, b = layout(i), layout(i + 1)
            self.assertEqual(a[1:], b[1:])
            self.assertEqual(a[0], -b[0])
            self.assertEqual(layout(i), a)
            self.assertFalse(describe(i)["problems"])
            self.assertFalse(describe(i + 1)["problems"])

    def test_bad_geometry(self):
        self.assertTrue(inspect(1, (0, 0), (0.281, 0))["problems"])
        self.assertTrue(inspect(0, (-0.28, 0), (0.281, 0))["problems"])

    @unittest.skipUnless(find_spec("mujoco"), "requires MuJoCo")
    def test_stationary(self):
        import numpy as np

        from env.trial import build

        a, b = build(0, record=False), build(0, record=False)
        self.assertEqual(a.start, b.start)
        a.wait(0.7)
        self.assertEqual(a.game.score, 0)
        np.testing.assert_allclose(a.d.qpos[18:], b.d.qpos[18:], atol=0.0005)
