"""No kit, network access, or learned model is needed to run this file."""

import gzip
import json
import math
from pathlib import Path
import unittest
from env.rules import layout, advance, finish, inside, CAP, MARKERS, GOAL_X
from env.rules import loaded_plate, valid_press, WALL, faults
from env.walk import Walker
from unittest.mock import patch
from policies import plans
from prepare import check, EXPECTED

ROOT = Path(__file__).resolve().parents[1]


class World(unittest.TestCase):
    def test_live_beacon_stays_on_deck(self):
        seen = set()
        for i in range(1024):
            p = layout(i)
            self.assertEqual(layout(i), p)
            self.assertFalse(faults(p))
            seen.add(str(p))
            self.assertLess(p["pad1"] + 0.42, p["gate1"])
            self.assertLess(p["gate1"] + 2.14, p["uv"][0] - p["radius"])
            self.assertLess(p["uv"][0] + p["radius"], p["pad2"] - 0.42)
            self.assertLess(p["pad2"] + 0.42, p["gate2"])
            self.assertLess(p["gate2"], GOAL_X)
            self.assertGreater(abs(p["uv"][1]), p["radius"])
            self.assertLess(abs(p["uv"][1]) + p["radius"] + 0.34, 2.155)
            self.assertFalse(inside((p["uv"][0], 0.0), p))
            self.assertTrue(inside(p["uv"], p))
        self.assertEqual(len(seen), 1024)

    def test_mirror_changes_only_the_source_of_light(self):
        for i in range(128):
            p = layout(i)
            p["uv"][1] *= -1.0
            self.assertEqual(layout(i, True), p)

    def test_fractional_crossing(self):
        charge, health = advance(0.005, 1.0, False, 0.02)
        self.assertEqual(charge, 0.0)
        self.assertAlmostEqual(health, 0.985)
        self.assertEqual(advance(0.005, 0.01, False, 0.02), (0.0, 0.0))

    def test_light_recharges_reserve_only(self):
        self.assertEqual(advance(CAP, 0.65, True, 1.0), (CAP, 0.65))
        self.assertEqual(advance(0.0, 0.65, True, 1.0), (7.0, 0.65))
        self.assertEqual(advance(3.0, 0.75, False, 10.0, ["dark_decay"]), (3.0, 0.75))
        self.assertEqual(advance(3.0, 0.75, False, 10.0, ["second_plate"]), (0.0, 0.0))

    def test_each_contact_matters(self):
        self.assertEqual(finish(MARKERS), "escaped")
        for item in MARKERS:
            parts = set(MARKERS) - {item}
            self.assertNotEqual(finish(parts), "escaped")
            self.assertNotEqual(finish(parts, ["dark_decay"]), "escaped")
            self.assertEqual(finish(parts, ["second_plate"]) == "escaped", item == "pad2")
        self.assertEqual(finish(["gate1"] * 5), "missed_gate")

    def test_zero_time_no_progress(self):
        self.assertEqual(advance(4.0, 0.85, False, 0.0), (4.0, 0.85))
        self.assertNotEqual(finish([]), "escaped")

    def test_mass_probe_does_not_move_any_beacon(self):
        for i in range(16):
            for kind, wall in WALL.items():
                p = layout(i, profile=kind)
                self.assertEqual(p, dict(layout(i), wall_m=wall))
                self.assertEqual(p["version"], 2)
        with self.assertRaises(KeyError):
            layout(1, profile="unknown")

    def test_pressure_does_not_credit_a_touch_or_a_flyby(self):
        for dt in (0.001, 0.002):
            count = round(0.006 / dt)
            state = (-1, 0, 0.0, 0.0)
            for tick in range(1, count + 1):
                state, ok = loaded_plate(*state, tick, 80.0 * dt, 1.5, dt)
                self.assertEqual(ok, tick == count)
            state, ok = loaded_plate(*state, tick + 1, 0.05, 1.2, dt)
            self.assertFalse(ok)
            state, ok = loaded_plate(*state, tick + 3, 0.2, 1.9, dt)
            self.assertFalse(ok)
            self.assertEqual(state[1], 1)
            state = (-1, 0, 0.0, 0.0)
            for tick in range(1, 50):
                state, ok = loaded_plate(*state, tick, 24.0 * dt, 1.9, dt)
                self.assertFalse(ok)

    def test_hand_requirements_are_conjunctive(self):
        good = [0.5, 0.006, 2.0, 0.06, 25.01]
        self.assertTrue(valid_press(*good))
        for k, value in enumerate([0.499, 0.0059, 1.999, 0.059, 25.0]):
            copy = good.copy()
            copy[k] = value
            self.assertFalse(valid_press(*copy))

    def test_whole_tick_depletion(self):
        a, b = CAP, 1.0
        n = round((CAP + 1) * 50)
        for _ in range(n - 1):
            a, b = advance(a, b, False, 0.02)
        self.assertAlmostEqual(b, 0.02)
        self.assertEqual(advance(a, b, False, 0.02), (0.0, 0.0))


class Spy:
    def __init__(self):
        self.calls = []

    def pass_x(self, x, y, speed=0.82):
        self.calls.append(("walk", x, y, speed))

    def wait(self, s):
        self.calls.append(("wait", s))


