"""Pure-stdlib unit tests for `env/layout.py` (Half-Life 2: Route Kanal)."""

from __future__ import annotations

import math
import unittest

from env.layout import (
    SEESAW_FULCRUM_Z,
    SEESAW_TRAY_X,
    SEESAW_UP_ANGLE,
    describe_layout,
    make_layout,
    manhack_open_time_remaining,
    manhack_target_y,
    seesaw_local_to_world,
    shortest_path_2d,
    static_obstacles,
)


class TestLayout(unittest.TestCase):
    def test_deterministic_layout_generation(self) -> None:
        a = make_layout(105)
        b = make_layout(105)
        self.assertEqual(a, b)
        c = make_layout(106)
        self.assertNotEqual(a["barrier"]["x"], c["barrier"]["x"])

    def test_mirror_coverage_both_signs(self) -> None:
        signs = {make_layout(s)["y_sign"] for s in range(32)}
        self.assertEqual(signs, {-1, 1})

    def test_audit_passes_dev_and_declared_seeds(self) -> None:
        for s in list(range(32)) + list(range(100, 116)):
            desc = describe_layout(s)
            self.assertEqual(desc["problems"], [], f"seed {s} had layout problems: {desc['problems']}")
            self.assertIn("win_route_m", desc)
            self.assertGreater(desc["win_route_m"], 25.0)

    def test_seesaw_local_to_world_kinematics(self) -> None:
        wx0, wy0, wz0 = seesaw_local_to_world((-3.0, 1.5), 0.0, (SEESAW_TRAY_X, 0.11, 0.02))
        self.assertAlmostEqual(wx0, -3.0 + SEESAW_TRAY_X, places=6)
        self.assertAlmostEqual(wy0, 1.61, places=6)
        self.assertAlmostEqual(wz0, SEESAW_FULCRUM_Z + 0.02, places=6)

        wx_u, wy_u, wz_u = seesaw_local_to_world((-3.0, 1.5), SEESAW_UP_ANGLE, (SEESAW_TRAY_X, 0.11, 0.02))
        self.assertAlmostEqual(wy_u, 1.61, places=6)
        self.assertGreater(wz_u, wz0 + 0.30)  # tilted UP elevates battery tray by >30 cm

    def test_manhack_patrol_timing_and_dock_window(self) -> None:
        lay = make_layout(100)
        yc = lay["manhack"]["y_center"]
        # Stationary on centerline before Combine barrier opens
        self.assertAlmostEqual(manhack_target_y(lay, 5.0, patrol_active=False), yc, places=6)
        self.assertEqual(manhack_open_time_remaining(lay, 5.0, patrol_active=False), 0.0)

        # During initial guard window, stays near centerline and unsafe
        self.assertEqual(manhack_open_time_remaining(lay, 1.0, patrol_active=True), 0.0)
        self.assertLess(abs(manhack_target_y(lay, 1.0, patrol_active=True) - yc), 0.20)

        # During docked green window, retracted >= 1.5 m from centerline with >2.0 s remaining
        t_open = lay["manhack"]["init_guard_s"] + lay["manhack"]["ramp_s"] + 0.2
        self.assertGreater(abs(manhack_target_y(lay, t_open, patrol_active=True) - yc), 1.50)
        self.assertGreater(manhack_open_time_remaining(lay, t_open, patrol_active=True), 2.0)

    def test_shortest_path_blocked_by_closed_barrier_and_open_when_retracted(self) -> None:
        lay = make_layout(100)
        start = tuple(lay["robot_start"]["pos"])
        dock_stand = tuple(lay["extraction_dock"]["stand"])
        obs_closed = static_obstacles(lay, include_closed_barrier=True, include_closed_bulkhead=True)
        obs_open = static_obstacles(lay, include_closed_barrier=False, include_closed_bulkhead=False)
        self.assertIsNone(shortest_path_2d(start, dock_stand, obs_closed))
        path = shortest_path_2d(start, dock_stand, obs_open)
        self.assertIsNotNone(path)
        self.assertGreaterEqual(len(path), 2)


if __name__ == "__main__":
    unittest.main()
