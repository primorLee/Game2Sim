import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from env.layout import direction
from env.trial import describe
from env.variant import ROBOT
from fetch_models import FOLDERS


class Layout(unittest.TestCase):
    def test_reset(self):
        self.assertEqual(describe(31), describe(31))
        self.assertNotEqual(describe(31), describe(21))
        self.assertEqual({direction(i) for i in range(160)}, {-1, 1})
        for i in range(160):
            self.assertFalse(describe(i)["problems"])


@unittest.skipUnless(
    find_spec("mujoco")
    and all(
        (Path(__file__).resolve().parents[1] / "downloads" / k / "assets").is_dir()
        for k in FOLDERS[ROBOT]
    ),
    "install the simulator and robot models to run dynamics",
)
class Physical(unittest.TestCase):
    def test_physical_reset(self):
        from env.scene import model
        from env.trial import reset

        for seed in [0, 3]:
            m = model(direction(seed))
            a, b = reset(m, seed), reset(m, seed)
            self.assertTrue((a.qpos == b.qpos).all())
            self.assertTrue((b.qvel == 0).all())

    def play(self):
        from env.trial import run

        def policy(obs):
            return ("press",) if obs["total"] is None else ("bank", 9)

        with TemporaryDirectory() as tmp:
            return run(policy, 7, faces=[(4, 5)], archive=Path(tmp) / "test.npz")

    def test_roll_flip_confirm(self):
        r = self.play()
        self.assertEqual(r["source_score"], 36)
        self.assertEqual(
            [e["event"] for e in r["events"] if e["event"] != "tool"],
            ["press", "roll", "flip", "pull", "close", "press", "rolls_exhausted"],
        )

    def test_omitting_any_motion_cannot_score(self):
        for action in ("press", "flip", "pull"):
            with (
                self.subTest(action=action),
                patch("env.control.Motor." + action, lambda *args: None),
            ):
                r = self.play()
                self.assertEqual(r["source_score"], 45)
                self.assertEqual(r["notes"], "missed_" + action)
