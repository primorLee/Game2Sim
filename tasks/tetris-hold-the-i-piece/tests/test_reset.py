"""Needs MuJoCo and the Panda in downloads/. The start of a round, the actions one by one, and the tools for a model."""

import importlib.util
import os
import unittest

from env import layout as L
from env import world as W

os.environ.setdefault("MUJOCO_GL", "egl")   # the camera renders off screen
HAVE = importlib.util.find_spec("mujoco") is not None and (W.PANDA / "panda.xml").exists()


@unittest.skipUnless(HAVE, "needs mujoco and python env/fetch_assets.py")
class Simulated(unittest.TestCase):
    def test_nothing_touches_the_robot_at_start_and_nothing_moves(self):
        from env.trial import Task

        for seed in (0, 7):
            task = Task(seed)
            sim = task.sim
            touching = [c for c in sim.data.contact[:sim.data.ncon]
                        if sim.model.geom_bodyid[c.geom1] in sim.robot_bodies or sim.model.geom_bodyid[c.geom2] in sim.robot_bodies]
            self.assertEqual(touching, [])
            start = {n: sim.piece_pos(n) for n in sim.piece}
            for _ in range(200):
                task.skills.tick()
            for n in sim.piece:
                self.assertLess(abs(sim.piece_pos(n) - start[n]).max(), 0.002, n)
            self.assertEqual(task.game.events, [])

    def test_a_piece_in_the_hand_over_the_well_does_not_lock(self):
        from env.skills import GRASP_Z
        from env.trial import Task

        task = Task(0)
        sk, name = task.skills, task.layout["queue"][0]
        sk.go(L.stand_at("machine", *L.START_BUTTON))
        sk.press(*L.START_BUTTON)
        self.assertTrue(task.game.started)
        p = task.sim.piece_pos(name)
        sk.go(L.stand_at("rack", p[0], p[1]))
        self.assertTrue(sk.pick(name))
        sk.tuck()
        x, y = L.middle([(4, 6), (5, 6), (4, 7), (5, 7)])
        sk.go(L.stand_at("machine", x, y))
        sk.move_hand([x, y, L.WELL_Z + GRASP_Z + 0.002], sk.straight(), speed=0.1)
        sk.wait(2)
        self.assertNotIn("locked", [e["event"] for e in task.game.events])
        self.assertNotIn("refused", [e["event"] for e in task.game.events])

    def test_a_whole_round_by_the_tools_alone(self):
        from agent.tools import TOOLS, Tools
        from env.skills import RoundOver
        from env.trial import Task

        task = Task(1)
        tools = Tools(task, camera=(180, 320))
        self.assertEqual({t["name"] for t in TOOLS}, {"look", "press_start", "pick", "place", "place_on_hold", "release", "wait"})
        self.assertIn("error", tools.call("pick", {"where": "hold"}))
        self.assertFalse(tools.call("place", {"column": 0, "turns": 0})["done"])
        seen = tools.call("look", {"camera": "player"})
        self.assertEqual(seen["image"].shape, (180, 320, 3))
        self.assertEqual(seen["queue"], task.layout["queue"])
        self.assertFalse({"places", "well", "early_lines"} & set(seen))       # the solution of the layout is not on the screen
        tools.call("press_start", {})
        empty = tools.call("pick", {"place": "hold"})                         # nothing lies there: it moves, and feels nothing
        self.assertLess(empty["finger_gap_mm"], 5)
        places = task.layout["places"]
        try:
            for k, name in enumerate(task.layout["queue"], start=1):
                self.assertGreater(tools.call("pick", {"place": f"rack:{k}"})["finger_gap_mm"], 20)
                if name == "I":
                    tools.call("place_on_hold", {})
                    self.assertEqual(task.hud()["hold"], "I")
                else:
                    tools.call("place", {"column": places[name][1], "turns": places[name][0]})
            tools.call("pick", {"place": "hold"})
            tools.call("place", {"column": places["I"][1], "turns": places["I"][0]})
        except RoundOver:
            pass
        self.assertTrue(task.game.completed, task.game.events[-1])
        self.assertEqual(task.game.score, 800)


if __name__ == "__main__":
    unittest.main()
