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
        from env.detect import Hearth
        from env.pipeline.agent import Player
        from env.rules import Game

        self.s = Hearth(KEY, 27, Game())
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

    def test_public_readings_are_copies(self):
        s = self.s
        self.assertIn("boar", self.p.instruction)
        h = self.p.sensors()["hud"]
        h["heat"]["B1"] = 10000
        h["state"]["B2"] = "coal"
        h["bays"].clear()
        self.assertEqual(s.game.heat["B1"], 0)
        self.assertEqual(s.game.state["B2"], "raw")
        self.assertFalse(
            {"contacts", "held", "seed", "columns", "poses", "layout"}.intersection(h)
        )

    def test_model_and_payload(self):
        import mujoco as mj
        import numpy as np

        from env.cuts import MASSES
        from env.layout import PORTIONS

        s = self.s
        m = s.m
        self.assertEqual(m.opt.timestep, 0.002)
        self.assertEqual(m.opt.gravity[2], -9.81)
        self.assertFalse(np.any(m.eq_type == mj.mjtEq.mjEQ_WELD))
        self.assertEqual(m.joint("wood_joint").type[0], mj.mjtJoint.mjJNT_FREE)
        self.assertTrue(m.actuator_ctrllimited.all())
        self.assertTrue((m.geom_contype[s.robot.tip_ids] > 0).all())
        self.assertTrue(s.left and s.right and s.left.isdisjoint(s.right))
        self.assertEqual(m.nflex, 5)
        for i, n in enumerate(PORTIONS):
            self.assertEqual(m.flex_elemnum[i], 48)
            self.assertEqual(m.flex_vertnum[i], 27)
            self.assertEqual(m.flex_nodenum[i], 8)
            ids = m.flex_nodebodyid[i * 8 : i * 8 + 8]
            self.assertTrue(np.all(m.body_jntnum[ids] == 3))
            self.assertAlmostEqual(m.body_mass[ids].sum(), MASSES[n[0]], places=5)
            self.assertGreater(int(m.flex_contype[i]), 0)
            self.assertGreater(m.flex_radius[i], 0)

    def test_repeatable_reset_and_no_spontaneous_progress(self):
        import numpy as np

        from env.detect import Hearth
        from env.rules import Game

        s = self.s
        t = Hearth(KEY, 27, Game())
        self.addCleanup(t.close)
        self.assertTrue(np.array_equal(s.d.qpos, t.d.qpos))
        self.assertEqual(s.cfg, t.cfg)
        initial = s.positions()
        self.p.hold(0.75)
        self.assertFalse(s.game.lifted or s.opened or s.pressed or s.game.fire)
        self.assertLess(np.abs(s.positions() - initial).max(), 0.0025)
        self.assertEqual(s.game.score, 0)
        for name in s.bodies:
            self.assertTrue(s.contacts[name])

    def test_direct_placement_is_not_a_push(self):
        import mujoco as mj

        from env.layout import FIRE
        from env.pipeline.hardware import DECK

        s = self.s
        s.game.carry("wood")
        s.opened = True
        for y in (-0.405, -0.581):
            joint = s.d.joint("wood_joint")
            joint.qpos[:3] = [FIRE, y, DECK + 0.0245]
            joint.qvel[:] = 0
            mj.mj_forward(s.m, s.d)
            self.p.hold(0.18)
        self.assertFalse(s.pushed)
        self.assertFalse(s.game.ready or s.game.fire)

    def fixture(self, name, goal, height):
        """Translate all eight unconstrained nodes to set up a detector test."""
        import mujoco as mj
        import numpy as np

        from env.layout import PORTIONS
        from env.pipeline.hardware import DECK

        s = self.s
        idx = PORTIONS.index(name)
        delta = np.array([*goal, DECK + height + s.half_height(name) + 0.0005]) - s.at(name)
        for node in s.m.flex_nodebodyid[idx * 8 : idx * 8 + 8]:
            j = s.m.body_jntadr[node]
            adr = s.m.jnt_qposadr[j]
            off = s.m.jnt_dofadr[j]
            s.d.qpos[adr : adr + 3] += delta
            s.d.qvel[off : off + 3] = 0
        mj.mj_forward(s.m, s.d)

    def test_heat_requires_a_lit_bay_and_pauses_on_lift(self):
        from env.layout import BAYS, GRATE, PLATE, SERVE

        s = self.s
        self.fixture("B1", BAYS[1], GRATE)
        self.p.hold(0.2)
        self.assertEqual(s.game.heat["B1"], 0)
        s.game.fire = True
        self.p.hold(0.4)
        self.assertEqual(s.game.heat["B1"], 40)
        self.assertEqual(s.game.active, {"B1": 1})
        self.fixture("B1", SERVE[1], PLATE)
        self.p.hold(0.51)
        self.assertEqual(s.game.heat["B1"], 40)
        self.assertFalse(s.game.active or s.game.on_tray)

    def test_only_quiet_tray_contact_after_carry_counts(self):
        from env.layout import BAYS, GRATE, PLATE, SERVE

        s = self.s
        s.game.carry("L1")
        s.game.state["L1"] = "cooked"
        self.fixture("L1", SERVE[2], PLATE)
        self.p.hold(0.32)
        self.assertEqual(s.game.score, 0)
        self.p.hold(0.24)
        self.assertEqual(s.game.score, 1)
        self.fixture("L1", BAYS[3], GRATE)
        self.p.hold(0.12)
        self.assertEqual(s.game.score, 0)
        self.assertTrue(any(e["event"] == "removed" for e in s.game.events))

    def test_visual_contact_presets(self):
        from surface_check import compare

        for n in ("wood", "B1", "B2", "L1", "L2", "L3"):
            with self.subTest(n=n):
                s = compare(n, n=180)
                self.assertLess(s["max_mm"], 0.003 * 1000)
                self.assertLess(s["max_grip_mm"], 1.2)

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
        self.assertFalse(s.game.fire)

    def test_dropped_transport_is_terminal(self):
        from env.pipeline.session import End

        self.s.in_transit = "L1"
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
            self.assertEqual(t.frames["vertices"].shape, (6, 135, 3))
            self.assertEqual(t.frames["flex"].shape[1], 6)
            np.testing.assert_allclose(
                self.s.d.flexvert_xpos, t.data("vertices", -1), atol=1e-6
            )
