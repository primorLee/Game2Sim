"""Pure-stdlib unit tests for physical detectors in env/detect.py."""

import math
import unittest

from env.detect import (
    FloorShoveMonitor,
    Held,
    OrbLeverMonitor,
    PedestalSocketMonitor,
    ShutterSlideMonitor,
    ShutterTamperMonitor,
    ThermalPulseMonitor,
    ThrowMonitor,
    VesselSocketMonitor,
    WarpCoreExtractionMonitor,
    WarpCoreFragilityMonitor,
)


class TestAshTwinDetectors(unittest.TestCase):
    def test_held_debounce_began_and_ended(self):
        h = Held(start_s=0.10, end_s=0.06)
        self.assertIsNone(h.step(0.05, True))
        self.assertIsNone(h.step(0.04, False))  # glitch resets timer
        self.assertIsNone(h.step(0.06, True))
        self.assertEqual(h.step(0.05, True), "began")
        self.assertTrue(h.on)
        self.assertIsNone(h.step(0.03, False))
        self.assertEqual(h.step(0.04, False), "ended")
        self.assertFalse(h.on)

    def test_pedestal_socket_monitor_distinguishes_heavy_stone_vs_arm_nudge(self):
        mon = PedestalSocketMonitor(depression_threshold_m=0.018, press_hold_s=0.20, release_hold_s=0.15)
        stone = {
            "name": "stone_a",
            "rel_xy": (0.01, -0.02),
            "z": 0.08,
            "speed": 0.01,
            "held": False,
            "touching_pad": True,
        }
        ev = None
        for _ in range(22):
            ev, who = mon.step(0.01, depression_m=0.024, stone_candidates=[stone], robot_touching_socket=False)
            if ev:
                break
        self.assertEqual(ev, "seated")
        self.assertEqual(who, "stone_a")
        self.assertTrue(mon.seated)

        # Lifting stone releases socket
        ev_rem = None
        for _ in range(18):
            ev_rem, who_rem = mon.step(0.01, depression_m=0.002, stone_candidates=[], robot_touching_socket=False)
            if ev_rem:
                break
        self.assertEqual(ev_rem, "removed")
        self.assertEqual(who_rem, "stone_a")

        # Robot pressing socket directly without stone triggers arm_nudge
        ev_nudge = None
        for _ in range(15):
            ev_nudge, _ = mon.step(0.01, depression_m=0.022, stone_candidates=[], robot_touching_socket=True)
            if ev_nudge:
                break
        self.assertEqual(ev_nudge, "arm_nudge")

    def test_pedestal_socket_monitor_rejects_light_depression_or_held_stone(self):
        mon = PedestalSocketMonitor(depression_threshold_m=0.018, press_hold_s=0.10)
        stone_light = {
            "name": "stone_a",
            "rel_xy": (0.0, 0.0),
            "z": 0.08,
            "speed": 0.0,
            "held": False,
            "touching_pad": True,
        }
        for _ in range(30):
            ev, _ = mon.step(0.01, depression_m=0.010, stone_candidates=[stone_light], robot_touching_socket=False)
            self.assertIsNone(ev)
        stone_held = dict(stone_light, held=True)
        for _ in range(30):
            ev, _ = mon.step(0.01, depression_m=0.024, stone_candidates=[stone_held], robot_touching_socket=False)
            self.assertIsNone(ev)

    def test_orb_lever_monitor_requires_detent_and_hold(self):
        mon = OrbLeverMonitor(detent_rad=math.radians(45.0), hold_s=0.15)
        for _ in range(25):
            self.assertFalse(mon.step(0.01, math.radians(40.0)))
        fired = False
        for _ in range(20):
            if mon.step(0.01, math.radians(52.0)):
                fired = True
                break
        self.assertTrue(fired)
        self.assertTrue(mon.past_detent)

    def test_shutter_slide_and_tamper_monitors(self):
        slide = ShutterSlideMonitor(open_threshold_m=0.22, hold_s=0.10)
        for _ in range(15):
            self.assertFalse(slide.step(0.01, unlocked=False, north_slide_m=0.25, south_slide_m=0.25))
        opened = False
        for _ in range(15):
            if slide.step(0.01, unlocked=True, north_slide_m=0.24, south_slide_m=0.24):
                opened = True
                break
        self.assertTrue(opened)

        tamper = ShutterTamperMonitor(hold_s=0.08)
        hit = False
        for _ in range(12):
            if tamper.step(0.01, shutter_open=False, robot_touching_shutter=True):
                hit = True
                break
        self.assertTrue(hit)

    def test_warp_core_extraction_monitor(self):
        mon = WarpCoreExtractionMonitor(extract_dist_m=0.32, hold_s=0.10)
        for _ in range(15):
            self.assertFalse(mon.step(0.01, shutter_open=False, is_held=True, rel_xy=(0.40, 0.0), z_m=0.45))
        extracted = False
        for _ in range(15):
            if mon.step(0.01, shutter_open=True, is_held=True, rel_xy=(0.35, 0.0), z_m=0.42):
                extracted = True
                break
        self.assertTrue(extracted)

    def test_warp_core_fragility_impact_shock_and_topple(self):
        # Gentle landing survives cleanly
        m_ok = WarpCoreFragilityMonitor(impact_limit_mps=1.35, tilt_limit_deg=58.0)
        m_ok.step(0.01, (0.0, 0.0, -0.30), up_z=0.99, is_held=False, touching_surface=False)
        shat, _, _ = m_ok.step(0.01, (0.0, 0.0, 0.0), up_z=0.99, is_held=False, touching_surface=True)
        self.assertFalse(shat)

        # Hard impact shatters immediately
        m_imp = WarpCoreFragilityMonitor(impact_limit_mps=1.35, tilt_limit_deg=58.0)
        m_imp.step(0.01, (0.0, 0.0, -1.85), up_z=0.99, is_held=False, touching_surface=False)
        shat, cause, metric = m_imp.step(0.01, (0.0, 0.0, 0.05), up_z=0.99, is_held=False, touching_surface=True)
        self.assertTrue(shat)
        self.assertEqual(cause, "impact_shock")
        self.assertGreaterEqual(metric, 1.35)

        # Released toppled core shatters after 0.15 s hold
        m_top = WarpCoreFragilityMonitor(impact_limit_mps=1.35, tilt_limit_deg=58.0, topple_hold_s=0.15)
        shat_top = False
        cause_top = ""
        for _ in range(20):
            s, c, _ = m_top.step(0.01, (0.0, 0.0, 0.0), up_z=0.25, is_held=False, touching_surface=True)
            if s:
                shat_top = True
                cause_top = c
                break
        self.assertTrue(shat_top)
        self.assertEqual(cause_top, "dropped_toppled")

    def test_vessel_socket_monitor_requires_upright_stationary_inside_well(self):
        mon = VesselSocketMonitor(max_radial_m=0.085, z_min_m=0.13, z_max_m=0.22, min_up_z=0.94, hold_s=0.25)
        # Tilted core rejected
        for _ in range(30):
            self.assertFalse(
                mon.step(0.01, True, (0.01, 0.01), 0.165, up_z=0.80, speed_mps=0.01, is_held=False, touching_socket=True)
            )
        # Upright stationary core inside well seats cleanly
        seated = False
        for _ in range(30):
            if mon.step(0.01, True, (0.02, -0.01), 0.165, up_z=0.995, speed_mps=0.01, is_held=False, touching_socket=True):
                seated = True
                break
        self.assertTrue(seated)

    def test_thermal_pulse_monitor_enforced_vs_off(self):
        m_off = ThermalPulseMonitor(hold_s=0.03)
        for _ in range(10):
            self.assertFalse(m_off.step(0.01, touching_pulse=True, enforced=False))

        m_on = ThermalPulseMonitor(hold_s=0.03)
        hit = False
        for _ in range(6):
            if m_on.step(0.01, touching_pulse=True, enforced=True):
                hit = True
                break
        self.assertTrue(hit)

    def test_floor_shove_and_throw_monitors(self):
        shove = FloorShoveMonitor(max_slide_m=0.65)
        dist = 0.0
        for i in range(40):
            d = shove.step(0.01, (i * 0.02, 0.0), z_m=0.01, speed_mps=0.30, is_held=False, robot_touching=True)
            if d > 0.0:
                dist = d
                break
        self.assertGreaterEqual(dist, 0.65)

        throw = ThrowMonitor(min_horiz_speed_mps=1.15)
        self.assertEqual(throw.step(0.01, is_held=True, velocity_xyz=(0.2, 0.0, 0.0)), 0.0)
        spd = throw.step(0.01, is_held=False, velocity_xyz=(1.40, 0.30, 0.0))
        self.assertGreaterEqual(spd, 1.15)


if __name__ == "__main__":
    unittest.main()
