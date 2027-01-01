"""Needs MuJoCo and the Panda in downloads/. The scene at the start of a round."""

import importlib.util
import unittest

from env import layout as L
from env import world as W

HAVE = importlib.util.find_spec("mujoco") is not None and (W.PANDA / "panda.xml").exists()


@unittest.skipUnless(HAVE, "needs mujoco and python env/fetch_assets.py")
class Reset(unittest.TestCase):
    def test_nothing_touches_at_start_and_food_rests(self):
        from env.trial import Task

        for seed in (0, 7):
            task = Task(seed)
            sim = task.sim
            robot_contacts = [c for c in sim.data.contact[:sim.data.ncon]
                              if sim.model.geom_bodyid[c.geom1] in sim.robot_bodies or sim.model.geom_bodyid[c.geom2] in sim.robot_bodies]
            self.assertEqual(robot_contacts, [])
            start = {n: sim.food_pos(n) for n in sim.food}
            for _ in range(100):
                task.skills.tick()
            for n in sim.food:
                self.assertLess(abs(sim.food_pos(n) - start[n]).max(), 0.005, n)
            self.assertEqual(task.game.events, [])

    def test_pressing_the_stove_button_switches_it_on(self):
        from env.trial import Task

        task = Task(1)
        task.skills.go(L.all_stands(task.layout)["stove:button"])
        task.skills.press(*L.STOVE_BUTTON)
        self.assertTrue(task.game.stove_on)
        self.assertEqual([e["event"] for e in task.game.events], ["pressed", "stove_on"])


if __name__ == "__main__":
    unittest.main()
