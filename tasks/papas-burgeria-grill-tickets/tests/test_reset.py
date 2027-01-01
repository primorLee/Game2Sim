"""MuJoCo environment checks. Skipped cleanly when mujoco is not installed (GitHub Check)."""

import math
import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_same_seed_gives_same_start(self):
        from env.world import BurgeriaWorld

        w1 = BurgeriaWorld(seed=0)
        w2 = BurgeriaWorld(seed=0)
        self.assertEqual(w1.start_state(), w2.start_state())
        w1.close()
        w2.close()

    def test_idle_world_stays_still_for_ten_seconds(self):
        from env.world import BurgeriaWorld

        w = BurgeriaWorld(seed=0)
        start = w.start_state()
        for _ in w.wait_s(10.0, label="idle"):
            pass
        end = w.start_state()
        for name, p0 in start["items"].items():
            p1 = end["items"][name]
            self.assertLess(math.dist(p0, p1), 0.003, f"{name} drifted")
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
            obs2 = sess.act("wait", 0.2)
            self.assertGreater(obs2["hud"]["seconds"], 0.15)


if __name__ == "__main__":
    unittest.main()
