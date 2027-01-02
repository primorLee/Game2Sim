import unittest
from importlib.util import find_spec


@unittest.skipUnless(
    all(find_spec(m) for m in ("mujoco", "numpy", "PIL")), "install the pinned simulator"
)
class Control(unittest.TestCase):
    def setUp(self):
        from env.runtime import Run

        self.sim = Run(self.robot(), 120, "test", record=False, profile="nominal")
        self.sim.hand.aligned = True

    def robot(self):
        import json
        from pathlib import Path

        return json.loads((Path(__file__).resolve().parents[1] / "task.json").read_text())[
            "arm_model"
        ]

    def test_roles(self):
        from env.interface import ports
        from env.relay import Team

        t = Team(self.sim)
        with self.assertRaises(PermissionError):
            t.bus.send("C", "move", "up")
        with self.assertRaises(PermissionError):
            t.bus.take("B", "move")
        with self.assertRaises(PermissionError):
            ports(t, "B")[1]("press", "up")
        t.bus.send("A", "code", 1)
        t.bus.clear()
        with self.assertRaises(KeyError):
            t.bus.take("C", "code")

    def test_reset_and_cover(self):
        from env.runtime import Run

        s = self.sim
        other = Run(s.robot, 120, "test", record=False, profile="nominal")
        self.assertEqual(s.start, other.start)
        s.hold(0.2)
        self.assertEqual(s.game.events, [])
        s.open()
        self.assertTrue(s.game.opened)
        self.assertEqual(sum(e["event"] == "lid_open" for e in s.game.events), 1)
        self.assertEqual(other.game.events, [])

    def test_service(self):
        s = self.sim
        s.open()
        s.hold(5)
        before = s.gauge()
        s.select_insert(s.game.layout["bank_right"])  # Isolate the mechanism after calibration.
        s.service()
        self.assertLess(s.gauge(), before)
        self.assertEqual(sum(e["event"] == "returned" for e in s.game.events), 1)
        self.assertEqual(s.game.benchmark_score, 0)

    def test_hold_and_release(self):
        s = self.sim
        s.open()
        n, c = s.game.layout["clues"][0]
        name = s.game.layout["manual_dir"][str(n)][c]
        from env.scene import PADS

        x, y = PADS[name]
        s.move("A", (x, y, 0.15), 0.85)
        s.move("A", (x, y, 0.095), 0.4)
        s.hold(0.65)
        self.assertEqual(s.game.direction, 1)
        self.assertEqual(s.game.strikes, 0)
        s.move("A", (x, y, 0.17), 0.4)
        s.hold(0.15)
        self.assertLess(abs(s.d.joint("key_" + name).qpos[0]), 0.001)

    def test_empty_frame(self):
        import numpy as np
        from env.read_chart import UnreadableCard, read
        from env.read_panel import ObscuredPanel, read_light
        from env.registration import LostTab, sense
        from env.relay import SignalError, centroid

        blank = np.zeros((480, 480, 3), dtype="uint8")
        with self.assertRaises(UnreadableCard):
            read(blank)
        with self.assertRaises(ObscuredPanel):
            read_light(blank)
        with self.assertRaises(SignalError):
            centroid(blank)
        with self.assertRaises(LostTab):
            sense(blank)

    def test_no_helper_can_pin_handle(self):
        # Synthetic detector inputs, including both contact orderings.
        from types import SimpleNamespace

        import numpy as np
        from env.rules import Game

        s = self.sim
        tab = s.m.geom("drift_tab").id
        for role in ("B", "C"):
            fingertip = next(
                i
                for i in range(s.m.ngeom)
                if s.m.geom(i).name.startswith(role + "_tip_") and s.m.geom(i).contype[0]
            )
            for pair in [(tab, fingertip), (fingertip, tab)]:
                sample = SimpleNamespace(
                    qpos=s.d.qpos, ncon=1, time=0.0, contact=SimpleNamespace(geom=np.array([pair]))
                )
                for off in [(), ("operator_only",)]:
                    game = Game(7, off)
                    game.happen("lid_open")
                    s.edges.poll(sample, game)
                    self.assertEqual(game.over, not off)
                    if not off:
                        self.assertEqual(game.events[-1]["event"], "unlicensed_input")
                        self.assertEqual(game.events[-1]["actor"], role)
