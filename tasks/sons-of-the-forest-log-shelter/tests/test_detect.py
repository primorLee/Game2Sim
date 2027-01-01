"""Pure-stdlib unit tests for Sons of the Forest: Log Shelter physical detectors."""

from __future__ import annotations

import math
import unittest

from env.detect import (
    BaySeatMonitor,
    FloorShoveMonitor,
    GateUnlatchedMonitor,
    Held,
    HingeThresholdMonitor,
    ThrowMonitor,
    inside,
    line_of_sight_blocked,
    segment_hits_aabb_2d,
)


class TestDetectors(unittest.TestCase):
    def test_held_debounce(self):
        h = Held(start_s=0.10, end_s=0.06)
        self.assertIsNone(h.step(0.05, True))
        self.assertEqual(h.step(0.05, True), "began")
        self.assertTrue(h.on)
        self.assertIsNone(h.step(0.03, False))
        self.assertEqual(h.step(0.03, False), "ended")
        self.assertFalse(h.on)

    def test_hinge_threshold_monitor_fires_once_past_angle(self):
        mon = HingeThresholdMonitor(min_angle_rad=math.radians(65.0), hold_s=0.10)
        for _ in range(10):
            self.assertFalse(mon.step(0.02, math.radians(50.0)))
        fired = [mon.step(0.02, math.radians(72.0)) for _ in range(12)]
        self.assertEqual(sum(fired), 1)
        self.assertTrue(mon.triggered)

    def test_bay_seat_monitor_requires_released_stationary_inside_bay(self):
        mon = BaySeatMonitor(hold_s=0.10)
        # Held inside bay does not fire
        for _ in range(10):
            self.assertFalse(mon.step(0.02, (0.01, 0.01), 0.01, 0.02, is_held=True))
        # Moving fast inside bay does not fire
        for _ in range(10):
            self.assertFalse(mon.step(0.02, (0.01, 0.01), 0.01, 0.50, is_held=False))
        # Outside bay X tolerance does not fire
        for _ in range(10):
            self.assertFalse(mon.step(0.02, (0.30, 0.01), 0.01, 0.01, is_held=False))
        # Clean stationary settlement fires once
        fired = [mon.step(0.02, (0.02, -0.02), 0.005, 0.02, is_held=False) for _ in range(10)]
        self.assertEqual(sum(fired), 1)

    def test_gate_unlatched_monitor_ignores_moving_robot_until_grace_expires(self):
        mon = GateUnlatchedMonitor(grace_s=0.20, max_unlatched_s=5.0)
        # Not all logs seated -> never fires
        for _ in range(20):
            self.assertFalse(mon.step(0.05, all_logs_seated=False, gate_latched=False, robot_speed_mps=0.0))
        # Driving toward gate after 5th log -> does not fire while moving
        for _ in range(10):
            self.assertFalse(mon.step(0.05, all_logs_seated=True, gate_latched=False, robot_speed_mps=0.80))
        # Actively swinging arm while base stationary -> does not fire
        for _ in range(10):
            self.assertFalse(
                mon.step(0.05, all_logs_seated=True, gate_latched=False, robot_speed_mps=0.0, arm_speed_rps=0.45)
            )
        # Stops idle (both base and arm) without latching gate -> fires once after grace_s
        fired = [
            mon.step(0.05, all_logs_seated=True, gate_latched=False, robot_speed_mps=0.01, arm_speed_rps=0.01)
            for _ in range(8)
        ]
        self.assertEqual(sum(fired), 1)

    def test_gate_unlatched_monitor_never_fires_once_latched(self):
        mon = GateUnlatchedMonitor(grace_s=0.10, max_unlatched_s=0.50)
        for _ in range(20):
            self.assertFalse(mon.step(0.05, all_logs_seated=True, gate_latched=True, robot_speed_mps=0.0))

    def test_floor_shove_monitor(self):
        mon = FloorShoveMonitor(max_slide_m=0.50)
        # Carrying above floor never triggers
        for k in range(10):
            self.assertEqual(mon.step(0.05, (k * 0.1, 0.0), 0.25, 0.8, is_held=True, robot_touching=True), 0.0)
        # Pushing ungrasped on forest floor accumulates distance and fires once
        hits = []
        for k in range(12):
            hits.append(mon.step(0.05, (k * 0.10, 0.0), 0.01, 0.4, is_held=False, robot_touching=True))
        self.assertEqual(sum(1 for h in hits if h > 0.0), 1)

    def test_throw_monitor(self):
        mon = ThrowMonitor(min_horiz_speed_mps=1.20)
        self.assertEqual(mon.step(0.01, True, (0.0, 0.0, 0.0)), 0.0)
        # Gentle drop does not trigger
        self.assertEqual(mon.step(0.01, False, (0.15, 0.05, -0.3)), 0.0)
        # Ballistic fling triggers once
        self.assertEqual(mon.step(0.01, True, (0.0, 0.0, 0.0)), 0.0)
        spd = mon.step(0.01, False, (1.6, 0.4, 0.2))
        self.assertGreater(spd, 1.20)
        self.assertEqual(mon.step(0.01, False, (1.6, 0.4, 0.1)), 0.0)

    def test_line_of_sight_occlusion_and_inside(self):
        ridge = [((1.2, -1.0), (1.8, 1.0))]
        self.assertTrue(segment_hits_aabb_2d((-2.5, 0.0), (3.0, 0.0), ridge[0][0], ridge[0][1]))
        self.assertTrue(line_of_sight_blocked((-2.5, 0.0), (3.0, 0.0), ridge))
        self.assertFalse(line_of_sight_blocked((-2.5, 0.0), (0.0, 0.0), ridge))
        self.assertTrue(inside((0.5, 0.5), (0.0, 0.0), (1.0, 1.0)))
        self.assertFalse(inside((1.5, 0.5), (0.0, 0.0), (1.0, 1.0)))


if __name__ == "__main__":
    unittest.main()
