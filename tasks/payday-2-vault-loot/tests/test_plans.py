"""Compare the actual actuator streams, independently of the physics outcome."""

import math
import unittest
from itertools import zip_longest

from env.fixtures import BAGS, GRIP_WIDTH, LENGTH, WIDTH
from env.layout import DIVIDER, layout_for
from env.robot import FINGER_SPEED, HIGH, JOINTS, MAX_SPEED, OPEN, REACH, down
from env.routes import Tools
from env.skills import ZERO
from policies.plans import haul


class SharedPlans(unittest.TestCase):
    def test_removing_only_cover_waits_gives_the_rushing_plan(self):
        for seed in (20, 21):
            bank = layout_for(seed)
            slow = haul(Tools(bank), True)
            fast = iter(haul(Tools(bank), False))
            prior = None
            paused = 0
            for cmd in slow:
                if cmd.action == "wait_in_cover":
                    self.assertEqual(cmd.dq, ZERO)
                    self.assertEqual(cmd.q, prior.q)
                    paused += 1
                else:
                    self.assertEqual(cmd, next(fast))
                    prior = cmd
            self.assertGreater(paused, 0)
            self.assertIsNone(next(fast, None))

    def test_movement_limits_and_coverage(self):
        names = []
        for cmd in haul(Tools(layout_for(20)), False):
            if not names or names[-1] != cmd.action:
                names.append(cmd.action)
            self.assertEqual(len(cmd.q), len(JOINTS))
            self.assertTrue(all(math.isfinite(v) for v in (*cmd.q, *cmd.dq)))
            self.assertLessEqual(math.hypot(*cmd.dq[:2]), MAX_SPEED + 1e-8)
            self.assertLessEqual(abs(cmd.dq[2]), 1.2)
            self.assertLessEqual(max(map(abs, cmd.dq[3:7])), 2.175)
            self.assertLessEqual(max(map(abs, cmd.dq[7:10])), 2.61)
            self.assertLessEqual(max(map(abs, cmd.dq[10:])), FINGER_SPEED)
        for name in BAGS:
            self.assertEqual(names.count("grasp " + name), 1)
            self.assertEqual(names.count("place " + name), 1)
        self.assertEqual(names.count("pull vault_lever"), 1)
        self.assertLess(GRIP_WIDTH, 2 * OPEN)
        self.assertEqual(names[-1], "escape")

    def test_original_panda_wrist_limit_at_floor(self):
        with self.assertRaises(ValueError):
            down(0.03)
        q = down(0.03, 0.90)
        self.assertEqual(HIGH[5], 3.0)
        self.assertLess(q[5], HIGH[5])

    def test_loaded_service_turn_clears_both_ends_of_divider(self):
        west, low, high, east = DIVIDER
        for seed in (20, 22, 23, 24):
            bank = layout_for(seed)
            robot = Tools(bank)
            for _ in robot.collect(0):
                pass
            crossed = False
            for cmd in robot.cross(False, express=True):
                x, y, yaw = cmd.q[:3]
                self.assertAlmostEqual(yaw, math.pi)
                bag_x, bag_y = x - REACH, y * bank["mirror"]
                if low - WIDTH / 2 <= bag_y <= high + WIDTH / 2:
                    crossed = True
                    self.assertGreaterEqual(bag_x - LENGTH / 2, east + 0.099)
                if west <= bag_x <= east:
                    self.assertLess(bag_y + WIDTH / 2, low)
            self.assertTrue(crossed)
            self.assertLess(bag_x + LENGTH / 2, west)

    def test_pickup_navigation_uses_only_taught_marks(self):
        bank = layout_for(20)
        a = Tools(bank)
        bank.pop("bags")
        b = Tools(bank)
        self.assertNotIn("bags", a._map)
        self.assertTrue(all(x == y for x, y in zip_longest(a.collect(0), b.collect(0))))
