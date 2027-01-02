"""Needs MuJoCo and the Panda in downloads/. The start of a round, and the tools for a model."""

import importlib.util
import os
import unittest

from env import world as W

os.environ.setdefault("MUJOCO_GL", "egl")
HAVE = importlib.util.find_spec("mujoco") is not None and (W.PANDA / "panda.xml").exists()


@unittest.skipUnless(HAVE, "needs mujoco and python env/fetch_assets.py")
class Simulated(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.trial import Task

        self.assertEqual(str(Task(3).start), str(Task(3).start))

    def test_nothing_moves_or_scores_while_nobody_acts(self):
        from env.trial import Task

        for seed in (0, 7):
            task = Task(seed)
            sim = task.sim
            start = {n: sim.item_pos(n) for n in sim.items}
            for _ in range(500):
                task.skills.tick()
            for n in sim.items:
                self.assertLess(abs(sim.item_pos(n) - start[n]).max(), 0.002, n)
            self.assertEqual(task.game.events, [])
            self.assertEqual(task.hud()["gate"], "shut")

    def test_the_tools_link_the_first_receiver(self):
        from agent.tools import TOOLS, Tools
        from env.trial import Task

        task = Task(1)
        tools = Tools(task, camera=(180, 320))
        self.assertEqual({t["name"] for t in TOOLS}, {"look", "go", "go_to", "pick", "place", "press_link", "wait"})
        seen = tools.call("look", {"camera": "overview"})
        self.assertEqual(seen["image"].shape, (180, 320, 3))
        self.assertNotIn("spots", seen)                     # the solution of the layout is not on the screen
        self.assertIn("error", tools.call("pick", {"item": "nothing"}))
        tools.call("go_to", {"place": "connector:0"})
        self.assertGreater(tools.call("pick", {"item": "c0"})["finger_gap_mm"], 5)
        x, y = task.layout["spots"]["good"][0]
        self.assertTrue(tools.call("go", {"x": x, "y": y}).get("done"))
        tools.call("place", {"x": x, "y": y})
        answer = tools.call("press_link", {"connector": "c0"})
        self.assertIn("receiver1", answer["lit"])


if __name__ == "__main__":
    unittest.main()
