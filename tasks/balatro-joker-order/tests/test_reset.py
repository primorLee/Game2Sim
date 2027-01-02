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
            start = {n: sim.item_pos(n) for n in sim.item}
            for _ in range(200):
                task.skills.tick()
            for n in sim.item:
                self.assertLess(abs(sim.item_pos(n) - start[n]).max(), 0.002, n)
            self.assertEqual(task.game.events, [])

    def test_a_card_in_the_hand_over_its_place_does_not_count(self):
        from env.skills import GRASP_Z
        from env.trial import Task

        task = Task(0)
        sk, name = task.skills, task.layout["three"][0]
        p = task.sim.item_pos(name)
        sk.go(L.stand_at("side", p[0], p[1]))
        self.assertTrue(sk.pick(name))
        sk.tuck()
        x, y = L.SLOTS["play", 1]
        sk.go(L.stand_at("table", x, y))
        sk.move_hand([x, y, L.TOP_Z + GRASP_Z + 0.002], sk.straight(), speed=0.1)
        sk.wait(2)
        self.assertEqual(task.game.play, [None] * 5)
        sk.open()
        sk.wait(1)
        self.assertEqual(task.game.play, [None, name, None, None, None])

    def test_a_whole_round_by_the_tools_alone(self):
        from agent.tools import TOOLS, Tools
        from env.skills import RoundOver
        from env.trial import Task

        task = Task(1, look=True)
        tools = Tools(task, camera=(180, 320))
        self.assertEqual({t["name"] for t in TOOLS}, {"look", "pick", "place", "press_play", "release", "wait"})
        self.assertIn("error", tools.call("pick", {"where": "hand:1"}))
        self.assertIn("error", tools.call("place", {"place": "hand:1"}))
        seen = tools.call("look", {"camera": "side"})
        self.assertEqual(seen["image"].shape, (180, 320, 3))
        self.assertFalse({"three", "times", "adds"} & set(seen))               # the solution of the layout is not on the screen
        empty = tools.call("pick", {"place": "play:1"})                       # nothing lies there: it moves, and feels nothing
        self.assertLess(empty["finger_gap_mm"], 5)
        tray, hand = seen["joker_tray"], seen["hand"]
        try:
            # a player who knows the rule: the Joker with an x in its text goes to the right
            for k, j in enumerate(sorted(tray, key=lambda j: seen["joker_effects"][j].startswith("x"))):
                self.assertGreater(tools.call("pick", {"place": f"tray:{tray.index(j) + 1}"})["finger_gap_mm"], 50)
                tools.call("place", {"place": f"joker:{k + 1}"})
            ranks = [c[:-1] for c in hand]
            for k, i in enumerate([i for i, r in enumerate(ranks) if ranks.count(r) == 3]):
                tools.call("pick", {"place": f"hand:{i + 1}"})
                tools.call("place", {"place": f"play:{k + 1}"})
            self.assertEqual(sum(c is not None for c in task.hud()["played"]), 3)
            tools.call("press_play", {})
        except RoundOver:
            pass
        self.assertTrue(task.game.completed, task.game.events[-1])


if __name__ == "__main__":
    unittest.main()
