"""Pure-stdlib unit tests for physical motion-to-event detectors."""

from __future__ import annotations

import unittest

from env.detect import (
    BayClearMonitor,
    BreakerPullMonitor,
    DeckShoveMonitor,
    Held,
    SocketSeatMonitor,
    ThrowMonitor,
    inside,
    line_of_sight_blocked,
    segment_hits_aabb_2d,
)


class TestDetectors(unittest.TestCase):
    def test_held_debounce_began_and_ended(self):
        h = Held(start_s=0.10, end_s=0.05)
        self.assertIsNone(h.step(0.05, True))
        self.assertEqual(h.step(0.05, True), "began")
        self.assertTrue(h.on)
        self.assertIsNone(h.step(0.02, False))
        self.assertEqual(h.step(0.04, False), "ended")
        self.assertFalse(h.on)

    def test_breaker_pull_monitor_triggers_and_rearms_after_trip_back(self):
        mon = BreakerPullMonitor(min_angle_rad=0.8727, reset_angle_rad=0.35, hold_s=0.10)
        self.assertFalse(mon.step(0.05, 0.95))
        self.assertTrue(mon.step(0.06, 0.95))
        # Holding above threshold does not double-fire
        self.assertFalse(mon.step(0.10, 1.10))
        # Mechanical interlock trips lever back to 0.05 rad -> re-arms monitor
        self.assertFalse(mon.step(0.05, 0.05))
        # Pulling again after completing prerequisites fires cleanly
        self.assertFalse(mon.step(0.05, 1.05))
        self.assertTrue(mon.step(0.06, 1.05))

    def test_socket_seat_monitor_respects_blocked_and_held_flags(self):
        mon = SocketSeatMonitor(hold_s=0.10, tol_x=0.12, tol_y=0.12, max_z=0.08, max_speed_mps=0.15)
        # Blocked by depleted cell -> never fires
        for _ in range(5):
            self.assertFalse(mon.step(0.05, (0.01, 0.01), 0.01, 0.01, is_held=False, blocked=True))
        # Still held by gripper -> never fires
        for _ in range(5):
            self.assertFalse(mon.step(0.05, (0.01, 0.01), 0.01, 0.01, is_held=True, blocked=False))
        # Released stationary inside cleared bay -> fires once after hold_s
        self.assertFalse(mon.step(0.05, (0.02, -0.02), 0.01, 0.02, is_held=False, blocked=False))
        self.assertTrue(mon.step(0.06, (0.02, -0.02), 0.01, 0.02, is_held=False, blocked=False))
        self.assertFalse(mon.step(0.06, (0.02, -0.02), 0.01, 0.02, is_held=False, blocked=False))

    def test_bay_clear_monitor_fires_once_when_depleted_cell_pulled_out(self):
        mon = BayClearMonitor(clear_radius_m=0.24, hold_s=0.08)
        self.assertFalse(mon.step(0.05, (0.02, 0.01), 0.02))
        self.assertFalse(mon.step(0.04, (0.02, 0.01), 0.28))
        self.assertTrue(mon.step(0.05, (0.02, 0.01), 0.30))
        self.assertFalse(mon.step(0.05, (0.50, 0.50), 0.30))

    def test_deck_shove_monitor_flags_ungrasped_sliding(self):
        mon = DeckShoveMonitor(max_slide_m=0.50)
        x = 0.0
        triggered = 0.0
        for _ in range(12):
            x += 0.06
            triggered = mon.step(0.05, (x, 0.0), 0.01, 0.25, is_held=False, robot_touching=True)
            if triggered > 0.0:
                break
        self.assertGreaterEqual(triggered, 0.50)
        # Held items never trigger shoving
        mon2 = DeckShoveMonitor(max_slide_m=0.50)
        for k in range(20):
            self.assertEqual(mon2.step(0.05, (k * 0.1, 0.0), 0.30, 0.80, is_held=True, robot_touching=True), 0.0)

    def test_throw_monitor_detects_fast_release_only(self):
        mon = ThrowMonitor(min_horiz_speed_mps=1.20)
        self.assertEqual(mon.step(0.02, is_held=True, velocity_xyz=(0.0, 0.0, 0.0)), 0.0)
        self.assertGreaterEqual(mon.step(0.02, is_held=False, velocity_xyz=(1.5, 0.2, 0.0)), 1.20)
        self.assertEqual(mon.step(0.02, is_held=False, velocity_xyz=(1.5, 0.2, 0.0)), 0.0)

        gentle = ThrowMonitor(min_horiz_speed_mps=1.20)
        gentle.step(0.02, is_held=True, velocity_xyz=(0.0, 0.0, 0.0))
        for _ in range(15):
            self.assertEqual(gentle.step(0.02, is_held=False, velocity_xyz=(0.25, 0.1, -0.3)), 0.0)

    def test_line_of_sight_and_aabb_helpers(self):
        box = ((1.0, -1.0), (1.6, 1.0))
        self.assertTrue(segment_hits_aabb_2d((-1.5, 0.0), (3.0, 0.0), box[0], box[1]))
        self.assertFalse(segment_hits_aabb_2d((-1.5, 2.0), (3.0, 2.0), box[0], box[1]))
        self.assertTrue(line_of_sight_blocked((-1.5, 0.0), (3.0, 0.0), [box]))
        self.assertFalse(line_of_sight_blocked((-1.5, 2.0), (3.0, 2.0), [box]))
        self.assertTrue(inside((0.5, 0.5), (0.0, 0.0), (1.0, 1.0)))
        self.assertFalse(inside((1.5, 0.5), (0.0, 0.0), (1.0, 1.0)))


if __name__ == "__main__":
    unittest.main()
