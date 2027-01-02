"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.trial import Task

        first, second = (str(Task(3).start) for _ in range(2))
        self.assertEqual(first, second)

    def test_standing_still_moves_no_lead(self):
        from env.trial import Task

        task = Task(0)
        for _ in range(500):       # 5 s
            task.skills.tick()
        self.assertEqual(task.game.events, [])
        self.assertTrue(all(task.sim.lead_lift(k, w) < 0.002 for k, w in task.sim.leads))

    def test_one_pull_cuts_one_lead(self):
        from env import layout as L
        from env.trial import Task

        task = Task(0)
        task.skills.go(L.stand_at(0))
        p = task.layout["modules"][0]["positions"][1]
        task.skills.pull(0, p)
        cut = [e for e in task.game.events if e["event"] == "wire_pulled"]
        self.assertEqual([(e["module"], e["wire"]) for e in cut], [(1, 2)])


if __name__ == "__main__":
    unittest.main()
