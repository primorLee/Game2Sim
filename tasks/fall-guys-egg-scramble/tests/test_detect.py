"""Unit tests for pure-Python physical motion-to-event detectors (`env/detect.py`)."""

import unittest

from env.detect import (
    BuzzerPressMonitor,
    FloorShoveMonitor,
    Held,
    NestEggMonitor,
    RivalBumpMonitor,
    ThrowMonitor,
    inside_box,
)


class TestDetectors(unittest.TestCase):
    def test_held_debounce_start_and_end(self):
        h = Held(start_s=0.04, end_s=0.06)
        self.assertIsNone(h.step(0.02, True))
        self.assertEqual(h.step(0.02, True), "began")
        self.assertTrue(h.on)
        # Brief 20 ms glitch does not drop grip
        self.assertIsNone(h.step(0.02, False))
        self.assertIsNone(h.step(0.02, True))
        self.assertTrue(h.on)
        # Sustained 60 ms false ends grip once
        self.assertEqual([h.step(0.02, False) for _ in range(3)], [None, None, "ended"])
        self.assertFalse(h.on)

    def test_nest_egg_monitor_settles_once_when_released_calm_inside(self):
        mon = NestEggMonitor((-4.48, -2.90, -1.52, 1.52), hold_s=0.10, max_speed_mps=0.22)
        # Outside nest never triggers
        self.assertFalse(any(mon.step(0.05, (-2.0, 0.0, 0.05), 0.0, False) for _ in range(6)))
        # Held inside nest never triggers
        self.assertFalse(any(mon.step(0.05, (-3.2, 0.0, 0.05), 0.0, True) for _ in range(6)))
        # Fast rolling inside nest never triggers
        self.assertFalse(any(mon.step(0.05, (-3.2, 0.0, 0.05), 0.8, False) for _ in range(6)))
        # Calm released inside nest triggers exactly once after hold_s
        self.assertFalse(mon.step(0.05, (-3.2, 0.0, 0.05), 0.02, False))
        self.assertTrue(mon.step(0.05, (-3.2, 0.0, 0.05), 0.02, False))
        self.assertFalse(mon.step(0.05, (-3.2, 0.0, 0.05), 0.02, False))

    def test_throw_monitor_flags_fast_release_outside_but_not_gentle_nest_deposit(self):
        tm = ThrowMonitor(min_horiz_speed_mps=0.90, deposit_zone_x_max=-2.62)
        # Gentle deposit inside Blue Nest deposit zone (x = -3.04) never flags
        tm.step(0.01, True, (-3.04, 0.0, 0.25), (0.0, 0.0, 0.0))
        self.assertEqual(tm.step(0.01, False, (-3.04, 0.0, 0.22), (-1.4, 0.0, -0.2)), 0.0)

        # Ballistic fling from x = -2.10 outside deposit perimeter flags once with exact speed
        tm2 = ThrowMonitor(min_horiz_speed_mps=0.90, deposit_zone_x_max=-2.62)
        tm2.step(0.01, True, (-2.10, 0.0, 0.72), (-1.2, 0.0, 0.5))
        spd = tm2.step(0.01, False, (-2.15, 0.0, 0.74), (-2.1, 0.0, 1.0))
        self.assertAlmostEqual(spd, 2.1, places=3)
        self.assertEqual(tm2.step(0.01, False, (-2.18, 0.0, 0.75), (-2.1, 0.0, 0.9)), 0.0)

        # Slow drop outside deposit perimeter never flags
        tm3 = ThrowMonitor(min_horiz_speed_mps=0.90, deposit_zone_x_max=-2.62)
        tm3.step(0.01, True, (-1.0, 0.0, 0.30), (0.0, 0.0, 0.0))
        self.assertEqual(tm3.step(0.01, False, (-1.0, 0.0, 0.28), (-0.25, 0.0, -0.5)), 0.0)

    def test_floor_shove_monitor_flags_ungrasped_slide_only(self):
        fm = FloorShoveMonitor(max_slide_m=0.50)
        fm.step(0.05, (0.0, 0.0), 0.01, 0.0, is_held=False, robot_touching=False)
        # Held movement resets counter
        for k in range(1, 8):
            self.assertEqual(fm.step(0.05, (-0.12 * k, 0.0), 0.30, 0.5, is_held=True, robot_touching=True), 0.0)
        # Ungrasped floor sliding while touched crosses 0.50 m and fires once
        fm.step(0.05, (0.0, 0.0), 0.01, 0.0, is_held=False, robot_touching=False)
        fired = [
            fm.step(0.05, (-0.15 * k, 0.0), 0.01, 0.40, is_held=False, robot_touching=True)
            for k in range(1, 8)
        ]
        positives = [d for d in fired if d > 0.0]
        self.assertEqual(len(positives), 1)
        self.assertGreaterEqual(positives[0], 0.50)

    def test_rival_bump_monitor_requires_carrying_and_respects_cooldown(self):
        bm = RivalBumpMonitor(cooldown_s=1.0, hold_s=0.02)
        # Empty-handed contact never fires
        self.assertFalse(bm.step(0.01, True, False))
        self.assertFalse(bm.step(0.01, True, False))
        # Carrying contact fires after 20 ms
        self.assertFalse(bm.step(0.01, True, True))
        self.assertTrue(bm.step(0.01, True, True))
        # Separate immediately, contact again inside cooldown -> suppressed
        for _ in range(10):
            self.assertFalse(bm.step(0.01, False, True))
        self.assertFalse(bm.step(0.01, True, True))
        self.assertFalse(bm.step(0.01, True, True))
        # Wait past cooldown -> fires again
        for _ in range(105):
            bm.step(0.01, False, True)
        self.assertFalse(bm.step(0.01, True, True))
        self.assertTrue(bm.step(0.01, True, True))

    def test_buzzer_press_monitor_requires_depth_and_hold(self):
        bz = BuzzerPressMonitor(min_depth_m=0.028, hold_s=0.06)
        self.assertEqual(bz.step(0.02, 0.010), 0.0)
        self.assertEqual(bz.step(0.02, 0.035), 0.0)
        self.assertEqual(bz.step(0.02, 0.035), 0.0)
        depth = bz.step(0.02, 0.036)
        self.assertAlmostEqual(depth, 0.036, places=4)
        self.assertTrue(bz.pressed)

    def test_inside_box(self):
        b = (-4.48, -2.90, -1.52, 1.52)
        self.assertTrue(inside_box((-3.5, 0.0), b))
        self.assertFalse(inside_box((-2.5, 0.0), b))
        self.assertFalse(inside_box((-3.5, 2.0), b))


if __name__ == "__main__":
    unittest.main()
