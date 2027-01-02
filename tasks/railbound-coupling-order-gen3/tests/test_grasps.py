"""Every grasp and every place where a thing is set down, for all plans and many seeds, without letting any time pass.

The plans and the skills are the real ones. Only the two movements `take` and `put` are replaced: each one asks whether the last joint can hold the heading, and the
thing is where it belongs at once. This takes about 20 s for 300 seeds. It needs MuJoCo installed, because env/robot.py does, but not the model of the robot.
"""

import math
import random
import unittest

from env import layout as lay

try:
    from env import robot
    from policies import plans
except ImportError:
    robot = None

QUARTER = math.pi / 2


class Done(Exception):
    """The lever is the last thing that a plan touches."""


class Paper:
    """What the skills read of a level. `shaky` puts everything a little beside its place, as in a real round."""

    def __init__(self, seed, shaky=None):
        self.plan, self.shaky, self.moves = lay.layout_of(seed), shaky, []
        self.pieces, self.cars = range(len(self.plan["tray"])), range(1, lay.CARS + 1)
        self.at = {}
        for k, (_, x, y, angle) in enumerate(self.plan["tray"]):
            self.set_down(f"piece {k}", x, y, angle)
        for k, start in enumerate(self.plan["starts"], 1):
            self.set_down(f"car {k}", *lay.start_at(start))
        self.robot = Hand(self)

    def pose_of(self, name):
        return self.at[name]

    def set_down(self, name, x, y, angle):
        off = [self.shaky.uniform(-most, most) for most in (0.002, 0.002, math.radians(3))] if self.shaky else (0.0, 0.0, 0.0)
        self.at[name] = (x + off[0], y + off[1], 0.0, angle + off[2])


class Hand(robot.Robot if robot else object):
    def __init__(self, world):
        self.world, self.turn, self.doing = world, 0.0, ""

    def check(self, what, x, y, turn):
        assert robot.reachable(x, y, turn), f"{what} at {x:.3f}, {y:.3f}: the last joint does not reach {turn:.2f}"
        self.turn = turn

    def take(self, x, y, z, turn, wide):
        self.check("take", x, y, turn)
        self.held = min(self.world.at, key=lambda name: math.dist(self.world.at[name][:2], (x, y)))
        yield

    def put(self, name, goal, x, y, z, turn, wide):
        assert self.held == name, f"the hand went to {self.held} for {name}"
        self.check("put", x, y, turn)
        near = [other for other, place in self.world.at.items() if other != name and math.dist(place[:2], goal[:2]) < 0.045]
        assert not near, f"{name} is set down on {near}"
        self.world.set_down(name, *goal)
        self.world.moves.append((name, *goal))
        yield

    def pull_lever(self):
        raise Done
        yield


@unittest.skipUnless(robot, "needs MuJoCo")
class Grasps(unittest.TestCase):
    def moves(self, plan, seed, shaky=None):
        level = Paper(seed, shaky)
        try:
            for _ in getattr(plans, plan)(level):
                pass
        except Done:
            return level
        except (AssertionError, TypeError, ValueError) as fault:
            self.fail(f"{plan}, seed {seed}: {fault}")
        self.fail(f"{plan}, seed {seed}: never came to the lever")

    def test_every_plan_gets_to_the_lever(self):
        """The five conditions of the tables use these three plans. Switching a rule off changes no movement."""
        seeds, twice = [*lay.LEVELS, *sorted(map(int, lay.known()))], []
        self.assertLessEqual(set(range(300, 380)), set(seeds))
        for seed in seeds:
            for plan in ("win", "lose", "swap_cars"):
                for shaky in (None, random.Random(seed)):
                    level = self.moves(plan, seed, shaky)
                    cars = [move for move in level.moves if move[0].startswith("car")]
                    self.assertEqual(len(level.moves) - len(cars), len(lay.solve(level.plan, plan == "win")), (plan, seed))
                    if plan == "swap_cars":  # the cars stand on the three starts again, one in each, and the one with the shortest way is car 1
                        on = {k: min(range(lay.CARS), key=lambda p: math.dist(level.at[f"car {k}"][:2], lay.start_at(level.plan["starts"][p])[:2])) for k in level.cars}
                        layout = lay.solve(level.plan, False)
                        far = lay.ways_of(level.plan, layout)
                        self.assertEqual([on[k] for k in level.cars], sorted(range(lay.CARS), key=far.__getitem__), seed)
                        for k, place in on.items():
                            x, y, angle = lay.start_at(level.plan["starts"][place])
                            self.assertLess(math.dist(level.at[f"car {k}"][:2], (x, y)), 0.003)
                            self.assertGreater(math.cos(level.at[f"car {k}"][3] - angle), 0.99)
                        if shaky is None and any(a[0] == b[0] for a, b in zip(cars, cars[1:])):
                            twice.append(seed)
        if robot.KIND.name == "panda":  # the last joint of the others turns far enough
            self.assertLessEqual({319, 353, 375}, set(twice), "here one turn of the hand is not enough, and the car stops over in the tray")

    def test_a_tool_that_refuses_a_turn_leaves_a_way_in_two_steps(self):
        """`lay` refuses a turn that the last joint cannot do in one go, and says to do a part of it first. That has to work from every cell and from every place of the tray."""
        cells, every = [lay.cell_at(c, r) for c in range(lay.COLUMNS) for r in range(-1, lay.ROWS + 1)], range(4)
        for kind, (hx, hy) in lay.HOUSES.items():
            house = lambda x, y, a: (x + hx * math.cos(a) - hy * math.sin(a), y + hx * math.sin(a) + hy * math.cos(a), a)
            sides = (-QUARTER, QUARTER) if kind != "curve" else (-QUARTER, 0.0, QUARTER, math.pi)
            fits = lambda at, a, to, b: robot.grasp_for(house(*at, a * QUARTER), house(*to, b * QUARTER), sides, 0.0) is not None
            inside = {(to, a, b): fits(to, a, to, b) for to in cells for a in every for b in every}
            for at in (*cells, *lay.TRAY):
                for a in every:
                    for to in cells:
                        can = [fits(at, a, to, b) for b in every]
                        for b in every:
                            self.assertTrue(can[b] or any(can[c] and inside[to, c, b] for c in every), (kind, at, a, to, b))
            for at in cells:  # and put_back never refuses
                self.assertTrue(all(fits(at, a, slot, a) for a in every for slot in lay.TRAY), (kind, at))


if __name__ == "__main__":
    unittest.main()
