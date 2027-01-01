"""The level in the simulator. These tests skip themselves where MuJoCo or the robot is missing, as on GitHub."""

import math
import unittest

from env import layout as lay
from env.rules import Game

try:
    import mujoco  # noqa: F401
    import numpy as np

    from env import scene
    from env.robot import grasp_for
    from env.world import World
    from policies import plans

    READY = scene.ROBOT.is_file()
except ImportError:
    READY = False


@unittest.skipUnless(READY, "needs MuJoCo and the model of the robot")
class Level(unittest.TestCase):
    def test_same_seed_same_start(self):
        a, b = (World(lay.layout_of(5), Game()) for _ in range(2))
        self.assertEqual(a.start(), b.start())
        self.assertTrue(np.array_equal(a.data.qpos, b.data.qpos))

    def test_nothing_happens_by_itself(self):
        level = World(lay.layout_of(5), Game())
        for _ in range(100):
            level.step()
        self.assertEqual(level.game.events, [])
        for k, start in enumerate(level.plan["starts"], 1):
            self.assertLess(math.dist(level.pose_of(f"car {k}")[:2], lay.start_at(start)[:2]), 0.001)

    def test_the_hand_can_lay_every_piece_that_the_plans_need(self):
        """On every board, any piece of the right kind in the tray can be turned into the cell where a plan wants it, in one go."""
        quarter = math.pi / 2
        for seed in range(300, 500):
            plan = lay.layout_of(seed)
            for in_order in (True, False):
                for cell, (kind, turn) in lay.solve(plan, in_order).items():
                    (hx, hy), at = lay.HOUSES[kind], lay.cell_at(*cell)
                    house = lambda x, y, a: (x + hx * math.cos(a) - hy * math.sin(a), y + hx * math.sin(a) + hy * math.cos(a))
                    sides = (-quarter, quarter) if kind != "curve" else (-quarter, 0.0, quarter, math.pi)
                    goals = [lay.heading_of(turn + 2 * k) for k in range(2 if kind == "straight" else 1)]
                    for thing, x, y, angle in plan["tray"]:
                        if thing == kind:
                            self.assertTrue(any(grasp_for((*house(x, y, angle), angle), (*house(*at, goal), goal), sides, 0.0) for goal in goals), (seed, kind, cell, turn))

    def test_the_arm_bumps_into_nothing(self):
        """Through a whole winning round, no part of the robot but the two fingers touches anything, and the fingers touch only pieces and the lever."""
        level = World(lay.layout_of(5), Game())
        moves, name = plans.win(level), lambda geom: level.model.body(level.model.geom_bodyid[geom]).name
        pairs = set()
        while not level.game.over:
            next(moves, None)
            level.step()
            pairs |= {tuple(sorted(map(name, pair))) for pair, far in zip(level.data.contact.geom, level.data.contact.dist) if far < 0.0005}
        self.assertTrue(level.game.completed)
        fingers = {"robot/left_finger", "robot/right_finger"}
        for pair in pairs:
            ours, others = {part for part in pair if part.startswith("robot/")}, {part for part in pair if not part.startswith("robot/")}
            if ours:
                self.assertLessEqual(ours, fingers, pair)
                self.assertTrue(all(part == "lever" or part.startswith("piece ") for part in others), pair)


if __name__ == "__main__":
    unittest.main()
