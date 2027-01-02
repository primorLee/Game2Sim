import unittest

from tests.dependencies import missing, requires_simulator

if not missing:
    import numpy as np
    from env.house import assemble, width_for
    from env.move import Move


@requires_simulator
class VariableDoorTest(unittest.TestCase):
    def test_seed_and_geometry(self):
        for seed, width in [(0, 3.16), (1, 1.5), (2, 1.0), (5, 2.2)]:
            self.assertEqual(width_for(seed), width)
            model = assemble(width=width)
            wall = model.geom("wall1")
            self.assertAlmostEqual(wall.pos[1] - wall.size[1], width / 2)
            self.assertAlmostEqual(model.geom("threshold").size[1], width / 2)

    def test_invalid_width(self):
        for width in (0.9, 4, float("nan")):
            with self.assertRaises(ValueError):
                Move(width=width)

    def test_tandem_load(self):
        env = Move(width=1.0)
        env.go({}, "READY", 0.45)
        env.job({0: (0, 1)})
        self.assertEqual(len(env.turns), 1)
        self.assertLess(env.turns[0][2], -0.999)
        self.assertEqual(env.passages[0][1:], ((0, 1), (0,)))
        self.assertGreater(env.min_clearance, 0.002)
        self.assertLess(env.err, 0.06)
        self.assertGreater(abs(env.d.body("table0").xquat[0]), 0.999)

    def test_narrow_door_rejects_side_by_side(self):
        env = Move(width=1.0)
        env.xy[:, :2] = [[-1.67, -1.169], [-1.67, 1.169]]
        with self.assertRaisesRegex(ValueError, "wall"):
            env.segment({0: (1.67, -1.169, np.pi / 2)}, "DIRECT")
