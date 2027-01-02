"""Pure-stdlib unit tests for `env/detect.py` (Half-Life 2: Route Kanal)."""

from __future__ import annotations

import unittest

from env.detect import (
    BatterySocketMonitor,
    ExtractionDockMonitor,
    FloorShoveMonitor,
    ForcefieldBypassMonitor,
    Held,
    LeverDetentMonitor,
    ManhackHazardMonitor,
    SeesawMonitor,
    SplitGateMonitor,
    ThrowMonitor,
)


class TestDetect(unittest.TestCase):
    def test_held_debounce(self) -> None:
        h = Held(start_s=0.10, end_s=0.05)
        self.assertIsNone(h.step(0.05, True))
        self.assertIsNone(h.step(0.02, False))  # glitch resets timer
        self.assertIsNone(h.step(0.05, True))
        self.assertEqual(h.step(0.05, True), "began")
        self.assertTrue(h.on)
        self.assertIsNone(h.step(0.02, False))
        self.assertEqual(h.step(0.03, False), "ended")
        self.assertFalse(h.on)

    def test_seesaw_monitor_tip_reset_and_arm_nudge(self) -> None:
        m = SeesawMonitor(tip_angle_rad=-0.08, reset_angle_rad=-0.22, required_blocks=3, tip_hold_s=0.25, reset_hold_s=0.20)
        # 2 blocks only -> never tips even if angle dips
        for _ in range(40):
            ev, _ = m.step(0.01, angle_rad=-0.02, blocks_in_cradle=2, robot_touching_seesaw=False)
            self.assertIsNone(ev)
        self.assertFalse(m.tipped)

        # Arm nudging down with 1 block -> flags arm_nudge
        nudged = False
        for _ in range(20):
            ev, _ = m.step(0.01, angle_rad=-0.01, blocks_in_cradle=1, robot_touching_seesaw=True)
            if ev == "arm_nudge":
                nudged = True
        self.assertTrue(nudged)
        self.assertFalse(m.tipped)

        # 3 blocks settled cleanly -> tips after 0.25 s
        tipped = False
        for _ in range(30):
            ev, cnt = m.step(0.01, angle_rad=0.0, blocks_in_cradle=3, robot_touching_seesaw=False)
            if ev == "tipped":
                tipped = True
                self.assertEqual(cnt, 3)
        self.assertTrue(tipped)
        self.assertTrue(m.tipped)

        # Removing a block & swinging UP -> resets
        reset = False
        for _ in range(25):
            ev, _ = m.step(0.01, angle_rad=-0.30, blocks_in_cradle=2, robot_touching_seesaw=False)
            if ev == "reset":
                reset = True
        self.assertTrue(reset)
        self.assertFalse(m.tipped)

    def test_battery_socket_upright_and_removal(self) -> None:
        m = BatterySocketMonitor(min_upright_cos=0.92, hold_s=0.20, release_s=0.15)
        tilted = [{"name": "battery_1", "rel_xy": (0.0, 0.0), "z": 0.19, "upright_cos": 0.70, "speed": 0.0, "held": False, "touching_socket": True}]
        for _ in range(25):
            self.assertEqual(m.step(0.01, tilted), (None, None))
        self.assertFalse(m.seated)

        held = [{"name": "battery_1", "rel_xy": (0.0, 0.0), "z": 0.19, "upright_cos": 0.99, "speed": 0.0, "held": True, "touching_socket": True}]
        for _ in range(25):
            self.assertEqual(m.step(0.01, held), (None, None))

        good = [{"name": "battery_1", "rel_xy": (0.01, -0.01), "z": 0.19, "upright_cos": 0.99, "speed": 0.01, "held": False, "touching_socket": True}]
        seated = None
        for _ in range(25):
            ev, bn = m.step(0.01, good)
            if ev == "seated":
                seated = bn
        self.assertEqual(seated, "battery_1")
        self.assertTrue(m.seated)

        removed = None
        for _ in range(20):
            ev, bn = m.step(0.01, [])
            if ev == "removed":
                removed = bn
        self.assertEqual(removed, "battery_1")
        self.assertFalse(m.seated)

    def test_split_gate_requires_both_leaves(self) -> None:
        m = SplitGateMonitor(open_threshold_m=0.72, closed_threshold_m=0.20, hold_s=0.10)
        for _ in range(15):
            self.assertIsNone(m.step(0.01, 0.80, 0.20))
        self.assertFalse(m.is_open)

        opened = False
        for _ in range(15):
            if m.step(0.01, 0.82, 0.81) == "opened":
                opened = True
        self.assertTrue(opened)
        self.assertTrue(m.is_open)

        closed = False
        for _ in range(15):
            if m.step(0.01, 0.10, 0.10) == "closed":
                closed = True
        self.assertTrue(closed)
        self.assertFalse(m.is_open)

    def test_lever_detent_latches_once(self) -> None:
        m = LeverDetentMonitor(detent_rad=0.7854, hold_s=0.15)
        for _ in range(20):
            self.assertFalse(m.step(0.01, 0.50))
        fires = sum(1 for _ in range(30) if m.step(0.01, 1.05))
        self.assertEqual(fires, 1)
        self.assertTrue(m.latched)

    def test_extraction_dock_monitor(self) -> None:
        m = ExtractionDockMonitor(hold_s=0.20)
        for _ in range(25):
            self.assertFalse(m.step(0.01, (0.0, 0.0), 0.06, 0.0, is_held=True, touching_dock=True))
        for _ in range(25):
            self.assertFalse(m.step(0.01, (0.0, 0.0), 0.06, 0.50, is_held=False, touching_dock=True))
        fires = sum(1 for _ in range(30) if m.step(0.01, (0.02, -0.02), 0.06, 0.01, is_held=False, touching_dock=True))
        self.assertEqual(fires, 1)
        self.assertTrue(m.extracted)

    def test_manhack_hazard_monitor(self) -> None:
        m_off = ManhackHazardMonitor(hold_s=0.03)
        for _ in range(10):
            self.assertFalse(m_off.step(0.01, True, enforced=False))

        m = ManhackHazardMonitor(hold_s=0.03)
        fires = sum(1 for _ in range(10) if m.step(0.01, True, enforced=True))
        self.assertEqual(fires, 1)
        self.assertTrue(m.struck)

    def test_forcefield_bypass_monitor(self) -> None:
        m = ForcefieldBypassMonitor(hold_s=0.06)
        for _ in range(10):
            self.assertFalse(m.step(0.01, forcefield_active=False, touching_or_probing_barrier=True))
        fires = sum(1 for _ in range(10) if m.step(0.01, forcefield_active=True, touching_or_probing_barrier=True))
        self.assertEqual(fires, 1)
        self.assertTrue(m.reported)

    def test_floor_shove_monitor(self) -> None:
        m = FloorShoveMonitor(max_slide_m=0.65)
        x = 0.0
        shoved = 0.0
        for _ in range(80):
            x += 0.012
            d = m.step(0.01, (x, 0.0), 0.01, 0.30, is_held=False, robot_touching=True)
            if d > 0.0:
                shoved = d
                break
        self.assertGreaterEqual(shoved, 0.65)
        self.assertTrue(m.triggered)

    def test_throw_monitor(self) -> None:
        m = ThrowMonitor(min_horiz_speed_mps=1.15)
        self.assertEqual(m.step(0.01, True, (0.0, 0.0, 0.0)), 0.0)
        # Gentle drop does not trigger
        for _ in range(25):
            self.assertEqual(m.step(0.01, False, (0.15, 0.05, -0.3)), 0.0)
        # Fast ballistic release triggers
        self.assertEqual(m.step(0.01, True, (0.0, 0.0, 0.0)), 0.0)
        spd = m.step(0.01, False, (1.40, 0.30, 0.20))
        self.assertGreaterEqual(spd, 1.15)


if __name__ == "__main__":
    unittest.main()
