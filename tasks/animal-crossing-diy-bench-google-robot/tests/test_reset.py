"""MuJoCo reset and Session checks for Animal Crossing DIY bench. Skipped when mujoco is absent."""

import math
import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_same_seed_gives_same_start(self):
        from env.world import IslandWorld

        w1 = IslandWorld(seed=0)
        w2 = IslandWorld(seed=0)
        self.assertEqual(w1.start_state(), w2.start_state())
        w1.close()
        w2.close()

    def test_idle_items_stay_still_for_five_seconds(self):
        from env.world import IslandWorld

        w = IslandWorld(seed=0)
        start = w.start_state()
        for _ in w.wait_s(5.0, label="idle"):
            pass
        end = w.start_state()
        for name, p0 in start["items"].items():
            self.assertLess(math.dist(p0, end["items"][name]), 0.003, f"{name} drifted")
        self.assertEqual(w.game.score, 0)
        self.assertFalse(w.game.over)
        w.close()

    def test_session_returns_images_and_hud(self):
        import os

        os.environ.setdefault("MUJOCO_GL", "osmesa")
        from env.trial import Session

        with Session(seed=0) as sess:
            obs = sess.observation(width=160, height=120)
            self.assertEqual(obs["overview_rgb"].shape, (120, 160, 3))
            self.assertEqual(obs["head_rgb"].shape, (120, 160, 3))
            self.assertEqual(obs["wrist_rgb"].shape, (120, 160, 3))
            self.assertEqual(obs["hud"]["outcome"], "playing")


if __name__ == "__main__":
    unittest.main()
