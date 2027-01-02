"""Unit tests for pure-Python physical motion-to-event detectors in env/detect.py."""

import unittest

from env.detect import (
    ButtonSpringMonitor,
    DropperTrayMonitor,
    ExitDoorMonitor,
    FloorShoveMonitor,
    GateSlideMonitor,
    HazardBarMonitor,
    Held,
    LeverDetentMonitor,
    ThrowMonitor,
)


def _cube(name="cube_a", rel_xy=(0.0, 0.0), z=0.06, speed=0.0, held=False, touching_pad=True):
    return {
        "name": name,
        "rel_xy": rel_xy,
        "z": z,
        "speed": speed,
        "held": held,
        "touching_pad": touching_pad,
    }


class TestHeldDetector(unittest.TestCase):
    def test_held_debounce_began_and_ended(self):
        h = Held(start_s=0.20, end_s=0.10)
        self.assertIsNone(h.step(0.10, True))
        self.assertIsNone(h.step(0.05, False))  # glitch resets timer
        self.assertIsNone(h.step(0.10, True))
        self.assertEqual(h.step(0.10, True), "began")
        self.assertTrue(h.on)
        self.assertIsNone(h.step(0.05, False))
        self.assertEqual(h.step(0.05, False), "ended")
        self.assertFalse(h.on)


class TestButtonSpringMonitor(unittest.TestCase):
    def test_light_load_under_threshold_never_latches(self):
        mon = ButtonSpringMonitor(depression_threshold_m=0.018, press_hold_s=0.20)
        for _ in range(30):
            ev, cube = mon.step(0.05, 0.012, [_cube()], robot_touching_button=False)
            self.assertIsNone(ev)
            self.assertIsNone(cube)
        self.assertFalse(mon.pressed)

    def test_heavy_cube_presses_and_lifting_releases(self):
        mon = ButtonSpringMonitor(depression_threshold_m=0.018, press_hold_s=0.20, release_hold_s=0.15)
        events = []
        for _ in range(6):
            ev, cube = mon.step(0.05, 0.0247, [_cube("cube_a")], robot_touching_button=False)
            if ev:
                events.append((ev, cube))
        self.assertEqual(events, [("pressed", "cube_a")])
        self.assertTrue(mon.pressed)

        # Lifting cube off pad releases button after hold
        rel = []
        for _ in range(5):
            ev, cube = mon.step(0.05, 0.002, [_cube("cube_a", held=True, touching_pad=False)], robot_touching_button=False)
            if ev:
                rel.append((ev, cube))
        self.assertEqual(rel, [("released", "cube_a")])
        self.assertFalse(mon.pressed)

    def test_off_center_or_held_cube_does_not_latch(self):
        mon = ButtonSpringMonitor(depression_threshold_m=0.018, press_hold_s=0.15)
        for _ in range(10):
            ev1, _ = mon.step(0.05, 0.024, [_cube(rel_xy=(0.30, 0.0))], robot_touching_button=False)
            self.assertIsNone(ev1)
        for _ in range(10):
            ev2, _ = mon.step(0.05, 0.024, [_cube(held=True)], robot_touching_button=False)
            self.assertIsNone(ev2)

    def test_robot_arm_nudge_flags_prohibited_attempt(self):
        mon = ButtonSpringMonitor(depression_threshold_m=0.018, press_hold_s=0.20)
        got = None
        for _ in range(6):
            ev, _ = mon.step(0.05, 0.022, [], robot_touching_button=True)
            if ev:
                got = ev
        self.assertEqual(got, "arm_nudge")
        self.assertFalse(mon.pressed)


class TestMechanismMonitors(unittest.TestCase):
    def test_gate_slide_open_and_close_hysteresis(self):
        mon = GateSlideMonitor(open_threshold_m=0.72, closed_threshold_m=0.20, hold_s=0.10)
        self.assertIsNone(mon.step(0.05, 0.80, 0.40))  # only one leaf open
        self.assertIsNone(mon.step(0.05, 0.85, 0.85))
        self.assertEqual(mon.step(0.05, 0.88, 0.88), "opened")
        self.assertTrue(mon.is_open)
        self.assertIsNone(mon.step(0.05, 0.50, 0.50))  # mid-stroke stays open until <= 0.20
        self.assertIsNone(mon.step(0.05, 0.10, 0.10))
        self.assertEqual(mon.step(0.05, 0.05, 0.05), "closed")
        self.assertFalse(mon.is_open)

    def test_lever_detent_fires_once_past_45_deg(self):
        mon = LeverDetentMonitor(detent_rad=0.7854, hold_s=0.15)
        for _ in range(5):
            self.assertFalse(mon.step(0.05, 0.60))
        self.assertFalse(mon.step(0.05, 0.90))
        self.assertFalse(mon.step(0.05, 0.95))
        self.assertTrue(mon.step(0.05, 1.00))
        self.assertTrue(mon.latched)
        self.assertFalse(mon.step(0.05, 1.05))  # fires once

    def test_dropper_tray_monitor_requires_lever_and_settled_cube(self):
        mon = DropperTrayMonitor(hold_s=0.15)
        # Before lever latched, never triggers
        for _ in range(5):
            self.assertFalse(mon.step(0.05, False, (0.0, 0.0), 0.20, 0.01, False))
        # High speed falling through tray does not trigger
        for _ in range(5):
            self.assertFalse(mon.step(0.05, True, (0.0, 0.0), 0.21, 1.20, False))
        # Settled stationary on lower tray triggers once
        hits = [mon.step(0.05, True, (0.01, -0.01), 0.202, 0.02, False) for _ in range(6)]
        self.assertEqual(sum(hits), 1)

    def test_exit_door_monitor_requires_unlocked_and_both_leaves_open(self):
        mon = ExitDoorMonitor(open_threshold_m=0.55, hold_s=0.10)
        self.assertFalse(mon.step(0.10, False, 0.68, 0.68))
        self.assertFalse(mon.step(0.05, True, 0.65, 0.65))
        self.assertTrue(mon.step(0.05, True, 0.68, 0.68))
        self.assertFalse(mon.step(0.05, True, 0.70, 0.70))

    def test_hazard_bar_monitor_respects_enforced_flag(self):
        mon = HazardBarMonitor(hold_s=0.03)
        self.assertFalse(mon.step(0.05, True, enforced=False))
        self.assertTrue(mon.step(0.03, True, enforced=True))
        self.assertFalse(mon.step(0.05, True, enforced=True))

    def test_floor_shove_and_throw_monitors(self):
        shove = FloorShoveMonitor(max_slide_m=0.65)
        triggered = 0.0
        for i in range(12):
            d = shove.step(0.10, (i * 0.08, 0.0), 0.01, 0.40, is_held=False, robot_touching=True)
            if d > 0:
                triggered = d
        self.assertGreaterEqual(triggered, 0.65)

        throw = ThrowMonitor(min_horiz_speed_mps=1.15)
        self.assertEqual(throw.step(0.05, True, (0.0, 0.0, 0.0)), 0.0)
        spd = throw.step(0.05, False, (1.50, 0.20, 0.10))
        self.assertGreater(spd, 1.15)
        self.assertEqual(throw.step(0.05, False, (1.50, 0.20, 0.10)), 0.0)


if __name__ == "__main__":
    unittest.main()
