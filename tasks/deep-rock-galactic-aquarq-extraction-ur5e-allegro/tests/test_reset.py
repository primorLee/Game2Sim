"""MuJoCo environment reset determinism and 60-second idle stability tests.

Skips cleanly when `mujoco` is not installed (pure-Python `-S` check on GitHub),
and runs with zero skips whenever the simulator environment is present.
"""

from __future__ import annotations

import json
import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self) -> None:
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import AquarqExtractionEnv

        s1 = AquarqExtractionEnv(make_layout(0), Game())
        d1 = json.dumps(s1.start_state, sort_keys=True)
        s1.close()

        s2 = AquarqExtractionEnv(make_layout(0), Game())
        d2 = json.dumps(s2.start_state, sort_keys=True)
        s2.close()

        self.assertEqual(d1, d2)

        # Switching glyphid_patrol off must preserve the exact same start_state digest
        s3 = AquarqExtractionEnv(make_layout(0), Game(off=("glyphid_patrol",)))
        d3 = json.dumps(s3.start_state, sort_keys=True)
        s3.close()
        self.assertEqual(d1, d3)

    def test_idle_stability_for_60_seconds(self) -> None:
        """Let the cavern stand idle for 60 simulated seconds: nothing may move, fall, score, or spot."""
        import numpy as np
        from env.layout import make_layout
        from env.rules import Game
        from env.sim import AquarqExtractionEnv

        layout = make_layout(0)
        game = Game()
        env = AquarqExtractionEnv(layout, game)
        try:
            init_robot = env.robot_xy()
            init_aq = {a["name"]: env.aquarq_pos(a["name"]).copy() for a in layout["aquarqs"]}
            env.wait_seconds(60.0, label="test:idle_60s")

            self.assertFalse(game.over, f"Idle robot ended early: {game.end_reason}")
            self.assertFalse(game.spotted)
            self.assertEqual(game.score, 0.0)
            self.assertEqual(game.trace, [], f"Unexpected events during 60s idle: {game.trace}")
            self.assertLess(env.button_depth(), 0.010, "Launch button sagged under gravity")

            end_robot = env.robot_xy()
            self.assertLess(float(np.hypot(end_robot[0] - init_robot[0], end_robot[1] - init_robot[1])), 0.01)
            for name, p0 in init_aq.items():
                p1 = env.aquarq_pos(name)
                drift = float(np.linalg.norm(p1 - p0))
                self.assertLess(drift, 0.015, f"{name} drifted {drift:.4f} m while idle")
        finally:
            env.close()


if __name__ == "__main__":
    unittest.main()
