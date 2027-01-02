"""Needs MuJoCo and the Panda in downloads/. The scene at the start of a level, and one press."""

import importlib.util
import unittest

from env import layout as L
from env import world as W

HAVE = importlib.util.find_spec("mujoco") is not None and (W.PANDA / "panda.xml").exists()


@unittest.skipUnless(HAVE, "needs mujoco and python env/fetch_assets.py")
class Reset(unittest.TestCase):
    def test_nothing_touches_the_robot_at_start_and_pots_rest(self):
        from env.trial import Task

        for seed in (0, 7):
            task = Task(seed)
            sim = task.sim
            robot_contacts = [c for c in sim.data.contact[:sim.data.ncon]
                              if sim.model.geom_bodyid[c.geom1] in sim.robot_bodies or sim.model.geom_bodyid[c.geom2] in sim.robot_bodies]
            self.assertEqual(robot_contacts, [])
            start = {n: sim.pot_pos(n) for n in sim.pots}
            for _ in range(100):
                task.skills.tick()
            for n in sim.pots:
                self.assertLess(abs(sim.pot_pos(n) - start[n]).max(), 0.005, n)
                self.assertGreater(sim.pot_up(n), 0.99, n)
            self.assertEqual(task.game.events, [])

    def test_pressing_the_collector_banks_the_sun(self):
        from env.trial import Task

        task = Task(1)
        task.skills.wait(10.5)
        self.assertEqual(task.game.waiting, 25)
        task.skills.press(*L.SUN)            # the robot starts at the collector
        self.assertEqual(task.game.sun, 75)
        self.assertEqual([e["event"] for e in task.game.events], ["pressed", "sun_collected"])


if __name__ == "__main__":
    unittest.main()
