"""Independent geometry, dwell, support, latch and timetable regressions."""

import math
import unittest

from env.detect import Held
from env.detectors import in_laser, settled
from env.layout import bounds, layout_for, walls
from env.security import EYE_Z, TARGET_Z, observers, pan, patrol, ray_hits, visible


class Detection(unittest.TestCase):
    def test_short_glances_do_not_add(self):
        d = Held(0.55)
        for _ in range(2):
            for i in range(54):
                self.assertIsNone(d.step(0.01, True))
            self.assertAlmostEqual(d.fraction, 54 / 55)
            self.assertIsNone(d.step(0.01, False))
            self.assertEqual(d.fraction, 0)
        self.assertEqual([d.step(0.005, True) for _ in range(111)], [None] * 109 + ["began", None])
        self.assertEqual(d.step(0.01, False), "ended")

    def test_slab_angles_and_ranges(self):
        a = (0, 0, EYE_Z)
        post = bounds(2, 0, 1.2, 1.2)
        self.assertTrue(visible("guard", a, 0, (5, 0), []))
        self.assertTrue(visible("cctv", a, 0, (5, 0), []))
        for name in ("guard", "cctv"):
            self.assertFalse(visible(name, a, 0, (5, 0), [post]))
            self.assertFalse(visible(name, a, 0, (8, 0), []))
            self.assertFalse(visible(name, a, math.pi / 2, (5, 0), []))
        self.assertFalse(ray_hits(a, (1, 0, TARGET_Z), post))
        self.assertFalse(ray_hits(a, (0, 5, TARGET_Z), post))
        self.assertTrue(ray_hits((2, 0, 4), (2, 0, 0), post))
        self.assertFalse(ray_hits((2, 0, 4), (2, 0, 3.9), post))

    def test_each_real_column_masks_a_guard(self):
        for seed in (20, 21):
            l = layout_for(seed)
            for i, (x, y, w) in enumerate(l["pillars"]):
                a = (x, 1.6 * l["mirror"], EYE_Z)
                yaw = -math.pi / 2 * l["mirror"]
                point = (x, l["door_y"])
                self.assertTrue(visible("guard", a, yaw, point, []))
                self.assertFalse(visible("guard", a, yaw, point, [dict(walls(l))[f"pillar_{i}"]]))

    def test_patrol_is_closed_and_bounded(self):
        for seed in (20, 21, 22):
            l = layout_for(seed)
            prev = patrol(l, 0)
            self.assertLess(math.dist(prev, patrol(l, l["guard_period"])), 1e-8)
            moving, paused = False, False
            for i in range(1, 2200):
                curr = patrol(l, i / 100)
                self.assertLessEqual(math.dist(prev[:2], curr[:2]), 0.005001)
                self.assertLessEqual(abs(math.remainder(curr[2] - prev[2], math.tau)), 0.012)
                paused |= curr[3] == 0
                moving |= curr[3] == 0.50
                prev = curr
            self.assertTrue(moving and paused)

    def test_spawn_safe_and_hall_monitored(self):
        l = layout_for(20)
        boxes = [b for _, b in walls(l)]
        watched = [False, False]
        for i in range(660):
            t = i * 0.05
            guard, camera = patrol(l, t), pan(l, t)
            self.assertFalse(any(observers(l, l["spawn"], guard, camera, boxes)))
            for x in (5.52, 6.5, 7.53, 8.42):
                sight = observers(l, (x, l["door_y"]), guard, camera, boxes)
                watched = [a or b for a, b in zip(watched, sight)]
        self.assertEqual(watched, [True, True])

    def test_laser_uses_extent(self):
        laser = (6.36, -3.8, -2.06)
        self.assertTrue(in_laser(laser, (6.0, -2.95), 0.47))
        self.assertFalse(in_laser(laser, (5.8, -2.95), 0.47))
        self.assertFalse(in_laser(laser, (6.36, -1.22), 0.47))

    def test_deck_needs_whole_stationary_released_load(self):
        def check(x=1.60, y=0, z=0.60, v=0, support=11.77, touch=False):
            return settled((x, y, z, 1, 0, 0, 0), (v, 0, 0, 0, 0, 0), support, touch, 0, 0.045)

        self.assertTrue(check())
        self.assertFalse(check(touch=True))
        self.assertFalse(check(support=0))
        self.assertFalse(check(x=1.80))
        self.assertFalse(check(y=0.81))
        self.assertFalse(check(z=0.84))
        self.assertFalse(check(v=0.10))
        d = Held(0.5)
        self.assertEqual([d.step(0.1, check()) for _ in range(4)], [None] * 4)
        self.assertIsNone(d.step(0.1, check(touch=True)))
        self.assertEqual([d.step(0.1, check()) for _ in range(6)], [None] * 4 + ["began", None])
