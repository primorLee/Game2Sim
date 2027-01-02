"""Unit tests for env/detect.py — every detector tested for true positives & false negatives."""

from __future__ import annotations

import math
import unittest

from env.detect import (
    BaySeatMonitor,
    Coverage,
    FloorShoveMonitor,
    Held,
    Hits,
    Strikes,
    ThrowMonitor,
    inside,
    seen,
    world_to_bay_local,
)


class TestHeld(unittest.TestCase):
    def test_fires_once_after_duration(self):
        h = Held(start_s=0.10, end_s=0.05)
        for _ in range(9):
            self.assertIsNone(h.step(0.01, True))
        self.assertEqual(h.step(0.01, True), "began")
        self.assertIsNone(h.step(0.01, True))
        for _ in range(4):
            self.assertIsNone(h.step(0.01, False))
        self.assertEqual(h.step(0.01, False), "ended")

    def test_brief_blip_does_not_fire(self):
        h = Held(start_s=0.10)
        for _ in range(5):
            self.assertIsNone(h.step(0.01, True))
        self.assertIsNone(h.step(0.01, False))
        self.assertFalse(h.on)


class TestBaySeatMonitor(unittest.TestCase):
    def test_fires_once_when_released_upright_at_rest_in_slot(self):
        mon = BaySeatMonitor(hold_s=0.15)
        # Passing through while still held must NOT fire
        for _ in range(25):
            self.assertIsNone(mon.step(0.01, "timber_0", (0.02, 0.01), 0.005, 2.0, 0.01, is_held=True))
        # Released and tilted too far must NOT fire
        for _ in range(25):
            self.assertIsNone(mon.step(0.01, "timber_0", (0.02, 0.01), 0.005, 32.0, 0.01, is_held=False))
        # Released upright and stationary inside slot fires exactly once at 0.15 s
        fired = []
        for _ in range(25):
            res = mon.step(0.01, "timber_0", (0.02, 0.01), 0.005, 3.0, 0.01, is_held=False)
            if res is not None:
                fired.append(res)
        self.assertEqual(fired, ["timber_0"])


class TestFloorShoveMonitor(unittest.TestCase):
    def test_fires_when_shoved_past_threshold_not_when_carried(self):
        mon = FloorShoveMonitor(max_slide_m=0.60)
        # Carried in air -> never fires
        for i in range(40):
            self.assertEqual(mon.step(0.01, (i * 0.05, 0.0), 0.25, 0.80, is_held=True, robot_touching=True), 0.0)
        # Shoved across floor by robot -> fires once past 0.60 m
        hits = []
        for i in range(30):
            d = mon.step(0.01, (i * 0.05, 0.0), 0.005, 0.45, is_held=False, robot_touching=True)
            if d > 0.0:
                hits.append(d)
        self.assertEqual(len(hits), 1)
        self.assertGreaterEqual(hits[0], 0.60)


class TestThrowMonitor(unittest.TestCase):
    def test_detects_fast_release_ignores_gentle_place(self):
        mon = ThrowMonitor(min_horiz_speed_mps=1.25)
        mon.step(0.01, True, (0.0, 0.0, 0.0))
        self.assertEqual(mon.step(0.01, False, (0.12, 0.05, -0.02)), 0.0)
        mon.step(0.01, True, (0.5, 0.0, 0.0))
        spd = mon.step(0.01, False, (1.60, 0.30, 0.20))
        self.assertGreaterEqual(spd, 1.25)
        # Fires only once per release
        self.assertEqual(mon.step(0.01, False, (1.50, 0.20, 0.10)), 0.0)


class TestGeometryHelpers(unittest.TestCase):
    def test_world_to_bay_local_north_and_east(self):
        # North bay (yaw=0): point at y = bay_y - 0.50 -> local (0, -0.50)
        lx, ly = world_to_bay_local((1.0, 3.14), (1.0, 3.64), 0.0)
        self.assertAlmostEqual(lx, 0.0, places=5)
        self.assertAlmostEqual(ly, -0.50, places=5)
        # East bay (yaw=-pi/2): point at x = bay_x - 0.50 -> local (0, -0.50)
        lx, ly = world_to_bay_local((4.14, 1.2), (4.64, 1.2), -math.pi / 2.0)
        self.assertAlmostEqual(lx, 0.0, places=5)
        self.assertAlmostEqual(ly, -0.50, places=5)

    def test_hits_strikes_coverage_seen_inside(self):
        hits = Hits(step_s=0.01, least=1.0)
        hits.step((0.0, 0.0, -2.0), False)
        hits.step((0.0, 0.0, 0.0), True)
        self.assertGreaterEqual(max(hits.step((0.0, 0.0, 0.0), True) for _ in range(5)), 1.0)

        st = Strikes(least_speed=0.5, apart_s=0.05)
        self.assertTrue(st.step(0.01, True, 0.8))
        self.assertFalse(st.step(0.01, True, 0.8))

        cov = Coverage(["a", "b"], need_s=0.02)
        self.assertEqual(cov.step(0.02, ["a"]), ["a"])
        self.assertAlmostEqual(cov.share(), 0.5)

        self.assertTrue(seen((0, 0), (1, 0), (2, 0.2), reach=5.0, half_angle_deg=30.0))
        self.assertFalse(seen((0, 0), (1, 0), (2, 0.2), reach=5.0, half_angle_deg=30.0, blocked=True))
        self.assertTrue(inside((0.5, 0.5), (0.0, 0.0), (1.0, 1.0)))


if __name__ == "__main__":
    unittest.main()
