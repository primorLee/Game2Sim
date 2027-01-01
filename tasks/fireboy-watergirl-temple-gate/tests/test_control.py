"""Servo command, observation boundary and clock tests that work with stock Python."""

import csv
import math
import unittest
from pathlib import Path
from types import SimpleNamespace

from env.calibrate_time import BUILD, limit
from env.controls import Controller, instruction, tool
from env.fixtures import GRIP_Z, PLINTH_Z
from env.layout import REACH, build
from env.robot import (
    CARRY_Z,
    CONTROL_S,
    JOINTS,
    MAX_FORCE,
    MAX_SPEED,
    drive_limits,
    initial,
    posture,
)
from env.rules import ROBOTS, value
from env.skills import Panda, ramp


class Reference:
    def __init__(self):
        self.starts = [initial(xy) for xy in build(20)["robots"]]
        self._commands = [SimpleNamespace(q=q) for q in self.starts]
        self.q = dict(zip(ROBOTS, self.starts))
        self.ticks = 0
        self.over = False

    def step(self, commands):
        self.ticks += 1
        self.q.update({r: v[0] for r, v in commands.items()})

    def observe(self, render):
        return self.q.copy()


class Commands(unittest.TestCase):
    def test_radial_actuator_budgets(self):
        for angle in range(360):
            yaw = math.radians(angle)
            for speed in [0, 0.6, 10]:
                velocity, force = drive_limits(
                    speed * math.cos(yaw), speed * math.sin(yaw)
                )
                self.assertLessEqual(math.hypot(*velocity), MAX_SPEED)
                self.assertLessEqual(math.hypot(*force), MAX_FORCE + 1e-9)
                self.assertGreater(min(velocity), 0.01)

    def test_one_period_and_two_independent_targets(self):
        env = Reference()
        policy = Controller(env, render=False)
        a, b = env.starts
        goal = (a[0] + 0.03, *a[1:])
        seen = policy.step({ROBOTS[0]: goal})
        self.assertAlmostEqual(env.ticks * CONTROL_S, 0.1)
        self.assertEqual(seen[ROBOTS[0]], goal)
        self.assertEqual(seen[ROBOTS[1]], b)
        for command in (
            {"other": a},
            {ROBOTS[0]: [0.0] * 7},
            {ROBOTS[0]: [float("nan")] * len(JOINTS)},
        ):
            with self.assertRaises(ValueError):
                policy.step(command)

    def test_tool_uses_numeric_targets(self):
        m = build(4)
        r = Panda(m, 0, lambda: r.q)
        for request in [
            {"action": "grasp", "gem": "red_gem_1"},
            {"action": "grip", "gap": 0.09},
            {"action": "hold", "seconds": float("inf")},
            {"action": "tool", "reach": 1.4, "z": 0.9},
            {"action": "tool", "reach": 0.76, "z": 1.2},
        ]:
            with self.assertRaises(ValueError):
                list(tool(r, request))
        self.assertEqual(r.q, initial(m["robots"][0]))
        self.assertEqual(len(list(tool(r, {"action": "hold", "seconds": 0.1}))), 10)
        list(tool(r, {"action": "drive", "x": 0.81, "y": -1.53, "yaw": 0.1}))
        self.assertAlmostEqual(r.q[0], 0.81)
        list(tool(r, {"action": "grip", "gap": 0.024}))
        self.assertAlmostEqual(sum(r.q[-2:]), 0.024)
        lowering = tool(r, {"action": "tool", "z": PLINTH_Z + GRIP_Z, "reach": REACH})
        for _ in range(23):
            next(lowering)
        before = r.q
        raising = tool(r, {"action": "tool", "z": CARRY_Z, "reach": REACH})
        self.assertLess(math.dist(before, next(raising).q), 0.001)

    def test_rest_and_working_poses(self):
        self.assertEqual(len(JOINTS), 13)
        for h in (GRIP_Z + 0.03, PLINTH_Z + GRIP_Z, CARRY_Z):
            q = posture(0, 0, 0, h)
            self.assertLessEqual(q[3], 0.30)
            self.assertEqual(len(q), len(JOINTS))
        with self.assertRaises(ValueError):
            posture(0, 0, 0, 2.8)

    def test_brief_uses_the_rulebook_without_revealing_a_plan(self):
        goal = instruction()
        self.assertIn(f"{value('time_limit'):g} s", goal)
        self.assertIn(f"{100 * value('gem_lift'):g} cm", goal)
        for word in (
            "seed",
            "cooperate_and_hold",
            "rush_without_holding",
            "holder",
            "coordinates",
        ):
            self.assertNotIn(word, goal)

    def test_motion_profile(self):
        for length in [1e-9, 0.04, 0.35, 6.3]:
            duration, u = ramp(length, 0.75, 1.12)
            self.assertAlmostEqual(u(duration), 1)
            self.assertAlmostEqual(u(duration + 0.1), 1)
            for i in range(math.ceil(duration / CONTROL_S)):
                v = length * (u((i + 1) * CONTROL_S) - u(i * CONTROL_S)) / CONTROL_S
                self.assertTrue(0 <= v <= 0.750001)

    def test_clock_uses_only_the_build_split(self):
        filename = Path(__file__).resolve().parents[1] / "results" / "build.csv"
        with filename.open(encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([int(r["seed"]) for r in rows], list(BUILD))
        self.assertEqual(
            limit([float(r["seconds"]) for r in rows]), value("time_limit")
        )
