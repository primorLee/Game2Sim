"""Unittest discovery does not require MuJoCo for rule or geometry checks."""

import importlib.util
import unittest

from env.layout import fits, layout
from env.rules import Rules
from env.trial import Session, default, describe, run
from policies.plans import press, pull, push

KIND, ARM = default()


class Checks(unittest.TestCase):
    def setUp(self):
        self.g = Rules(KIND, layout(0, KIND))

    def test_clearance(self):
        for seed in range(200):
            self.assertEqual(describe(seed)["problems"], [])

    def test_reproducible(self):
        self.assertEqual(describe(3), describe(3))
        self.assertNotEqual(describe(3), describe(4))

    def test_unsupported(self):
        g = self.g
        g.flags.update(["press", "pull", "push"])
        for _ in range(10):
            g.settle([(0, 0)])
        self.assertFalse(g.credit)

    def test_interlocks(self):
        g = self.g
        g.lifted.add(0)
        self.assertFalse(g.register(0, 0))
        g.flags.update(["push", "press"])
        self.assertFalse(g.register(0, 0))

    def test_dwell_and_loss(self):
        g = self.g
        g.flags.update(["push", "pull", "press"])
        g.lifted.add(0)
        g.drive_start[0] = True
        for _ in range(7):
            g.settle([(0, 0)])
        self.assertFalse(g.credit)
        g.settle([(0, 0)])
        self.assertEqual(g.credit, {0: 0})
        g.settle([])
        self.assertFalse(g.credit)

    def test_game(self):
        g = self.g
        if KIND == "plant":
            g.flags.update(["push", "pull"])
            g.smelt = {i: 320 for i in range(4)}
            g.button("press")
            self.assertEqual(g.gears, 0)
            g.tick = 320
            g.button("press")
            g.button("press")
            self.assertEqual(g.gears, 1)
            g.tick += 50
            g.button("press")
            g.tick += 50
            g.button("assemble")
            self.assertFalse(g.fired)
            g.off.add("plate_cost")
            g.button("assemble")
            self.assertTrue(g.fired)
        elif KIND == "bench":
            for fast in [True, False]:
                g = Rules(KIND, layout(3, KIND))
                g.flags.update(["push", "pull"])
                g.lifted.update([0, 1, 2])
                g.credit = {0: 0, 1: 3 - g.card["good"] if fast else g.card["good"]}
                self.assertEqual(g.score(), 0)
                g.button("press")
                self.assertEqual(g.score(), int(not fast))
        elif KIND == "warehouse":
            g.flags.update(["push", "pull", "press"])
            g.lifted.add(0)
            g.drive_start[0] = "loading"
            self.assertFalse(g.register(0, 0))
            g.tick = 7799
            g.timeout()
            self.assertEqual(g.end, "playing")
            g.tick += 1
            g.timeout()
            self.assertEqual(g.end, "deadline")
        else:
            self.assertEqual([i for i in range(5) if fits(1, i)], [0])
            self.assertTrue(all(fits(i, j) for i, j in enumerate([1, 0, 2, 3, 4])))

    def test_guard(self):
        self.g.tick = 16000
        self.g.off.add("deadline")
        self.g.timeout()
        self.assertEqual(self.g.end, "administrative_timeout")


@unittest.skipUnless(
    importlib.util.find_spec("mujoco") and importlib.util.find_spec("numpy"),
    "physics packages optional",
)
class Physics(unittest.TestCase):
    def test_no_pose_override(self):
        with Session(0) as s:
            self.assertEqual(s.m.neq, 0)
            self.assertEqual(s.m.nmocap, 0)
            with self.assertRaises(ValueError):
                s.advance("warp", 0.3)
            with self.assertRaises(ValueError):
                s.advance("move", 0.3, 0, float("nan"))

    def test_contact(self):
        with Session(0) as s:
            for a in [*press(True), *push(), *pull()]:
                s.advance(*a)
            self.assertEqual(s.g.flags, {"pull", "push"})
            self.assertEqual(s.g.score(), 0)
            self.assertEqual(s.g.end, "playing")

    def test_idle_short(self):
        r = run(lambda card: [("wait", 0.5)], 1)
        self.assertFalse(r["completed"])
        self.assertEqual(r["benchmark_score"], 0)

    def test_same_reset(self):
        with Session(0) as s, Session(0) as t:
            self.assertEqual(s.d.qpos.tolist(), t.d.qpos.tolist())
