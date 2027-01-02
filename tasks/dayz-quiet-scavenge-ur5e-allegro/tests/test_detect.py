"""Unit tests for env/detect.py — pure Python stdlib, no simulator required."""

from __future__ import annotations

import unittest

from env.detect import (
    FloorShoveMonitor,
    Held,
    StashPackMonitor,
    ThrowMonitor,
    UnpackedStashDropMonitor,
    line_of_sight_blocked,
    proximity_alert,
    seen,
    segment_hits_box2d,
)


class TestDetectors(unittest.TestCase):
    def test_held_debounce_begin_and_end(self):
        h = Held(start_s=0.10, end_s=0.05)
        self.assertIsNone(h.step(0.05, True))
        self.assertEqual(h.step(0.05, True), "began")
        self.assertTrue(h.on)
        self.assertIsNone(h.step(0.02, False))
        self.assertEqual(h.step(0.03, False), "ended")
        self.assertFalse(h.on)

    def test_seen_forward_cone_and_occlusion(self):
        self.assertTrue(seen((0.0, 0.0), (1.0, 0.0), (2.5, 0.5), reach=3.5, half_angle_deg=52.0))
        self.assertFalse(seen((0.0, 0.0), (1.0, 0.0), (4.0, 0.0), reach=3.5, half_angle_deg=52.0))
        self.assertFalse(seen((0.0, 0.0), (1.0, 0.0), (-1.5, 0.0), reach=3.5, half_angle_deg=52.0))
        self.assertFalse(seen((0.0, 0.0), (1.0, 0.0), (2.0, 0.0), reach=3.5, half_angle_deg=52.0, blocked=True))

    def test_proximity_alert_quiet_and_moving(self):
        self.assertTrue(proximity_alert((0.0, 0.0), (1.0, 0.0), 0.0, 1.65, 1.20, 0.25))
        self.assertFalse(proximity_alert((0.0, 0.0), (1.5, 0.0), 0.10, 1.65, 1.20, 0.25))
        self.assertTrue(proximity_alert((0.0, 0.0), (1.5, 0.0), 0.60, 1.65, 1.20, 0.25))
        self.assertFalse(proximity_alert((0.0, 0.0), (2.0, 0.0), 1.20, 1.65, 1.20, 0.25))

    def test_line_of_sight_blocked_by_fence(self):
        fence = [((-3.0, -2.2), (3.0, -2.0))]
        self.assertTrue(segment_hits_box2d((0.0, -0.5), (0.0, -3.2), fence[0][0], fence[0][1]))
        self.assertTrue(line_of_sight_blocked((0.0, -0.5), (0.0, -3.2), fence))
        self.assertFalse(line_of_sight_blocked((0.0, -0.5), (-4.5, -0.5), fence))

    def test_stash_pack_monitor_requires_upright_unheld_settled(self):
        m = StashPackMonitor(deck_z=0.26, hold_s=0.10, max_tilt_deg=22.0, max_speed_mps=0.08)
        # Held item does not pack
        self.assertFalse(m.step(0.10, True, 0.26, 2.0, 0.01, is_held=True))
        # Tilted item does not pack
        self.assertFalse(m.step(0.10, True, 0.26, 40.0, 0.01, is_held=False))
        # Ground level outside crate height does not pack
        self.assertFalse(m.step(0.10, True, 0.01, 1.0, 0.01, is_held=False))
        # Cleanly seated upright on deck packs once
        self.assertFalse(m.step(0.05, True, 0.265, 3.0, 0.02, is_held=False))
        self.assertTrue(m.step(0.05, True, 0.265, 3.0, 0.01, is_held=False))
        self.assertFalse(m.step(0.10, True, 0.265, 1.0, 0.0, is_held=False))

    def test_unpacked_stash_drop_monitor_fires_after_carry_and_loose_ground_drop(self):
        m = UnpackedStashDropMonitor(settle_s=0.10, max_speed_mps=0.15)
        # Never held -> never fires
        self.assertFalse(m.step(0.20, False, True, 0.01, 0.0))
        # Pick up -> release onto ground outside crate -> settles -> fires once
        self.assertFalse(m.step(0.05, True, False, 0.45, 0.2))
        self.assertFalse(m.step(0.05, False, True, 0.02, 0.02))
        self.assertTrue(m.step(0.06, False, True, 0.02, 0.01))
        self.assertFalse(m.step(0.10, False, True, 0.02, 0.0))

    def test_throw_monitor_flags_fast_release_and_ignores_gentle_drop_or_stun(self):
        m = ThrowMonitor(min_horiz_speed_mps=1.25, release_window_s=0.50)
        m.step(0.02, True, (0.0, 0.0, 0.0))
        self.assertEqual(m.step(0.02, False, (0.3, 0.2, -0.5)), 0.0)
        # Re-grasp and fling
        m.step(0.02, True, (0.0, 0.0, 0.0))
        spd = m.step(0.02, False, (1.5, 0.4, 0.2))
        self.assertGreater(spd, 1.25)
        # Stun drop ignored
        m2 = ThrowMonitor(min_horiz_speed_mps=1.25)
        m2.step(0.02, True, (0.0, 0.0, 0.0))
        self.assertEqual(m2.step(0.02, False, (1.8, 0.0, 0.0), stun_active=True), 0.0)

    def test_floor_shove_monitor_flags_unheld_ground_push(self):
        m = FloorShoveMonitor(max_slide_m=0.60, min_speed_mps=0.12)
        fired = 0.0
        for k in range(12):
            v = m.step(0.05, (0.08 * k, 0.0), 0.02, 0.40, is_held=False, robot_touching=True)
            if v > 0.0:
                fired = v
        self.assertGreaterEqual(fired, 0.60)

    def test_seen_exact_cone_angle_boundary_and_zero_distance(self):
        import math

        ang_in = math.radians(51.5)
        ang_out = math.radians(52.5)
        self.assertTrue(seen((0.0, 0.0), (1.0, 0.0), (2.0 * math.cos(ang_in), 2.0 * math.sin(ang_in)), 3.5, 52.0))
        self.assertFalse(seen((0.0, 0.0), (1.0, 0.0), (2.0 * math.cos(ang_out), 2.0 * math.sin(ang_out)), 3.5, 52.0))
        self.assertTrue(seen((1.0, 2.0), (1.0, 0.0), (1.0, 2.0), 3.5, 52.0))
        self.assertFalse(seen((0.0, 0.0), (0.0, 0.0), (1.0, 0.0), 3.5, 52.0))

    def test_unpacked_stash_drop_ignores_crate_interior_and_stun(self):
        m = UnpackedStashDropMonitor(settle_s=0.10, max_speed_mps=0.15)
        m.step(0.05, True, False, 0.45, 0.1)
        # Resting inside crate never fires loose drop
        self.assertFalse(m.step(0.20, False, False, 0.26, 0.0))
        # Resting on ground during Infected stun never fires loose drop
        self.assertFalse(m.step(0.20, False, True, 0.02, 0.0, stun_active=True))
        self.assertFalse(m.fired)


if __name__ == "__main__":
    unittest.main()
