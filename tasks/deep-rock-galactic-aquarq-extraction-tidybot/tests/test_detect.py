"""Pure-Python unit tests for all physical event detectors in env/detect.py."""

from __future__ import annotations

import math
import unittest

from env.detect import (
    FloorShoveMonitor,
    GlyphidVisionMonitor,
    Held,
    HopperDepositMonitor,
    LaunchButtonMonitor,
    PocketExtractMonitor,
    ThrowMonitor,
    has_line_of_sight,
    point_in_glyphid_danger,
    segment_hits_aabb,
)


class TestDetectors(unittest.TestCase):
    def test_held_debounce_and_hysteresis(self) -> None:
        h = Held(start_s=0.05, end_s=0.08)
        self.assertEqual([h.step(0.01, True) for _ in range(4)], [None] * 4)
        self.assertIsNone(h.step(0.01, False))
        self.assertEqual([h.step(0.01, True) for _ in range(5)], [None] * 4 + ["began"])
        # Brief drop (< 0.08 s) does not end hold
        self.assertEqual([h.step(0.01, False) for _ in range(5)], [None] * 5)
        self.assertIsNone(h.step(0.01, True))
        self.assertEqual([h.step(0.01, False) for _ in range(8)], [None] * 7 + ["ended"])

    def test_pocket_extract_monitor_fires_once_when_held_and_lifted(self) -> None:
        mon = PocketExtractMonitor(clear_z_m=0.20, hold_s=0.06)
        # Resting or unheld high does not extract
        for _ in range(10):
            self.assertFalse(mon.step(0.01, 0.05, True))
            self.assertFalse(mon.step(0.01, 0.28, False))
        # Held above 0.20 m for 0.06 s fires once
        hits = [mon.step(0.01, 0.26, True) for _ in range(10)]
        self.assertEqual(sum(hits), 1)
        self.assertTrue(mon.extracted)

    def test_hopper_deposit_monitor_requires_released_stationary_inside(self) -> None:
        aabb = (-0.50, -0.60, 0.50, -0.30)
        chutes = [("chute_0", -0.40, -0.45), ("chute_2", 0.0, -0.45), ("chute_4", 0.40, -0.45)]
        mon = HopperDepositMonitor(aabb, chutes, z_range=(0.10, 0.36), max_speed_mps=0.16, hold_s=0.15)
        # Moving too fast or still held does not deposit
        for _ in range(20):
            self.assertIsNone(mon.step(0.01, (0.01, -0.44, 0.16), 0.40, is_held=False))
            self.assertIsNone(mon.step(0.01, (0.01, -0.44, 0.16), 0.01, is_held=True))
            self.assertIsNone(mon.step(0.01, (0.01, -0.80, 0.16), 0.01, is_held=False))
        # Stationary released inside hopper for 0.15 s fires once with nearest chute
        results = [mon.step(0.01, (0.02, -0.44, 0.16), 0.02, is_held=False) for _ in range(20)]
        non_none = [r for r in results if r is not None]
        self.assertEqual(non_none, ["chute_2"])
        self.assertTrue(mon.deposited)

    def test_throw_monitor_distinguishes_gentle_drop_from_ballistic_hurl(self) -> None:
        gentle = ThrowMonitor(min_horiz_speed_mps=1.05, window_s=0.25)
        gentle.step(0.01, True, (0.2, 0.2, 0.0), 0.45)
        for _ in range(30):
            self.assertEqual(gentle.step(0.01, False, (0.25, 0.15, -0.5), 0.35), 0.0)
        self.assertFalse(gentle.fired)

        hurl = ThrowMonitor(min_horiz_speed_mps=1.05, window_s=0.25)
        hurl.step(0.01, True, (0.0, 1.5, 0.4), 0.55)
        v = hurl.step(0.01, False, (0.05, 1.44, 0.3), 0.54)
        self.assertGreater(v, 1.40)
        self.assertTrue(hurl.fired)
        # Fires at most once per crystal
        self.assertEqual(hurl.step(0.01, False, (0.05, 1.44, 0.3), 0.50), 0.0)

    def test_floor_shove_monitor_detects_long_ungrasped_floor_push(self) -> None:
        mon = FloorShoveMonitor(max_slide_m=0.55)
        # Carrying high in gripper never triggers shove
        for i in range(20):
            self.assertEqual(mon.step(0.01, (0.05 * i, 0.0), 0.45, 0.60, is_held=True, robot_touching=True), 0.0)
        # Pushing along floor (z=0.04) past 0.55 m triggers once
        mon2 = FloorShoveMonitor(max_slide_m=0.55)
        fired_val = 0.0
        for i in range(20):
            d = mon2.step(0.01, (0.04 * i, 0.0), 0.04, 0.45, is_held=False, robot_touching=True)
            if d > 0.0:
                fired_val = d
        self.assertGreaterEqual(fired_val, 0.55)
        self.assertTrue(mon2.fired)

    def test_glyphid_vision_cone_proximity_and_solid_pillar_occlusion(self) -> None:
        pillar = (0.8, -0.3, 1.4, 0.3)
        self.assertTrue(segment_hits_aabb((0.0, 0.0), (2.0, 0.0), pillar))
        self.assertFalse(has_line_of_sight((0.0, 0.0), (2.0, 0.0), [pillar]))
        self.assertTrue(has_line_of_sight((0.0, 0.0), (0.0, 2.0), [pillar]))

        # Unoccluded in forward cone -> danger
        danger, mode, _ = point_in_glyphid_danger((1.8, 0.2), (0.0, 0.0), 0.0, [])
        self.assertTrue(danger)
        self.assertEqual(mode, "vision_cone")

        # Same robot position occluded by solid basalt pillar -> safe
        danger_occ, mode_occ, _ = point_in_glyphid_danger((1.8, 0.2), (0.0, 0.0), 0.0, [pillar])
        self.assertFalse(danger_occ)
        self.assertEqual(mode_occ, "occluded")

        # Directly behind Glyphid at 1.6 m (> 1.15 m proximity) -> safe
        danger_back, mode_back, _ = point_in_glyphid_danger((-1.6, 0.0), (0.0, 0.0), 0.0, [])
        self.assertFalse(danger_back)
        self.assertEqual(mode_back, "clear")

        # Directly behind Glyphid at 0.85 m (<= 1.15 m proximity) -> danger
        danger_prox, mode_prox, _ = point_in_glyphid_danger((-0.85, 0.0), (0.0, 0.0), 0.0, [])
        self.assertTrue(danger_prox)
        self.assertEqual(mode_prox, "proximity")

        # Debounced vision monitor requires 0.06 s dwell
        vm = GlyphidVisionMonitor(cone_range_m=2.25, cone_half_angle_rad=math.radians(45.0), prox_radius_m=1.15, hold_s=0.06)
        hits = [vm.step(0.01, (1.5, 0.0), (0.0, 0.0), 0.0, [])[0] for _ in range(8)]
        self.assertEqual(sum(hits), 1)

    def test_launch_button_monitor_requires_depth_and_hold(self) -> None:
        mon = LaunchButtonMonitor(depth_thresh_m=0.022, hold_s=0.10)
        # Resting sag (0.005 m) never triggers
        for _ in range(50):
            self.assertFalse(mon.step(0.01, 0.005))
        # Physical press past 0.022 m for 0.10 s fires once
        hits = [mon.step(0.01, 0.028) for _ in range(15)]
        self.assertEqual(sum(hits), 1)


if __name__ == "__main__":
    unittest.main()
