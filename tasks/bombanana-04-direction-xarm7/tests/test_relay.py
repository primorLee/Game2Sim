"""Action, sensor and communication regressions. All run without a viewer."""

import json
import unittest
from importlib.util import find_spec
from pathlib import Path

from env.rules import Game


class Interruptions(unittest.TestCase):
    def test_both_end_independently(self):
        g = Game(35)
        g.happen("lid_open")
        g.tick(44.99)
        self.assertFalse(any(g.faults.values()))
        g.tick(0.01)
        self.assertTrue(all(g.faults.values()))
        g.happen("prop_hit", device="lamp", actor="B")
        self.assertEqual(g.faults, dict(lamp=False, radio=True))
        g.tick(9.99)
        self.assertTrue(g.faults["radio"])
        g.tick(0.01)
        self.assertFalse(g.faults["radio"])
        self.assertEqual(g.repaired, {"lamp"})
        self.assertEqual(g.benchmark_score, 0)
        self.assertEqual([e["event"] for e in g.events].count("interruption"), 2)

    def test_disabling_radio_does_not_disable_the_lamp(self):
        g = Game(31, ("radio_fault",))
        g.happen("lid_open")
        g.tick(45.0)
        self.assertEqual(g.faults, dict(lamp=True, radio=False))
        g.happen("prop_hit", device="radio", actor="B")
        self.assertTrue(g.faults["lamp"])
        self.assertFalse(g.repaired)


@unittest.skipUnless(
    all(find_spec(m) for m in ("numpy", "mujoco", "PIL")), "install the pinned simulator"
)
class Hardware(unittest.TestCase):
    def rig(self):
        from env.runtime import Run

        name = json.loads((Path(__file__).resolve().parents[1] / "task.json").read_text())[
            "arm_model"
        ]
        s = Run(name, 35, "rig", ("slider_drift",), record=False, profile="nominal")
        s.hand.aligned = True
        return s

    def test_contact_and_dynamic_restore(self):
        s = self.rig()
        s.open()
        s.look("panel")
        s.look("signal")
        s.hold(45.0 - s.game.seconds)
        self.assertTrue(all(s.game.faults.values()))
        s.recover("lamp")
        s.recover("radio")
        for kind in ("lamp", "radio"):
            e = [r for r in s.game.events if r.get("device") == kind]
            self.assertEqual(
                [i["event"] for i in e], ["interruption", "prop_contact", "device_restored"]
            )
            self.assertEqual(e[-1]["actor"], "B")
            self.assertGreater(e[-1]["deflection_mm"], 0.7)
            self.assertGreater(abs(s.d.body(kind + "_ball").xpos[1]) - 0.255, 0.045)
        self.assertEqual(s.game.benchmark_score, 0.0)

    def test_motion_registers_no_word(self):
        import numpy as np
        from env.relay import SignalError, decode_track, interpret

        def frames(x, y):
            out = []
            for dx, dy in zip(x, y):
                rgb = np.zeros((256, 256, 3), np.uint8)
                rgb[122 - dy : 134 - dy, 122 + dx : 134 + dx] = (235, 12, 146)
                out.append(rgb)
            return out

        offset = [0, 15, 45, 60, 60, 60, 32, 12, 0]
        still = [0] * len(offset)
        self.assertEqual(interpret(frames(offset, still)), "right")
        self.assertEqual(interpret(frames(still, offset)), "up")
        self.assertEqual(interpret(frames(still, [0, 33, 36, 13, 0, 12, 35, 33, 0])), "yes")
        self.assertEqual(
            interpret(frames([0, -54, -55, -50, 0, 56, 58, 56, 0], [0, 0, 3, 2, -29, 0, 3, 0, 0])),
            "again",
        )
        with self.assertRaises(SignalError):
            interpret(frames(offset, offset))
        with self.assertRaises(SignalError):
            interpret(frames(still, still))
        with self.assertRaises(SignalError):
            decode_track([(0, 0)] * 4 + [(0, 60)] * 4)

    def test_only_visible_and_heard_messages(self):
        from env.relay import Channel

        s = self.rig()
        b = Channel(s)
        with self.assertRaises(PermissionError):
            b.send("C", "move", "up")
        with self.assertRaises(PermissionError):
            b.send("A", "move", "left")
        with self.assertRaises(PermissionError):
            b.take("B", "code")
        with self.assertRaises(ValueError):
            b.send("B", "lamp", "answer")
        with self.assertRaises(ValueError):
            b.send("A", "code", "123456789")
        b.send("A", "code", 2)
        self.assertEqual(b.hear("C", "code"), "2")
        self.assertIsNone(b.hear("C", "code"))
        s.open()
        s.hold(45.0)
        b.send("B", "move", "right")
        self.assertIsNone(b.hear("A", "move"))
        self.assertEqual(s.game.events[-1]["event"], "masked")
        s.hold(10.0)
        b.send("B", "move", "left")
        self.assertEqual(b.hear("A", "move"), "left")

    def test_chart_requires_a_real_reading_posture(self):
        s = self.rig()
        self.assertFalse(s.facing_chart())
        s.sign("read", 0.84)
        s.hold(0.15)
        self.assertTrue(s.facing_chart())
        s.sign("centre", 0.84)
        s.hold(0.15)
        self.assertFalse(s.facing_chart())

    def test_only_cable_ends_are_anchored(self):
        import mujoco as mj
        from env.fixtures import LINKS
        m = self.rig().m
        self.assertEqual(m.neq, 3)
        for i in range(m.neq):
            self.assertEqual(m.eq_type[i], mj.mjtEq.mjEQ_CONNECT)
            self.assertTrue(m.eq_active0[i])
        actual = {(m.body(int(a)).name, m.body(int(b)).name)
                  for a, b in zip(m.eq_obj1id, m.eq_obj2id)}
        self.assertEqual(actual, {(f"wire{i}_{LINKS - 1}", "cover") for i in range(3)})

    def test_keeper_and_undriven_objects(self):
        s = self.rig()
        s.hold(1.9)
        for kind in ("lamp", "radio"):
            self.assertAlmostEqual(abs(s.d.body(kind + "_ball").xpos[1]), 0.255, places=3)
        self.assertFalse(s.game.events)
        if s.mixed:
            self.assertGreater(s.d.body("C_pelvis").xpos[2], 0.184)
            old = s.d.body("B_base_link").xpos.copy()
            s.look("panel")
            self.assertGreater(s.d.body("B_base_link").xpos[1] - old[1], 0.23)
            self.assertGreater(abs(s.d.joint("B_joint_left_wheel").qpos[0]), 4)
            self.assertLess(abs(s.arm["B"].odometry() - s.d.body("B_base_link").xpos[1]), 0.025)
            self.assertTrue(any(s.m.geom("treadway").id in c.geom for c in s.d.contact))
            self.assertTrue(any(s.m.geom("riser").id in c.geom for c in s.d.contact))
