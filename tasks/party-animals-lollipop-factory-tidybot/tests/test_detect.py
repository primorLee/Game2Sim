"""Pure-stdlib unit tests for Party Animals: Lollipop Factory physical detectors."""

from __future__ import annotations

import unittest

from env.detect import (
    ChuteDepositMonitor,
    Coverage,
    FloorShoveMonitor,
    Held,
    Hits,
    Strikes,
    ThrowMonitor,
    inside,
    line_of_sight_blocked,
    seen,
    segment_hits_aabb_2d,
)


class TestDetectors(unittest.TestCase):
    def test_held_hysteresis(self):
        h = Held(start_s=0.10, end_s=0.05)
        self.assertIsNone(h.step(0.05, True))
        self.assertFalse(h.on)
        self.assertEqual(h.step(0.05, True), "began")
        self.assertTrue(h.on)
        self.assertIsNone(h.step(0.03, False))
        self.assertIsNone(h.step(0.02, True))
        self.assertTrue(h.on)
        self.assertEqual(h.step(0.05, False), "ended")
        self.assertFalse(h.on)

    def test_hits_ignores_free_fall_and_detects_impact(self):
        h = Hits(step_s=0.01, least=1.5, window_s=0.02)
        vy = 0.0
        for _ in range(10):
            vy -= 9.81 * 0.01
            self.assertEqual(h.step((0.0, 0.0, vy), False), 0.0)
        peak = 0.0
        for _ in range(5):
            peak = max(peak, h.step((0.0, 0.0, 0.0), True))
        self.assertEqual(peak, 0.0)  # vy only ~0.98 m/s < 1.5 m/s
        h.forget()
        h.step((0.0, 0.0, -3.0), False)
        p2 = max(h.step((0.0, 0.0, 0.0), True) for _ in range(4))
        self.assertGreater(p2, 2.5)

    def test_strikes_debounces_sustained_contact(self):
        s = Strikes(least_speed=1.0, apart_s=0.1)
        self.assertTrue(s.step(0.01, True, 1.5))
        self.assertFalse(s.step(0.01, True, 1.5))
        self.assertFalse(s.step(0.05, False, 0.0))
        self.assertFalse(s.step(0.01, True, 1.5))
        self.assertFalse(s.step(0.12, False, 0.0))
        self.assertTrue(s.step(0.01, True, 1.2))

    def test_coverage_accumulates_cells(self):
        c = Coverage(["a", "b"], need_s=0.1)
        self.assertEqual(c.step(0.05, ["a"]), [])
        self.assertEqual(c.step(0.05, ["a"]), ["a"])
        self.assertAlmostEqual(c.share(), 0.5)
        self.assertEqual(c.step(0.10, ["b"]), ["b"])
        self.assertAlmostEqual(c.share(), 1.0)

    def test_chute_deposit_open_pit_requires_hold_and_open_hatch(self):
        mon = ChuteDepositMonitor(hold_s=0.15)
        # While still held in hand: never triggers
        for _ in range(20):
            self.assertIsNone(mon.step(0.01, (0.0, 0.0), -0.20, 0.0, is_held=True, trapdoor_open=True))
        # Released inside open recessed pit: fires once after 0.15 s
        ev = None
        for _ in range(20):
            ev = mon.step(0.01, (0.10, 0.05), -0.22, 0.01, is_held=False, trapdoor_open=True)
            if ev is not None:
                break
        self.assertEqual(ev, "open_chute")
        # Fires only once per candy
        self.assertIsNone(mon.step(0.01, (0.10, 0.05), -0.22, 0.0, is_held=False, trapdoor_open=True))

    def test_chute_deposit_closed_lid_flags_closed_dump(self):
        mon = ChuteDepositMonitor(hold_s=0.15)
        ev = None
        for _ in range(20):
            ev = mon.step(0.01, (0.0, 0.0), 0.025, 0.01, is_held=False, trapdoor_open=False)
            if ev is not None:
                break
        self.assertEqual(ev, "closed_lid")
        self.assertIsNone(mon.step(0.01, (0.0, 0.0), 0.025, 0.0, is_held=False, trapdoor_open=False))

    def test_chute_deposit_ignores_candy_outside_chute_xy(self):
        mon = ChuteDepositMonitor(hold_s=0.10)
        for _ in range(20):
            self.assertIsNone(mon.step(0.01, (1.20, 0.0), -0.20, 0.0, is_held=False, trapdoor_open=True))

    def test_floor_shove_monitor_triggers_on_long_ungrasped_push(self):
        mon = FloorShoveMonitor(max_slide_m=0.65)
        x = 0.0
        fired = 0.0
        for _ in range(20):
            x += 0.05
            fired = mon.step(0.05, (x, 0.0), 0.0, 0.5, is_held=False, robot_touching=True)
            if fired > 0.0:
                break
        self.assertGreaterEqual(fired, 0.65)
        # Only fires once per candy
        self.assertEqual(mon.step(0.05, (x + 0.5, 0.0), 0.0, 0.5, is_held=False, robot_touching=True), 0.0)

    def test_floor_shove_monitor_ignores_lifted_carried_candy(self):
        mon = FloorShoveMonitor(max_slide_m=0.65)
        for k in range(30):
            self.assertEqual(mon.step(0.05, (0.1 * k, 0.0), 0.35, 1.0, is_held=True, robot_touching=True), 0.0)

    def test_throw_monitor_detects_fast_horizontal_release(self):
        mon = ThrowMonitor(min_horiz_speed_mps=1.20)
        self.assertEqual(mon.step(0.01, True, (0.0, 0.0, 0.0)), 0.0)
        # Gentle vertical drop does not trigger
        self.assertEqual(mon.step(0.01, False, (0.05, 0.02, -0.8)), 0.0)
        # Re-grasp and fling horizontally at 2.0 m/s
        self.assertEqual(mon.step(0.01, True, (0.0, 0.0, 0.0)), 0.0)
        spd = mon.step(0.01, False, (1.6, 1.2, 0.4))
        self.assertAlmostEqual(spd, 2.0, places=2)

    def test_segment_hits_aabb_and_line_of_sight(self):
        box = ((1.0, -1.0), (1.5, 1.0))
        self.assertTrue(segment_hits_aabb_2d((-1.0, 0.0), (3.0, 0.0), box[0], box[1]))
        self.assertFalse(segment_hits_aabb_2d((-1.0, 2.0), (3.0, 2.0), box[0], box[1]))
        self.assertTrue(line_of_sight_blocked((-2.0, 0.0), (2.8, 0.0), [box]))
        self.assertFalse(line_of_sight_blocked((-2.0, 2.0), (2.8, 2.0), [box]))

    def test_seen_and_inside_helpers(self):
        self.assertTrue(seen((0.0, 0.0), (1.0, 0.0), (2.0, 0.2), reach=3.0, half_angle_deg=30.0))
        self.assertFalse(seen((0.0, 0.0), (1.0, 0.0), (2.0, 0.2), reach=3.0, half_angle_deg=30.0, blocked=True))
        self.assertFalse(seen((0.0, 0.0), (1.0, 0.0), (-2.0, 0.0), reach=3.0, half_angle_deg=30.0))
        self.assertTrue(inside((0.5, 0.5), (0.0, 0.0), (1.0, 1.0)))
        self.assertFalse(inside((1.5, 0.5), (0.0, 0.0), (1.0, 1.0)))


if __name__ == "__main__":
    unittest.main()
