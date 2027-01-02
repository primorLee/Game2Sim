"""Needs MuJoCo and the Panda in downloads/. The scene at the start of a round, and one part into one well."""

import importlib.util
import unittest

from env import layout as L
from env import world as W

HAVE = importlib.util.find_spec("mujoco") is not None and (W.PANDA / "panda.xml").exists()


@unittest.skipUnless(HAVE, "needs mujoco and python env/fetch_assets.py")
class Reset(unittest.TestCase):
    def test_nothing_touches_at_start_and_parts_rest(self):
        from env.trial import Task

        for seed in (0, 7):
            task = Task(seed)
            sim = task.sim
            robot_contacts = [c for c in sim.data.contact[:sim.data.ncon]
                              if sim.model.geom_bodyid[c.geom1] in sim.robot_bodies or sim.model.geom_bodyid[c.geom2] in sim.robot_bodies]
            self.assertEqual(robot_contacts, [])
            start = {n: sim.part_pos(n) for n in sim.part}
            for _ in range(100):
                task.skills.tick()
            for n in sim.part:
                self.assertLess(abs(sim.part_pos(n) - start[n]).max(), 0.005, n)
            self.assertEqual(task.game.events, [])

    def test_a_part_lowered_into_a_well_is_delivered_once(self):
        from env.trial import Task
        from policies import plans as P

        task = Task(1)
        P.fetch(task, "computer")
        self.assertEqual(task.hud()["holding"], ["computer"])
        P.deliver(task, "computer", "barge", {})
        task.skills.wait(0.5)
        events = [e["event"] for e in task.game.events]
        self.assertEqual(events.count("delivered"), 1)
        self.assertIn("salvaged", events)
        self.assertEqual(task.hud()["scanner"]["computer"]["in"], "barge")
        self.assertLess(task.sim.part_pos("computer")[2], L.COUNTER_Z)


if __name__ == "__main__":
    unittest.main()
