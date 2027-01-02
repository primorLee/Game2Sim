import unittest
from math import radians

from env.detect import Dwell, angle, beyond_door, escaped, in_exit
from env.fixtures import PIVOT_Z, handle_at
from env.layout import build, near_rect, wall_segments


class Detectors(unittest.TestCase):
    def test_interrupted_dwell_is_not_additive(self):
        d = Dwell()
        values = [d.sample(b, 0.005) for b in [True] * 59 + [False] + [True] * 60]
        self.assertAlmostEqual(values[58], 0.295)
        self.assertEqual(values[59], 0)
        self.assertEqual(values[-1], 0.30)

    def test_handle_geometry_and_sign(self):
        for deg in [-45, -5, 0, 44.9, 45, 49]:
            p = (3.1, -0.1)
            self.assertAlmostEqual(
                angle((*p, PIVOT_Z), handle_at(p, radians(deg))), deg
            )

    def test_wheel_footprint_not_just_base_origin(self):
        self.assertTrue(near_rect(0.76, 0, [1, 2, 0, 1]))
        self.assertFalse(near_rect(0.76, -0.08, [1, 2, 0, 1]))

    def test_exit_requires_clearance(self):
        self.assertTrue(in_exit(1.2, 2.0, (1.0, 2.0)))
        self.assertFalse(in_exit(1.25, 2.0, (1.0, 2.0)))

    def test_clear_the_jamb(self):
        door = (5.08, 0.85, 1.5)
        self.assertFalse(beyond_door(5.2, 0.85, door))
        self.assertTrue(beyond_door(5.49, 0.85, door))
        self.assertFalse(beyond_door(5.49, -1.75, door))

    def test_boundary_and_partition(self):
        m = build(0)
        walls = list(wall_segments(m))
        self.assertFalse(escaped(*m["doors"]["gate_a"][:2], 0.0, walls))
        self.assertTrue(escaped(m["doors"]["gate_a"][0], 3.1, 0.0, walls))
        self.assertTrue(escaped(4, 1, -0.11, walls))
        self.assertTrue(escaped(-0.1, 1, 0.0, walls))

    def test_basin_requires_contact_free_fingers_load_and_rest(self):
        from env.detect import seated
        from env.fixtures import BASIN_Z
        from env.rules import Game

        state = {
            "pose": (1, 2, BASIN_Z, 1, 0, 0, 0),
            "velocity": (0,) * 6,
            "centre": (1, 2),
            "pads": (0,) * 4,
            "support": 3.4335,
            "numbers": Game().number,
        }
        self.assertTrue(seated(**state))
        for changed in [
            {"centre": (1.16, 2)},
            {"support": 0.0},
            {"support": 2.79},
            {"pose": (1, 2, BASIN_Z + 0.02, 1, 0, 0, 0)},
            {"pose": (1, 2, BASIN_Z, 0, 1, 0, 0)},
            {"velocity": (0, 0, 0.03, 0, 0, 0)},
            {"velocity": (0, 0, 0, 0, 0.31, 0)},
            *({"pads": [float(j == i) for j in range(4)]} for i in range(4)),
        ]:
            with self.subTest(changed=changed):
                self.assertFalse(seated(**{**state, **changed}))
