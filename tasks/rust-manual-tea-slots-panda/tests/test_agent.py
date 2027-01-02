import importlib.util
import os
import unittest

from env.bootstrap import DEFAULT
from env.layout import layout
from env.rules import Game
from env.trial import run

installed = bool(
    (DEFAULT.exists() or os.getenv("PHYS_LADDER"))
    and importlib.util.find_spec("mujoco")
)


@unittest.skipUnless(installed, "needs local simulation dependencies")
class Interface(unittest.TestCase):
    def test_tools(self):
        def check(t):
            self.assertEqual(
                t._fields,
                (
                    "observe",
                    "move",
                    "pick_place",
                    "open_lid",
                    "select",
                    "press",
                    "wait",
                ),
            )
            with self.assertRaises(ValueError):
                t.move(0.21, 0.1, 0.10, 0.15)
            with self.assertRaises(ValueError):
                t.pick_place(0.21, 0.1, 0)
            with self.assertRaises(ValueError):
                t.wait(-1)
            with self.assertRaises(ValueError):
                t.observe("debug")
            t.press()

        result = run(check, 3)
        self.assertEqual(result["events"][-1]["event"], "invalid_press")
        self.assertEqual(result["benchmark_score"], 0)
        self.assertEqual(result["events"][-1]["reason"], "lid_closed")

    def test_wrong_dial(self):
        def wrong(tools):
            tools.open_lid()
            tools.select("wood")
            tools.press()

        result = run(wrong, 0, ("slot_order",))
        self.assertEqual(result["events"][-1]["reason"], "wrong_selection")
        self.assertEqual(result["source_score"], 0)

    @unittest.skipUnless(os.getenv("R5_RENDER_TESTS") == "1", "requires OpenGL")
    def test_pixels(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory

        import mujoco as mj
        import numpy as np

        from env.agent import tools
        from env.physics import Bench
        from env.record import Record
        from env.scene import build
        from replay_view import reader

        L = layout(0)
        with TemporaryDirectory() as temp:
            recording = Record(temp, "test", 0)
            try:
                robot = Bench(
                    L, Game(request=L["request"], colors=L["colors"]), recording
                )
                with tools(robot) as api:
                    for camera in ("bench", "overhead", "wrist"):
                        before = api.observe(camera)
                        self.assertEqual(before["rgb"].shape, (360, 640, 3))
                        self.assertEqual(
                            set(before),
                            {
                                "rgb",
                                "request",
                                "recipe",
                                "seconds",
                                "seconds_left",
                                "benchmark_score",
                                "score",
                                "done",
                                "joints",
                            },
                        )
                    pose0 = (
                        robot.d.cam("wrist").xpos.copy(),
                        robot.d.cam("wrist").xmat.copy(),
                    )
                    api.move(0.205, -0.084, 0.136, 0.069)
                    api.wait(round(1 - robot.game.seconds % 1, 2))
                    after = api.observe("wrist")
                    pose1 = (
                        robot.d.cam("wrist").xpos.copy(),
                        robot.d.cam("wrist").xmat.copy(),
                    )
            finally:
                recording.close()
            rows = reader(Path(temp) / "test-0.jsonl.gz")
        self.assertFalse(np.array_equal(before["rgb"], after["rgb"]))
        model = build(L)
        state = mj.MjData(model)
        with mj.Renderer(model, 360, 640) as renderer:
            for obs, pose in ((before, pose0), (after, pose1)):
                row = next(r for r in rows if r["t"] == obs["seconds"])
                state.qpos[:] = row["q"]
                mj.mj_forward(model, state)
                renderer.update_scene(state, camera="wrist")
                cam = state.cam("wrist")
                np.testing.assert_array_equal(cam.xpos, pose[0])
                np.testing.assert_array_equal(cam.xmat, pose[1])
                # Rasterisation can differ slightly across independent OpenGL contexts.
                err = np.abs(renderer.render().astype(int) - obs["rgb"])
                # Bound both isolated channel rounding and aggregate error.
                self.assertLessEqual(err.max(), 5)
                self.assertLessEqual(np.count_nonzero(err > 3), 64)
                self.assertLess(err.mean(), 0.01)

    @unittest.skipUnless(os.getenv("R5_RENDER_TESTS") == "1", "requires OpenGL")
    def test_rgb_policy(self):
        for seed in (0, 1):
            self.assertTrue(run("rgb", seed)["completed"])
