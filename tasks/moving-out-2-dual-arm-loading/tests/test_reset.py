"""Paired inputs, reproducible resets, drive limits and separation of cameras."""

import unittest

from env.layout import describe, layout

from .test_detect import HAS_MJ


class TestLayout(unittest.TestCase):
    def test_seeded(self):
        self.assertEqual(layout(5400), layout(5400))
        self.assertNotEqual(layout(5400), layout(5401))
        self.assertFalse(any(describe(i)["problems"] for i in range(5600, 5800)))


@unittest.skipUnless(HAS_MJ, "needs MuJoCo")
class TestPlant(unittest.TestCase):
    def test_same_paths(self):
        import numpy as np

        from env.motion import Request, schedule
        from policies import plans

        a, wa, _, _ = schedule(5400, plans.win(Request))
        b, wb, _, _ = schedule(5400, plans.lose(Request))

        def change(xs):
            return next(t for t, seq in xs.items() if ("R1", "return") in seq)

        i, j = change(wa), change(wb)
        self.assertGreater(j, i)
        np.testing.assert_array_equal(a[:, :12], b[: len(a), :12])
        np.testing.assert_array_equal(a[:i, 12:], b[:i, 12:])
        np.testing.assert_array_equal(a[i:, 12:], b[j : j + len(a) - i, 12:])
        np.testing.assert_array_equal(b[i:j, 12:], np.tile(a[i, 12:], (j - i, 1)))

    def test_independent_reset_and_limits(self):
        import mujoco as mj
        import numpy as np

        from env.control import reset, traction
        from env.motion import Request, schedule
        from env.scene import scene

        m = scene()
        d = mj.MjData(m)
        a = schedule(5400, Request())[0][0]
        reset(m, d, layout(5400)[0], a)
        p = d.qpos.copy()
        traction(d, 0, 16, 1.0, 2.0, 1.0)
        self.assertAlmostEqual(np.linalg.norm(d.ctrl[16:18]), 240.0)
        self.assertEqual(d.ctrl[18], 48.0)
        mj.mj_step(m, d)
        mj.mj_resetData(m, d)
        reset(m, d, layout(5400)[0], a)
        np.testing.assert_array_equal(d.qpos, p)
        self.assertFalse(d.qvel.any())

    def test_camera_mounts(self):
        from env.scene import scene

        m = scene()
        for side in "LR":
            for c, b in [("cam", "cart"), ("wrist", "hand")]:
                self.assertEqual(
                    int(m.cam_bodyid[m.camera(side + c).id]), m.body(side + b).id
                )
        self.assertEqual(m.nu, 22)
        self.assertEqual(m.nq, 59)

    def test_arm_identity_and_caps(self):
        import json
        from pathlib import Path

        from env.arm import MODEL
        from env.scene import scene

        cfg = json.loads(
            (Path(__file__).resolve().parents[1] / "task.json").read_text()
        )
        self.assertEqual(cfg["robot"]["model"], MODEL)
        m = scene()
        for side in "LR":
            base = {"panda": "link0", "iiwa14": "base", "gen3": "base_link"}[MODEL]
            self.assertGreater(m.body(side + base).id, 0)
        self.assertTrue((m.actuator_forcerange[:7, 1] > 0).all())
        self.assertLess(m.actuator_forcerange[6, 1], 25)

    def test_no_push_holds_both_routes_before_event_deduplication(self):
        import numpy as np

        from env.motion import Request, routes, schedule
        from policies import plans

        seed = 5400
        baseline, normal, _, _ = schedule(seed, plans.win(Request))
        control, omitted, _, _ = schedule(seed, plans.no_push(Request))
        for i, (_, parts) in enumerate(routes(seed)):
            phases = parts[0][2]
            a, b = phases["line_up"][0], phases["raise"][1]
            arm = slice(12 * i, 12 * (i + 1))
            expected = baseline[:, arm].copy()
            self.assertGreater(np.ptp(expected[a:b, :7], axis=0).max(), 0.1)
            expected[a:b] = expected[a]
            np.testing.assert_array_equal(control[:, arm], expected)
        self.assertEqual(sum(e.count(("cabinet", "push")) for e in normal.values()), 1)
        self.assertEqual(omitted, {k: v for k, v in normal.items() if not a <= k < b})
        # The route cache must still produce a normal joint push afterwards.
        np.testing.assert_array_equal(schedule(seed, Request())[0], baseline)
