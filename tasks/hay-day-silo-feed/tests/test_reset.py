import unittest
from importlib.util import find_spec
from pathlib import Path

HAS_MODEL = (
    Path(__file__).resolve().parents[1] / "downloads/franka_emika_panda/panda.xml"
).is_file()


@unittest.skipUnless(
    find_spec("mujoco") and HAS_MODEL, "needs MuJoCo and fetched Panda"
)
class Reset(unittest.TestCase):
    def test_stand_and_reset(self):
        import numpy as np

        from env.layout import layout
        from env.sim import Sim, Tools

        a = Sim(layout(12))
        b = Sim(layout(12))
        self.assertEqual(a.start, b.start)
        start = a.d.qpos.copy()
        Tools(a).wait(60)
        self.assertEqual(a.game.queued, 0)
        self.assertFalse(a.game.end)
        self.assertEqual(len(a.game.events), 1)
        self.assertLess(np.max(abs(a.d.qpos[10:] - start[10:])), 0.001)

    def test_shortcut_is_live(self):
        from env.trial import run

        r = run("shortcut", 17, ("release",))
        self.assertTrue(r["completed"])
        self.assertIn("unreleased_credit", [e["event"] for e in r["events"]])