class Policy(unittest.TestCase):
    def test_exactly_one_decision(self):
        for i in range(16):
            a, b = Spy(), Spy()
            p = layout(i)
            beacons = {n: p[n] for n in ("uv", "radius", "end", "gate1", "gate2")}

            def gate(robot, x, hand=True, speed=0.82):
                robot.calls.append(("guide", x, hand, speed))

            with patch.object(plans, "guide", gate):
                plans.win(a, beacons)
                plans.lose(b, beacons)
            self.assertEqual(sum(row[0] == "guide" and row[2] for row in a.calls), 2)
            self.assertEqual(len(a.calls), len(b.calls))
            diff = [(x, y) for x, y in zip(a.calls, b.calls) if x != y]
            self.assertEqual(len(diff), 1)
            x, y = diff[0]
            self.assertEqual(x[:2] + x[3:], y[:2] + y[3:])
            self.assertEqual((x[2], y[2]), (p["uv"][1], 0.0))

    def test_range_and_control_rate(self):
        log = []
        tool = Walker(log.append, lambda: dict(heading=0.0))
        tool.command(1.0, -0.30, 0.2, 0.12)
        self.assertEqual(log, [(1.0, -0.30, 0.2, 0.35, 0.35) + (0.0,) * 8] * 6)
        tool.curl(0.1, 0.8, 0.08)
        self.assertEqual(log[6:], [(0.0, 0.0, 0.0, 0.1, 0.8) + (0.0,) * 8] * 4)
        for cmd in (
            (1.01, 0, 0),
            (-0.6, 0, 0),
            (0, 0, 0.21),
            (0, 0.31, 0),
            (0, 0, 0, 0.01),
            (math.nan, 0, 0),
        ):
            with self.assertRaises(ValueError):
                tool.command(*cmd)
        with self.assertRaises(ValueError):
            tool.curl(0.1, 2.0)
        with self.assertRaises(ValueError):
            tool.pass_x(20.0, 0.0)
        self.assertEqual(len(log), 10)

    def test_arm_only_sets_a_bounded_target(self):
        log = []
        tool = Walker(log.append, lambda: dict(heading=0.0))
        tool.arm(plans.READY, 0.4)
        self.assertEqual(log, [])
        tool.wait(0.02)
        self.assertEqual(log[0][5:], (0.4,) + plans.READY)
        for pose, weight in [
            ((0.0,) * 6, 1.0),
            ((5.0,) * 7, 1.0),
            ((math.nan,) * 7, 1.0),
            (plans.READY, -0.01),
            (plans.READY, 1.001),
        ]:
            with self.assertRaises(ValueError):
                tool.arm(pose, weight)
        self.assertEqual(len(log), 1)

    def test_guide_reacts_to_contact_then_retracts(self):
        def run(with_force):
            cmds = []

            def read():
                return dict(
                    x=2.0,
                    heading=0.0,
                    y=0.0,
                    vy=0.0,
                    yaw_rate=0.0,
                    hand_N=1.0 if with_force and len(cmds) == 50 else 0.0,
                )

            plans.guide(Walker(cmds.append, read), 2.6)
            return cmds

        free, touch = run(False), run(True)
        self.assertEqual(free[:50], touch[:50])
        self.assertEqual([c[0] for c in touch[50:57]], [0.08] * 7)
        self.assertGreater(free[50][0], touch[50][0])
        self.assertEqual(touch[57:], free[57:])
        self.assertEqual(touch[-1][5], 0.0)
        self.assertTrue(any(cmd[5] == 1.0 for cmd in touch))

    def test_feedback_is_bounded(self):
        cmds = []

        def step(cmd):
            cmds.append(cmd)

        def state():
            return dict(x=len(cmds) * 0.1, y=-1.3, heading=-0.38, yaw_rate=0.03, vy=-0.2)

        Walker(step, state).pass_x(0.9, 1.0, 0.72)
        self.assertEqual(len(cmds), 9)
        self.assertTrue(all(0 < c[1] <= 0.3 and 0 < c[2] <= 0.2 for c in cmds))

    def test_wrong_weights_rejected(self):
        self.assertEqual(len(EXPECTED), 64)
        with self.assertRaises(ValueError):
            check(b"wrong")

    def test_body_and_finger_axes(self):
        data = json.loads(gzip.decompress((ROOT / "assets/body.json.gz").read_bytes()))
        self.assertEqual(len(data["links"]), 44)
        self.assertEqual(sorted(data["indices"]), list(range(29)))
        self.assertEqual(len(data["joints"]), 43)
        by_name = {p["joint"]: p for p in data["links"].values() if "joint" in p}
        for i, name in enumerate(data["joints"]):
            link = by_name[name]
            low, high = link["limits"]
            self.assertTrue(low <= data["home"][i] <= high)
            self.assertGreater(data["torque"][i], 0)
            self.assertEqual("_hand_" in name, i >= 29)
            if i >= 29:
                self.assertTrue(low <= data["curl"][i - 29] <= high)
        self.assertEqual(max(data["torque"][-14:]), 2.45)
        for side in ("left", "right"):
            foot = data["links"][side + "_ankle_roll_link"]
            self.assertEqual(sum(s["kind"] == "sphere" for s in foot["shapes"]), 4)
            self.assertTrue(all(x > 0 for x in foot["inertia"]))
