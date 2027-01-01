from importlib.util import find_spec
import unittest

from env.fetch import MODEL
from env.scene import describe


class Layout(unittest.TestCase):
    def test_layouts(self):
        starts = set()
        for seed in range(160):
            row = describe(seed)
            self.assertFalse(row["problems"])
            self.assertEqual(row, describe(seed))
            starts.add(str(row["layout"]))
        self.assertEqual(len(starts), 160)


@unittest.skipUnless(
    find_spec("mujoco") and MODEL.exists(), "install MuJoCo and fetch the G1"
)
class Reset(unittest.TestCase):
    def test_idle_and_repeat(self):
        import numpy as np
        from env.body import REST, reset, step
        from env.scene import station

        m, d = reset(station(70))
        self.assertEqual(m.nu, 29)
        np.testing.assert_array_equal(d.qpos, reset(station(70))[1].qpos)
        for i in range(60000):
            step(m, d, REST)
            if i % 100 == 0:
                self.assertLess(np.linalg.norm(d.qpos[:2]), 0.02)
                self.assertGreater(d.qpos[2], 0.77)
                self.assertEqual(max(abs(d.qpos[36:])), 0)

    def test_shortcuts(self):
        from env.trial import run

        self.assertTrue(run("shortcut", 70, ["head_gate"])["completed"])
        self.assertEqual(run("nothing", 70)["events"][-1]["event"], "miss")
