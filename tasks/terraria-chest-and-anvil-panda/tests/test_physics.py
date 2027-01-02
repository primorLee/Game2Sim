"""Short tests against the actual model when installed. No network access."""

import importlib.util
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
KEY = json.loads((ROOT / "env/variant.json").read_text())["model"]
ASSET = json.loads((ROOT / "env/robots.json").read_text())[KEY]
HAS_MODEL = all(
    (ROOT / "downloads" / ASSET["directory"] / name).is_file() for name in ASSET["files"]
)
HAS_SIM = importlib.util.find_spec("mujoco") and importlib.util.find_spec("numpy")


@unittest.skipUnless(
    HAS_MODEL and HAS_SIM, "Install MuJoCo and run fetch_assets.py --robot-only"
)
class ContactTests(unittest.TestCase):
    def setUp(self):
        from env.detect import Forge
        from env.pipeline.agent import Player
        from env.rules import Game

        self.s = Forge(KEY, 27, Game())
        self.p = Player(self.s)
        self.addCleanup(self.s.close)

    def test_input_validation_and_sensor_isolation(self):
        import numpy as np

        s, p = self.s, self.p
        with self.assertRaises(ValueError):
            p.step([0])
        with self.assertRaises(ValueError):
            p.step([float("inf")] * s.m.nu)
        with self.assertRaises(ValueError):
            p.hold(-0.5)
        with self.assertRaises(ValueError):
            p.ramp(0.1, p.limits[:, 1] + 1)
        with self.assertRaises(ValueError):
            p.sensors(view="director")
        self.assertEqual(s.game.ticks, 0)
        data = p.sensors()
        self.assertEqual(len(data["joints"]), s.nq)
        self.assertLess(s.nq, s.m.nq)
        self.assertNotIn("objects", data)
        self.assertNotIn("events", data)
        data["joints"][:] = 10
        data["controls"][:] = 1000
        self.assertTrue(np.all(s.d.ctrl < 1000))
        self.assertFalse(np.all(s.d.qpos[: s.nq] == 10))
        self.p.ramp(0.05, self.s.d.ctrl.copy())
        self.assertEqual(s.game.ticks, 5)

    def test_bench_readings_are_public_quantities(self):
        s = self.s
        self.assertIn("teal strip", self.p.instruction)
        s.desk.update(("wood1", "wood2", "Pb1", "Fe5", "Fe2"))
        bench = self.p.sensors()["hud"]["workbench"]
        self.assertEqual(bench, {"wood": 8, "Fe": 2, "Pb": 1})
        self.assertFalse(any(n in bench for n in s.bodies))
        bench.clear()
        self.assertEqual(self.p.sensors()["hud"]["workbench"]["wood"], 8)

    def test_actuator_and_model_integrity(self):
        import mujoco as mj
        import numpy as np

        s = self.s
        self.assertEqual(s.m.opt.timestep, 0.002)
        self.assertEqual(s.m.opt.gravity[2], -9.81)
        self.assertFalse(np.any(s.m.eq_type == mj.mjtEq.mjEQ_WELD))
        for n, b in s.bodies.items():
            self.assertGreater(s.m.body_mass[b.id], 0.08)
            self.assertEqual(s.m.joint(n + "_joint").type[0], mj.mjtJoint.mjJNT_FREE)
            self.assertGreater(sum(g == n for g in s.owners.values()), 0)
        self.assertTrue(s.left and s.right and s.left.isdisjoint(s.right))
        self.assertTrue(s.m.actuator_ctrllimited.all())
        self.assertTrue((s.m.geom_contype[s.robot.tip_ids] > 0).all())

    def test_no_input_no_progress_and_repeatable_reset(self):
        import numpy as np

        from env.detect import Forge
        from env.rules import Game

        s = self.s
        t = Forge(KEY, 27, Game())
        self.assertTrue(np.array_equal(s.d.qpos, t.d.qpos))
        self.assertEqual(s.cfg, t.cfg)
        self.p.hold(0.8)
        self.assertEqual(s.game.score, 0)
        self.assertFalse(s.game.lifted)
        self.assertFalse(s.opened)
        self.assertFalse(s.pressed)
        self.assertFalse(s.desk)
        self.assertTrue(all(s.contact_names(n) for n in s.game.live))

    def test_only_sustained_quiet_upright_unsupported_by_hand_counts(self):
        import mujoco as mj
        import numpy as np

        from env.layout import HALF
        from env.pipeline.hardware import DECK
        from env.rules import STABLE

        s = self.s
        # A reset fixture, independent of policy controls.
        n = "Fe1"
        joint = s.d.joint(n + "_joint")
        joint.qpos[:3] = [0.13, -0.394, DECK + HALF[n][2] + 0.00035]
        mj.mj_forward(s.m, s.d)
        self.p.hold(0.12)
        self.assertLess(s.still[n], STABLE)
        self.assertNotIn(n, s.desk)
        self.p.hold(0.40)
        self.assertIn(n, s.desk)
        self.assertEqual(s.game.score, 0)
        g = next(i for i, v in s.owners.items() if v == n)
        for pair in (
            [(g, s.bench), (g, next(iter(s.left)))],
            [],
            [(g, s.bench), (g, s.button)],
        ):
            s.still[n] = STABLE
            s.observe(pair, set(), False)
            self.assertNotIn(n, s.desk)
        joint.qpos[3:] = [0, 1, 0, 0]
        mj.mj_forward(s.m, s.d)
        s.still[n] = STABLE
        s.observe([(g, s.bench)], set(), False)
        self.assertNotIn(n, s.desk)
        self.assertTrue(np.isfinite(s.d.qpos).all())

    def test_cannot_smelt_by_placing_or_by_naming_a_command(self):
        import mujoco as mj

        from env.layout import FIRE, HALF
        from env.pipeline.hardware import DECK

        s = self.s
        n = "ore2"
        s.opened = True
        s.game.carry(n)
        s.d.joint(n + "_joint").qpos[:3] = [FIRE, -0.581, DECK + HALF[n][2] + 0.00035]
        mj.mj_forward(s.m, s.d)
        cmd = s.d.ctrl.copy()
        for _ in range(60):
            s.step(cmd, "Push into the furnace")
        self.assertFalse(s.pushed)
        self.assertEqual(s.game.score, 0)

    def test_real_rail_button_and_return_spring(self):
        from env.layout import DRAWER, PRESS
        from env.pipeline.session import Controller

        s = self.s
        c = Controller(s)
        c.pull(DRAWER)
        c.press(PRESS)
        self.assertTrue(s.opened)
        self.assertGreater(s.drawer[0], 0.10)
        self.assertLess(abs(s.plunger[0]), 0.009)
        self.assertEqual(s.game.score, 0)
        events = [e["event"] for e in s.game.events]
        self.assertEqual(events.count("pull"), 1)
        self.assertEqual(events.count("press"), 1)

    def test_dropped_transport_is_terminal(self):
        from env.pipeline.session import End

        self.s.in_transit = "ore1"
        with self.assertRaises(End):
            self.p.hold(0.1)
        self.assertEqual(self.s.game.reason, "transport_failed")
        self.assertEqual(self.s.game.events[-2]["event"], "lost_grip")

    def test_recording_includes_between_frame_endpoints(self):
        import numpy as np

        from env.pipeline.tape import Tape

        with TemporaryDirectory() as folder, patch.dict("os.environ", TRIAL_RECORDINGS=folder):
            self.s.begin("nothing", ())
            self.p.hold(0.21)
            self.s.game.end("unfinished")
            self.s.close()
            t = Tape(Path(folder) / "nothing-27.npz")
            self.assertEqual(t.ticks.tolist(), [0, 5, 10, 15, 20, 21])
            self.assertEqual(t.meta["events"][-1]["event"], "unfinished")
            self.assertGreater(len(t.contacts(4)[0]), 0)
            frames = self.s.d.geom_xpos.copy()
            t.restore(self.s, -1)
            np.testing.assert_allclose(self.s.d.geom_xpos, frames, atol=3e-6)
            self.assertEqual(t.hud[-1]["clock"], 0.21)
