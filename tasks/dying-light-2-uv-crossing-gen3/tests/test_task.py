"""No kit, network access, or learned model is needed to run this file."""

import json
import math
from pathlib import Path
import unittest
from env.rules import layout, advance, finish, inside, CAP, MARKERS, GOAL_X
from env.rules import loaded_plate, valid_press, WALL, faults
from env.walk import Rover, clip
from unittest.mock import patch
from policies import plans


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


class Policy(unittest.TestCase):
    def test_detour_is_only_choice(self):
        from unittest.mock import MagicMock
        for seed in json.loads((ROOT/"task.json").read_text())["seeds"]:
            p=layout(seed)
            def targets(plan):
                log=[]
                robot=MagicMock()
                def reach(robot,x,y,speed):
                    log.append(("drive",x,y,speed))
                def pause(robot,v,y):
                    log.append(("hold",v,y))
                def gate(robot,x,hand=True):
                    log.append(("gate",x,hand))
                with patch.object(plans,"guide",gate), patch.object(plans,"run_to",reach), patch.object(plans,"drive",pause):
                    plan(robot,p)
                return log,robot.mock_calls
            a,calls=targets(plans.win)
            b,other=targets(plans.lose)
            self.assertEqual(calls,other)
            self.assertEqual([x[1] for x in a if x[0]=="gate"],[p["gate1"],p["gate2"]])
            diff=[(x,y) for x,y in zip(a,b) if x!=y]
            self.assertEqual(len(a),len(b))
            self.assertEqual(len(diff),83)
            for x,y in diff:
                self.assertEqual(x[:2]+x[3:],y[:2]+y[3:])
                self.assertEqual((x[2],y[2]),(p["uv"][1],0.))

    def test_command_bounds_and_timing(self):
        rows=[]
        r=Rover(rows.append,lambda:dict(q=(0.,)*9))
        for args in [(1.22,0,0),(1,1,0),(0,0,1.01),(math.nan,0,0)]:
            with self.assertRaises(ValueError):
                r.command(*args)
        for p in ((0.,0.,.4),(.35,0.,.01),(.4,math.nan,.2)):
            with self.assertRaises(ValueError):
                r.arm(p)
        for gap in (-.01,.081,math.nan):
            with self.assertRaises(ValueError):
                r.grip(gap)
        self.assertFalse(rows)
        r.grip(.018)
        r.wait(.041)
        self.assertEqual(rows,[(0.,)*10+(.018,)]*3)

    def test_reaction_is_triggered_by_force(self):
        def sequence(contact):
            cmds=[]
            def state():
                return dict(x=2.,y=0.,heading=0.,vy=0.,yaw_rate=0.,q=(0.,)*9,
                            hand_N=1. if contact and len(cmds)==12 else 0.)
            robot=Rover(cmds.append,state)
            targets=[]
            robot.arm=targets.append
            plans.guide(robot,2.6)
            return cmds,targets
        a,targets=sequence(True)
        b,other=sequence(False)
        self.assertEqual(targets,other)
        self.assertAlmostEqual(targets[-1][0],.385)
        self.assertEqual(a[:12],b[:12])
        self.assertEqual([x[0] for x in a[12:17]],[.12]*5)
        self.assertGreater(b[12][0],a[12][0])
        self.assertEqual(a[17:],b[17:])
