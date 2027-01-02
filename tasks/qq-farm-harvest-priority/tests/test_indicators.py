"""Check the five lights on each bed through harvest, delivery and reset."""

import unittest
from importlib.util import find_spec
from types import SimpleNamespace


@unittest.skipUnless(find_spec("mujoco"), "scene module requires MuJoCo")
class PlotSignals(unittest.TestCase):
    def test_visit_and_reset(self):
        from env.plots import indicate

        lamps = {
            f"yield{i}_{j}": SimpleNamespace(rgba=[0] * 4)
            for i in range(5)
            for j in range(5)
        }
        model = SimpleNamespace(geom=lamps.__getitem__)

        def rgb(i, j):
            return tuple(lamps[f"yield{i}_{j}"].rgba[:3])

        indicate(model, [4, 4, 5, 5, 4], {0, 2, 3}, {0, 2})
        self.assertEqual(rgb(0, 3), rgb(2, 4))
        self.assertEqual(rgb(0, 4), rgb(1, 4))
        self.assertEqual(len({rgb(0, 4), rgb(1, 0), rgb(2, 4), rgb(3, 4)}), 4)
        ripe = rgb(1, 0)
        indicate(model, [5] * 5, set(), set())
        self.assertTrue(all(rgb(i, j) == ripe for i in range(5) for j in range(5)))
