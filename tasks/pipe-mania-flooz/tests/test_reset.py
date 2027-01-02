"""The environment itself. Needs MuJoCo and the Panda in downloads/. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec

from env import world as W

HAVE = find_spec("mujoco") is not None and (W.PANDA / "panda.xml").exists()


@unittest.skipUnless(HAVE, "needs mujoco and python env/fetch_assets.py")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.trial import Task

        first, second = (str(Task(3).start) for _ in range(2))
        self.assertEqual(first, second)

    def test_nothing_moves_or_scores_before_the_flooz_starts(self):
        from env.trial import Task

        task = Task(0)
        sim = task.sim
        start = {n: sim.tile_pos(n) for n in task.names}
        for _ in range(1000):      # 10 s, within the countdown
            task.skills.tick()
        for n in task.names:
            self.assertLess(max(abs(a - b) for a, b in zip(sim.tile_pos(n), start[n])), 0.002, n)
        self.assertEqual(task.game.events, [])
        self.assertEqual(task.game.score, 0)


if __name__ == "__main__":
    unittest.main()
