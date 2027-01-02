"""Independent checks against the joint frames of the pinned J2N7S300."""

import math
import unittest
from pathlib import Path
from unittest.mock import patch

from env.get_assets import bring, location
from env.layout import build
from env.robot import (
    ARM_SPEED,
    CLOSE,
    FINGER_SPEED,
    HAND_TO_GRIP,
    JOINTS,
    OPEN,
    aperture,
    fingers,
    posture,
)
from env.rules import BASINS, GEMS
from env.skills import Jaco

# Joint origins in parent coordinates and constant child rotations from
# localRot0 * inverse(localRot1). In the child frame the hinge is about Z.
TWIST = math.sqrt(3) / 2
FRAMES = (
    ((0, 0, 0.15675), 1, 0),
    ((0, 0.0016, -0.11875), 0, -1),
    ((0, -0.205, 0), 0, 1),
    ((0, 0, -0.205), 0, 1),
    ((0, 0.2073, -0.0114), 0, -1),
    ((0, -0.03703, -0.06414), -0.5, TWIST),
    ((0, -0.03703, -0.06414), -0.5, TWIST),
)


def world_point(q, point):
    x, y, z = point
    for ((dx, dy, dz), c, s), angle in reversed(list(zip(FRAMES, q[4:11]))):
        ca, sa = math.cos(angle), math.sin(angle)
        x, y = ca * x - sa * y, sa * x + ca * y
        x, y, z = dx - x, dy + c * y + s * z, dz + s * y - c * z
    return x, y, z + q[3] + 0.350


class JacoAssembly(unittest.TestCase):
    def test_vertical_inverse_reproduces_the_usd_chain(self):
        for z, reach in [
            (0.089, 0.552),
            (0.089, 0.6),
            (0.786, 0.5),
            (0.863, 0.59),
            (0.863, 0.552),
            (1.04, 0.552),
            (1.073, 0.552),
        ]:
            q = posture(0, 0, 0, z, reach=reach)
            self.assertLess(
                math.dist(world_point(q, HAND_TO_GRIP), (reach, 0, z)), 1e-7
            )
            origin = world_point(q, (0, 0, 0))
            for axis in range(3):
                unit = [int(axis == i) for i in range(3)]
                target = [a + b for a, b in zip(origin, unit)]
                self.assertLess(math.dist(world_point(q, unit), target), 1e-7)

    def test_three_coupled_proximal_and_distal_pairs(self):
        self.assertEqual(len(set(JOINTS)), 17)
        for i in range(3):
            self.assertEqual(JOINTS[11 + i], f"j2n7s300_joint_finger_{i + 1}")
            self.assertEqual(JOINTS[14 + i], f"j2n7s300_joint_finger_tip_{i + 1}")
        for gap in (0, CLOSE, 0.05, OPEN):
            q = posture(0, 0, 0, finger=gap)
            self.assertAlmostEqual(aperture(q), gap)
            self.assertEqual(q[11:], fingers(gap))
            self.assertTrue(all(0 < x < 1.51 for x in q[11:14]))
            self.assertTrue(all(0 < x < 2 for x in q[14:]))
        for a, b in zip(fingers(OPEN), fingers(CLOSE)):
            self.assertLess(a, b)
        for gap in (-0.01, 0.081, math.nan):
            with self.assertRaises(ValueError):
                fingers(gap)

    def test_sweeps_and_grasp_paths_respect_drive_limits(self):
        arm = Jaco(build(20), 0, lambda: arm.q)
        limits = (0.30,) + ARM_SPEED + (FINGER_SPEED,) * 6
        for trajectory in (arm.grasp(GEMS[0]), arm.deposit(BASINS[0]), arm.pull()):
            for cmd in trajectory:
                self.assertEqual(len(cmd.dq), len(JOINTS))
                self.assertTrue(
                    all(abs(v) <= cap for v, cap in zip(cmd.dq[3:], limits))
                )

    def test_encoder_brake_holds_then_resumes_without_obstacle_or_gate_state(self):
        error = 0.0

        def measured():
            q = list(arm.q)
            q[7] += error
            return q

        arm = Jaco(build(20), 0, measured)
        commands = arm.drive_to(1.24, -2.20)
        self.assertEqual(next(commands).action, "drive")
        held = arm.q
        for error in (0.008, 0.004):
            for _ in range(10):
                cmd = next(commands)
                self.assertEqual(cmd.action, "drive blocked")
                self.assertEqual(cmd.q, held)
                self.assertFalse(any(cmd.dq))
        error = 0.0001
        self.assertEqual(next(commands).action, "drive")
        self.assertNotEqual(held, arm.q)

    def test_external_asset_set_stays_together_and_read_only(self):
        main = Path("elsewhere") / "j2n7s300_instanceable.usd"
        with (
            patch.dict("os.environ", FW_JACO_USD=str(main)),
            patch("env.get_assets.load") as fetch,
        ):
            self.assertEqual(location(f"KinovaJaco2/{main.name}"), main)
            mesh = "KinovaJaco2/Props/instanceable_meshes.usd"
            self.assertEqual(
                location(mesh), main.parent / "Props/instanceable_meshes.usd"
            )
            with self.assertRaises(ValueError):
                bring("https://example.invalid", [(mesh, 1, "0" * 32, None)])
            fetch.assert_not_called()
