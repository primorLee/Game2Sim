"""Extra tests for an installation with MuJoCo. No graphics device needed."""

import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path


@unittest.skipUnless(find_spec("mujoco") and find_spec("numpy"), "needs the task requirements")
class Physics(unittest.TestCase):
    def test_settle_and_wait(self):
        import numpy as np

        from env.station import Station

        a, b = Station(4, record=False), Station(4, record=False)
        self.assertEqual(a.start, b.start)
        before = a.d.qpos.copy()
        a.wait(60.0)
        self.assertFalse(a.game.events)
        self.assertEqual(a.game.score, 0)
        self.assertLess(np.max(np.abs(a.d.qpos[9:] - before[9:])), 0.0002)
        self.assertLess(np.max(np.abs(a.d.qvel[9:])), 0.001)

    def test_public_interface(self):
        from env.station import Station, Tools

        s = Station(4, record=False)
        t = Tools(s)
        for attr in ("setup", "seed", "d", "game", "reference_layout"):
            self.assertFalse(hasattr(t, attr))
        with self.assertRaises(ValueError):
            t.observe("action")
        with self.assertRaises(ValueError):
            t.move([0.0, 0.0, 0.01], 0.05)
        with self.assertRaises(ValueError):
            t.wait(-0.1)

    def test_one_grasp_and_recording(self):
        import numpy as np

        from env.station import Station

        s = Station(5)
        s.transfer(s.setup["sources"][0], s.setup["cells"][0])
        events = [e["event"] for e in s.game.events]
        self.assertEqual(events, ["grasp", "lifted", "release", "placed"])
        self.assertEqual(s.game.board, {0: 0})
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "one.npz"
            s.recorder.save(dest, s.game, "probe", 5)
            with np.load(dest, allow_pickle=False) as data:
                self.assertTrue(np.all(np.diff(data["t"]) > 0))
                self.assertGreater(len(data["t"]), 80)
                self.assertEqual(len(data["contact_offsets"]), len(data["t"]) + 1)
                self.assertEqual(data["contact_offsets"][-1], len(data["contacts"]))
                self.assertEqual(data["xpos"].shape[1], s.m.nbody)
                self.assertTrue(np.isfinite(data["qpos"]).all())
                self.assertEqual(data["cameras"].shape, (len(data["t"]), 3, 10))
                self.assertTrue(data["held"][:, 0].any())
                self.assertFalse(data["held"][-1, :].any())
                idx = s.m.body("object0").id
                np.testing.assert_allclose(data["xpos"][-1, idx], s.d.xpos[idx], atol=2e-4)

    def test_hover_is_not_a_press(self):
        from env.station import Station

        s = Station(4, record=False)
        x, y, z = s.setup["buttons"][0]
        s.move((x, y, 0.20), 0.006, 1.0)
        s.move((x, y, z + 0.026), 0.006, 1.0)
        s.wait(0.3)
        self.assertFalse(s.game.events)
        s.press(s.setup["buttons"][0])
        self.assertIn(s.game.events[0]["event"], ["bell", "incomplete_start"])
        self.assertGreaterEqual(s.game.events[0]["stroke_mm"], 6.0)
