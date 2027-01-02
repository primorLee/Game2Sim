"""Needs MuJoCo and the robot in downloads/. The start of a round, the actions one by one, and the tools for a model."""

import importlib.util
import os
import unittest

from env import layout as L
from env import world as W

os.environ.setdefault("MUJOCO_GL", "egl")   # the camera renders off screen
HAVE = importlib.util.find_spec("mujoco") is not None and W.ARM.exists()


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

    def test_a_piece_in_the_hand_over_the_board_is_not_laid(self):
        from env.skills import GRASP_Z
        from env.trial import Task

        task = Task(0)
        sk, name = task.skills, task.layout["deal"][0]
        sk.go(L.stand_at("table", *L.START_BUTTON))
        sk.press(*L.START_BUTTON)
        self.assertTrue(task.game.started)
        p = task.sim.piece_pos(name)
        sk.go(L.stand_at("tray", p[0], p[1]))
        self.assertTrue(sk.pick(name))
        sk.tuck()
        x, y = L.middle(task.layout["win"][0])
        sk.go(L.stand_at("table", x, y))
        sk.move_hand([x, y, L.BOARD_Z + GRASP_Z + 0.12], sk.straight())
        sk.move_hand([x, y, L.BOARD_Z + GRASP_Z + 0.002], sk.straight(), speed=0.1)
        sk.wait(2)
        self.assertNotIn("laid", [e["event"] for e in task.game.events])

    def test_moving_a_piece_on_the_board_ends_the_round(self):
        from env.skills import RoundOver
        from env.trial import Task

        task = Task(0)
        sk = task.skills
        cell, name = next(iter(task.layout["board"].items()))
        x, y = L.middle(cell)
        with self.assertRaises(RoundOver):
            sk.go(L.stand_at("table", x, y))
            sk.pick(name)
            sk.wait(1)
        self.assertEqual(task.game.reason, "laid_piece_moved")

    def test_a_whole_round_by_the_tools_alone(self):
        from agent.tools import TOOLS, Tools
        from env.skills import RoundOver
        from env.trial import Task

        task = Task(1)
        tools = Tools(task, camera=(180, 320))
        self.assertEqual({t["name"] for t in TOOLS}, {"look", "press_start", "pick", "place", "release", "wait"})
        self.assertIn("error", tools.call("pick", {"where": "tray:1"}))
        self.assertIn("error", tools.call("pick", {"place": "tray:9"}))
        self.assertFalse(tools.call("place", {"column": 6, "row": 0})["done"])
        seen = tools.call("look", {"camera": "player"})
        self.assertEqual(seen["image"].shape, (180, 320, 3))
        self.assertEqual(len(seen["deal"]), 5)
        self.assertFalse({"win", "lose", "good", "bad"} & set(seen))          # the solution of the layout is not on the screen
        tools.call("press_start", {})
        try:
            for k, (c, r) in enumerate(task.layout["win"], start=1):
                self.assertGreater(tools.call("pick", {"place": f"tray:{k}"})["finger_gap_mm"], 12)
                tools.call("place", {"column": c, "row": r})
                if k == 1:                                                    # nothing lies there any more: it moves, and feels nothing
                    self.assertLess(tools.call("pick", {"place": "tray:1"})["finger_gap_mm"], 5)
            tools.call("wait", {"seconds": 5})
        except RoundOver:
            pass
        self.assertTrue(task.game.completed, task.game.events[-1])
        self.assertEqual(task.game.score, 755)


if __name__ == "__main__":
    unittest.main()
