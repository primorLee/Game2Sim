"""Pure-stdlib unit tests for ARK: Survival Ascended physical detectors."""

from __future__ import annotations

import unittest

from env.detect import (
    Coverage,
    FloorShoveMonitor,
    Held,
    Hits,
    ShelterSlotMonitor,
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
        self.assertEqual(peak, 0.0)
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

    def test_shelter_slot_monitor_requires_matching_kind_and_upright_rest(self):
        mon = ShelterSlotMonitor(expected_kind="wall_beam", hold_s=0.15)
        # Wrong kind (door_panel in wall_slot) never fires
        for _ in range(20):
            self.assertIsNone(
                mon.step(0.01, "door_panel_0", "door_panel", (0.0, 0.0), 0.0, 2.0, 0.01, is_held=False)
            )
        # Still held in gripper: never fires
        for _ in range(20):
            self.assertIsNone(
                mon.step(0.01, "beam_0", "wall_beam", (0.0, 0.0), 0.0, 2.0, 0.01, is_held=True)
            )
        # Tilted too far (> 18 deg): never fires
        for _ in range(20):
            self.assertIsNone(
                mon.step(0.01, "beam_0", "wall_beam", (0.0, 0.0), 0.0, 25.0, 0.01, is_held=False)
            )
        # Clean upright release inside slot: fires once after 0.15 s
        ev = None
        for _ in range(20):
            ev = mon.step(0.01, "beam_0", "wall_beam", (0.02, -0.01), 0.002, 1.5, 0.01, is_held=False)
            if ev is not None:
                break
        self.assertEqual(ev, "beam_0")
        # Only fires once per slot
        self.assertIsNone(
            mon.step(0.01, "beam_0", "wall_beam", (0.0, 0.0), 0.0, 0.0, 0.0, is_held=False)
        )

    def test_shelter_slot_monitor_rejects_out_of_slot_or_elevated_beam(self):
        mon = ShelterSlotMonitor(expected_kind="door_panel", hold_s=0.10)
        for _ in range(15):
            self.assertIsNone(
                mon.step(0.01, "door_panel_0", "door_panel", (0.35, 0.0), 0.0, 1.0, 0.01, is_held=False)
            )
            self.assertIsNone(
                mon.step(0.01, "door_panel_0", "door_panel", (0.0, 0.0), 0.18, 1.0, 0.01, is_held=False)
            )

    def test_floor_shove_monitor_triggers_on_long_ungrasped_sand_push(self):
        mon = FloorShoveMonitor(max_slide_m=0.65)
        x = 0.0
        fired = 0.0
        for _ in range(20):
            x += 0.05
            fired = mon.step(0.05, (x, 0.0), 0.0, 0.5, is_held=False, robot_touching=True)
            if fired > 0.0:
                break
        self.assertGreaterEqual(fired, 0.65)
        self.assertEqual(mon.step(0.05, (x + 0.5, 0.0), 0.0, 0.5, is_held=False, robot_touching=True), 0.0)

    def test_floor_shove_monitor_ignores_lifted_carried_beam(self):
        mon = FloorShoveMonitor(max_slide_m=0.65)
        for k in range(30):
            self.assertEqual(mon.step(0.05, (0.1 * k, 0.0), 0.35, 1.0, is_held=True, robot_touching=True), 0.0)

    def test_throw_monitor_detects_fast_horizontal_release(self):
        mon = ThrowMonitor(min_horiz_speed_mps=1.20)
        self.assertEqual(mon.step(0.01, True, (0.0, 0.0, 0.0)), 0.0)
        self.assertEqual(mon.step(0.01, False, (0.05, 0.02, -0.8)), 0.0)
        self.assertEqual(mon.step(0.01, True, (0.0, 0.0, 0.0)), 0.0)
        spd = mon.step(0.01, False, (1.6, 1.2, 0.4))
        self.assertAlmostEqual(spd, 2.0, places=2)

    def test_segment_hits_aabb_and_line_of_sight(self):
        ridge = ((1.2, -1.1), (1.7, 1.1))
        self.assertTrue(segment_hits_aabb_2d((-2.5, 0.0), (3.0, 0.0), ridge[0], ridge[1]))
        self.assertFalse(segment_hits_aabb_2d((-2.5, 2.2), (3.0, 2.2), ridge[0], ridge[1]))
        self.assertTrue(line_of_sight_blocked((-2.5, 0.0), (3.0, 0.0), [ridge]))
        self.assertFalse(line_of_sight_blocked((-2.5, 2.2), (3.0, 2.2), [ridge]))

    def test_seen_and_inside_helpers(self):
        self.assertTrue(seen((0.0, 0.0), (1.0, 0.0), (2.0, 0.2), reach=3.0, half_angle_deg=30.0))
        self.assertFalse(seen((0.0, 0.0), (1.0, 0.0), (2.0, 0.2), reach=3.0, half_angle_deg=30.0, blocked=True))
        self.assertFalse(seen((0.0, 0.0), (1.0, 0.0), (-2.0, 0.0), reach=3.0, half_angle_deg=30.0))
        self.assertTrue(inside((0.5, 0.5), (0.0, 0.0), (1.0, 1.0)))
        self.assertFalse(inside((1.5, 0.5), (0.0, 0.0), (1.0, 1.0)))


if __name__ == "__main__":
    unittest.main()
