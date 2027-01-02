"""Geometry, joint limits, distal pads and drive budgets with the standard library."""

import math
import unittest

from env.allegro import (
    CLOSE,
    CONTACT,
    DIGITS,
    LINK_MASS,
    LOAD,
    OPEN,
    PAD_BEVEL,
    PAD_HALF,
    PADS,
    SLEEVES,
    STIFFNESS,
    flex,
)
from env.robot import (
    ARM_MOUNT,
    ARM_SPEED,
    ARM_TORQUE,
    HAND_TO_GRIP,
    JOINTS,
    PITCH,
    posture,
)


class ArmAndHand(unittest.TestCase):
    def test_independent_forward_check_at_working_heights(self):
        # Intersection of axes 6 and 7. The origin of link 6 itself is 60.7 mm off this plane.
        for height in (0.058, 0.786, 0.863, 1.095, 1.20):
            for radius in (0.552, 0.680):
                q = posture(0, 0, 0, height, reach=radius)
                upper, lower = q[5], q[5] - q[7]
                self.assertAlmostEqual(lower + q[9], math.pi / 2 + PITCH)
                x = 0.400 * (math.sin(upper) + math.sin(lower))
                z = (
                    ARM_MOUNT
                    + q[3]
                    + 0.340
                    + 0.400 * (math.cos(upper) + math.cos(lower))
                )
                dx, dy, dz = [
                    u + v
                    for u, v in zip((0.23246214, -0.008760, 0.020412), HAND_TO_GRIP)
                ]
                self.assertAlmostEqual(
                    x + dx * math.cos(PITCH) - dz * math.sin(PITCH), radius, places=6
                )
                self.assertAlmostEqual(
                    z - dx * math.sin(PITCH) - dz * math.cos(PITCH), height, places=6
                )
                self.assertAlmostEqual(dy, 0)
                self.assertEqual(q[11:], OPEN)

    def test_axis_order_and_travel(self):
        self.assertEqual(len(JOINTS), len(set(JOINTS)))
        self.assertEqual(JOINTS[4:11], tuple(f"iiwa7_joint_{i}" for i in range(1, 8)))
        self.assertEqual(DIGITS, ("index", "middle", "ring", "thumb"))
        limits = [(-32, 32), (-16, 99), (-16, 99), (-16, 99)] * 3 + [
            (16, 90),
            (-19, 66),
            (-16, 99),
            (-16, 101),
        ]
        for j, (digit, pad) in enumerate(zip(DIGITS, PADS)):
            self.assertEqual(pad, digit + "_link_3")
            self.assertEqual(len(SLEEVES[j][0]), 3)
            self.assertAlmostEqual(math.hypot(*SLEEVES[j][1]), 1, places=6)
            for k in range(4):
                i = 4 * j + k
                self.assertEqual(JOINTS[11 + i], f"{digit}_joint_{k}")
                self.assertNotEqual(OPEN[i], CLOSE[i])
                for shape in (OPEN, CONTACT, CLOSE):
                    self.assertTrue(
                        limits[i][0] < math.degrees(shape[i]) < limits[i][1]
                    )
                self.assertAlmostEqual((CLOSE[i] - CONTACT[i]) * STIFFNESS, LOAD[i])
                self.assertLess(abs(LOAD[i]), 0.70)

    def test_outer_fingers_reach_the_visible_octagonal_facet(self):
        span = 0.025 * math.tan(math.pi / 8)
        for j in (0, 2):
            inner = 0.0187 - PAD_HALF[j][1]
            self.assertGreater(span - inner - PAD_BEVEL, 0.0014)
            self.assertGreater(inner - PAD_HALF[1][1], 0.002)

    def test_flex_is_local_to_one_digit(self):
        for j in range(4):
            values = [0] * 4
            values[j] = 1
            for k, q in enumerate(flex(*values)):
                self.assertAlmostEqual(q, CLOSE[k] if k // 4 == j else OPEN[k])
            for invalid in (-0.001, 1.001, math.inf, math.nan):
                values[j] = invalid
                with self.assertRaises(ValueError):
                    flex(*values)

    def test_effective_limits_and_hand_mass(self):
        self.assertEqual(ARM_TORQUE, (176, 176, 110, 110, 110, 40, 40))
        self.assertEqual(
            [round(math.degrees(v)) for v in ARM_SPEED],
            [85, 85, 100, 75, 130, 135, 135],
        )
        self.assertEqual(len(LINK_MASS), 21)
        self.assertEqual(sum(row[0] for row in LINK_MASS.values()), 1080)
        for digit, mass in zip(DIGITS, (170, 170, 170, 190)):
            self.assertEqual(
                sum(
                    row[0]
                    for name, row in LINK_MASS.items()
                    if name.startswith(digit + "_")
                ),
                mass,
            )
