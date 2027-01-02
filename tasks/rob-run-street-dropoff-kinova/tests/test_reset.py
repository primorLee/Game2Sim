"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.trial import run

        first, second = (str(run("win", 100)["start"]) for _ in range(2))
        self.assertEqual(first, second)

    def test_nothing_moves_when_the_robot_does_nothing(self):
        from env.sim import Sim

        sim = Sim(100)
        body = sim.model.body("crate0").id
        before = sim.data.xpos[body].copy()
        for _ in range(100):  # 2 s
            sim.step()
        moved = float(sum((sim.data.xpos[body][i] - before[i]) ** 2 for i in range(3)) ** 0.5)
        self.assertLess(moved, 0.005)
        self.assertEqual(sim.game.score, 0.0)
        self.assertEqual(sim.game.events, [])


if __name__ == "__main__":
    unittest.main()
