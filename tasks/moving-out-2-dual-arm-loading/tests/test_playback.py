"""The camera model may decorate the scene. It cannot change a contact surface."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from .test_detect import HAS_MJ


@unittest.skipUnless(HAS_MJ, "needs MuJoCo")
class TestPlayback(unittest.TestCase):
    def test_render_geometry(self):
        import numpy as np

        from env.scene import scene

        a, b = scene(), scene(True)
        for key in (
            "body_mass",
            "body_inertia",
            "cam_pos",
            "cam_quat",
            "jnt_range",
            "actuator_forcerange",
        ):
            np.testing.assert_array_equal(getattr(a, key), getattr(b, key))
        i, j = [np.flatnonzero(m.geom_contype | m.geom_conaffinity) for m in (a, b)]
        for key in (
            "geom_bodyid",
            "geom_size",
            "geom_pos",
            "geom_quat",
            "geom_contype",
            "geom_conaffinity",
            "geom_friction",
        ):
            np.testing.assert_array_equal(getattr(a, key)[i], getattr(b, key)[j])

    def test_interrupted_driver(self):
        import json

        import numpy as np

        from env import record, trial
        from env.control import command

        with TemporaryDirectory() as folder, patch.object(record, "ROOT", Path(folder)):
            steps = 0

            def stop(*args, **kwargs):
                nonlocal steps
                steps += 1
                if steps == 231:
                    raise RuntimeError("test interruption")
                command(*args, **kwargs)

            with (
                patch("env.control.command", stop),
                self.assertRaisesRegex(RuntimeError, "test interruption"),
            ):
                trial.run("nothing", 5400, ())
            with np.load(Path(folder) / "nothing-5400-on.npz", allow_pickle=False) as z:
                self.assertTrue(json.loads(str(z["meta"]))["interrupted"])
                self.assertEqual(z["k"].tolist(), [0, 25, 50])

    @unittest.skipUnless(
        os.environ.get("BAY_CAMERA_TEST") == "1", "optional offscreen GL test"
    )
    def test_observer(self):
        import numpy as np

        from env.tools import VIEWS, stay
        from env.trial import simulate

        calls = []

        def driver(obs):
            self.assertEqual(
                set(obs),
                {"rgb", "qpos", "qvel", "instruction", "seconds_left", "score"},
            )
            self.assertEqual(set(obs["rgb"]), set(VIEWS))
            for rgb in obs["rgb"].values():
                self.assertEqual(rgb.shape, (320, 480, 3))
                self.assertGreater(np.std(rgb), 3.0)
            self.assertEqual(obs["qpos"].shape, (24,))
            calls.append(obs["seconds_left"])
            if len(calls) == 3:
                raise RuntimeError("end camera sample")
            return stay(obs)

        with self.assertRaisesRegex(RuntimeError, "end camera sample"):
            simulate("nothing", 5400, feedback=driver, record=False)
        self.assertEqual(calls, [75.0, 74.9, 74.8])
