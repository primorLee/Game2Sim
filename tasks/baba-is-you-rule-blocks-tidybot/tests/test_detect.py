"""Pure-stdlib unit tests for physical detectors in `env/detect.py`."""

from __future__ import annotations

import unittest

from env.detect import (
    FlagPadMonitor,
    FloorShoveMonitor,
    Held,
    RuleSlotSpringMonitor,
    SkullHazardMonitor,
    SlidingDoorMonitor,
    ThrowMonitor,
)


class TestBabaChamberDetectors(unittest.TestCase):
    def test_held_debounce_rising_and_falling(self):
        h = Held(start_s=0.10, end_s=0.06)
        self.assertIsNone(h.step(0.05, True))
        self.assertFalse(h.on)
        self.assertIsNone(h.step(0.02, False))  # resets rising timer
        self.assertIsNone(h.step(0.05, True))
        self.assertEqual(h.step(0.05, True), "began")
        self.assertTrue(h.on)
        self.assertIsNone(h.step(0.03, False))
        self.assertEqual(h.step(0.03, False), "ended")
        self.assertFalse(h.on)

    def test_rule_slot_spring_press_and_rebound_release(self):
        mon = RuleSlotSpringMonitor(depression_threshold_m=0.018, press_hold_s=0.20, release_hold_s=0.15)
        blk = {"name": "block_open", "rel_xy": (0.02, -0.01), "z": 0.06, "speed": 0.02, "held": False, "touching_pad": True}

        # Sub-threshold depression (~14.9 mm like 1.20 kg Baba Token) never triggers
        for _ in range(30):
            self.assertEqual(mon.step(0.01, 0.0149, [blk]), (None, None))
        self.assertFalse(mon.pressed)

        # Heavy 2.00 kg Word Block (~25 mm) latches after 0.20 s
        fired = None
        for _ in range(25):
            ev = mon.step(0.01, 0.025, [blk])
            if ev[0] is not None:
                fired = ev
        self.assertEqual(fired, ("pressed", "block_open"))
        self.assertTrue(mon.pressed)
        self.assertEqual(mon.active_block, "block_open")

        # Stays latched while spring remains depressed even if gripper pinches block before lifting
        blk_held = dict(blk, held=True)
        for _ in range(20):
            self.assertEqual(mon.step(0.01, 0.025, [blk_held]), (None, None))
        self.assertTrue(mon.pressed)

        # Physically rebounding spring below 18 mm fires released after 0.15 s
        rel = None
        for _ in range(20):
            ev = mon.step(0.01, 0.002, [])
            if ev[0] is not None:
                rel = ev
        self.assertEqual(rel, ("released", "block_open"))
        self.assertFalse(mon.pressed)

    def test_rule_slot_rejects_held_block_and_flags_arm_nudge(self):
        mon = RuleSlotSpringMonitor(depression_threshold_m=0.018, press_hold_s=0.10, release_hold_s=0.10)
        blk_held = {"name": "block_win", "rel_xy": (0.0, 0.0), "z": 0.06, "speed": 0.0, "held": True, "touching_pad": True}
        for _ in range(20):
            self.assertEqual(mon.step(0.01, 0.026, [blk_held], robot_touching_slot=False), (None, None))
        self.assertFalse(mon.pressed)

        # Direct robot arm pushing slot down without seated block triggers arm_nudge
        nudge = None
        for _ in range(18):
            ev = mon.step(0.01, 0.024, [], robot_touching_slot=True)
            if ev[0] is not None:
                nudge = ev
        self.assertEqual(nudge, ("arm_nudge", None))
        self.assertFalse(mon.pressed)

    def test_rule_slot_initial_block_starts_pressed(self):
        mon = RuleSlotSpringMonitor(initial_block="block_stop", release_hold_s=0.15)
        self.assertTrue(mon.pressed)
        self.assertEqual(mon.active_block, "block_stop")
        rel = None
        for _ in range(20):
            ev = mon.step(0.01, 0.001, [])
            if ev[0] is not None:
                rel = ev
        self.assertEqual(rel, ("released", "block_stop"))

    def test_sliding_door_monitor_hysteresis(self):
        mon = SlidingDoorMonitor(open_threshold_m=0.72, closed_threshold_m=0.20, hold_s=0.10)
        self.assertFalse(mon.is_open)
        # Only one leaf open -> does not open
        for _ in range(15):
            self.assertIsNone(mon.step(0.01, 0.80, 0.10))
        opened = None
        for _ in range(12):
            ev = mon.step(0.01, 0.78, 0.76)
            if ev is not None:
                opened = ev
        self.assertEqual(opened, "opened")
        self.assertTrue(mon.is_open)
        # Intermediate 0.45 m stays open (hysteresis)
        for _ in range(15):
            self.assertIsNone(mon.step(0.01, 0.45, 0.45))
        closed = None
        for _ in range(12):
            ev = mon.step(0.01, 0.12, 0.15)
            if ev is not None:
                closed = ev
        self.assertEqual(closed, "closed")
        self.assertFalse(mon.is_open)

    def test_flag_pad_monitor_requires_released_stationary_centered_baba(self):
        mon = FlagPadMonitor(pad_radius_m=0.24, hold_s=0.20)
        # Held on pad does not trigger
        for _ in range(25):
            self.assertIsNone(mon.step(0.01, (0.01, 0.01), 0.05, 0.01, is_held=True, touching_pad=True))
        # Outside radius does not trigger
        for _ in range(25):
            self.assertIsNone(mon.step(0.01, (0.30, 0.0), 0.05, 0.01, is_held=False, touching_pad=True))
        # Cleanly seated stationary triggers once
        placed = None
        for _ in range(25):
            ev = mon.step(0.01, (0.03, -0.02), 0.05, 0.02, is_held=False, touching_pad=True)
            if ev is not None:
                placed = ev
        self.assertEqual(placed, "placed")
        self.assertTrue(mon.seated)

    def test_skull_hazard_monitor_on_and_off(self):
        mon_off = SkullHazardMonitor(hold_s=0.03)
        for _ in range(10):
            self.assertFalse(mon_off.step(0.01, True, enforced=False))
        self.assertFalse(mon_off.struck)

        mon_on = SkullHazardMonitor(hold_s=0.03)
        hits = [mon_on.step(0.01, True, enforced=True) for _ in range(6)]
        self.assertEqual(hits.count(True), 1)
        self.assertTrue(mon_on.struck)

    def test_floor_shove_monitor_triggers_only_on_ungrasped_floor_slide(self):
        mon = FloorShoveMonitor(max_slide_m=0.65)
        # Held carry along x does not trigger
        for i in range(20):
            self.assertEqual(mon.step(0.05, (i * 0.10, 0.0), 0.30, 0.50, is_held=True, robot_touching=True), 0.0)
        # Ungrasped floor push accumulates and fires once >= 0.65 m
        fired = 0.0
        for i in range(15):
            d = mon.step(0.05, (i * 0.10, 0.0), 0.005, 0.35, is_held=False, robot_touching=True)
            if d > 0.0:
                fired = d
        self.assertGreaterEqual(fired, 0.65)
        self.assertTrue(mon.triggered)

    def test_throw_monitor_detects_fast_ballistic_release(self):
        mon = ThrowMonitor(min_horiz_speed_mps=1.15)
        # Clean slow placement does not trigger
        self.assertEqual(mon.step(0.01, True, (0.0, 0.0, 0.0)), 0.0)
        for _ in range(25):
            self.assertEqual(mon.step(0.01, False, (0.10, 0.05, -0.05)), 0.0)
        # High-speed release triggers once
        self.assertEqual(mon.step(0.01, True, (1.8, 0.0, 0.0)), 0.0)
        spd = mon.step(0.01, False, (1.45, 0.30, 0.10))
        self.assertGreaterEqual(spd, 1.45)
        self.assertEqual(mon.step(0.01, False, (1.45, 0.30, 0.10)), 0.0)


if __name__ == "__main__":
    unittest.main()
