"""Ways to win without comparing the ways of the cars. Somebody thought of each of these, and none of them may work.

Here the pieces are put where they belong at once, so a round takes a few seconds. In the class Hands, the robot itself tries what it must not do. The
tests skip themselves where MuJoCo or the robot is missing, as on GitHub. tests/test_luck.py has the tricks that need no physics.
"""

import math
import unittest

from env import layout as lay
from env.rules import Game
from env.track import after, joins

try:
    import mujoco

    from env import scene
    from env.detect import Held
    from env.robot import CLOSED
    from env.world import World

    READY = scene.ROBOT.is_file()
except ImportError:
    READY = False

SEEDS = (0, 1)


class Board(unittest.TestCase):
    def table(self, seed, in_order=False, off=()):
        """A board on which the small layout lies already, with the lever still up."""
        plan = lay.layout_of(seed)
        level, used = World(plan, Game(off)), set()
        self.layout = lay.solve(plan, in_order)
        for cell, (piece, turn) in self.layout.items():
            number = next(k for k, thing in enumerate(plan["tray"]) if thing[0] == piece and k not in used)
            used.add(number)
            self.put(level, f"piece {number}", *lay.cell_at(*cell), lay.BED + 0.0002, lay.heading_of(turn))
        self.spare = [k for k in level.pieces if k not in used]
        self.run_for(level, 0.3)
        return level

    def put(self, level, name, x, y, z, angle):
        at = level.q[name]
        level.data.qpos[at:at + 7] = [x, y, z, math.cos(angle / 2), 0, 0, math.sin(angle / 2)]
        level.data.qvel[level.v[name]:level.v[name] + 6] = 0
        mujoco.mj_forward(level.model, level.data)

    def run_for(self, level, seconds):
        for _ in range(round(seconds / 0.01)):
            if level.game.over:
                return
            mujoco.mj_step(level.model, level.data, 5)
            level.game.tick(0.01)
            level.looks += 1
            level.detect(0.01)

    def pull(self, level):
        level.data.qpos[level.lever_q] = scene.LEVER_END - 0.01
        self.run_for(level, 15)
        return level.game

    def last(self, game):
        return game.events[-1]["event"]


@unittest.skipUnless(READY, "needs MuJoCo and the model of the robot")
class Tricks(Board):
    def test_the_small_layout_loses_and_the_right_one_wins(self):
        for seed in SEEDS:
            self.assertEqual(self.last(self.pull(self.table(seed))), "wrong_coupling_order")
            self.assertTrue(self.pull(self.table(seed, in_order=True)).completed)

    def test_pushing_a_car_ahead_with_a_thing(self):
        """A hand that holds a piece of track could push a car without touching it. So it counts where the car is, and not only who touches it."""
        for off, wanted in (((), "car_pushed"), (("hands_off",), None)):
            level = self.table(0, off=off)
            x, y, z, angle = level.pose_of("car 1")
            self.put(level, "car 1", x + 0.006 * math.cos(angle), y + 0.006 * math.sin(angle), z, angle)
            self.run_for(level, 0.2)
            self.assertEqual(level.game.over, wanted is not None)
            self.assertIn("car_pushed", [e["event"] for e in level.game.events])

    def test_a_loose_piece_on_the_track_to_hold_up_a_car(self):
        """A spare piece that lies across the track could hold up the car that comes too early."""
        level = self.table(0)
        self.put(level, f"piece {self.spare[0]}", lay.cell_at(0, level.plan["exit_row"])[0], -0.33, lay.TOP + 0.006, 0.5)
        self.run_for(level, 0.3)
        self.assertEqual(self.last(self.pull(level)), "loose_piece")

    def test_a_piece_held_from_before_the_start(self):
        """The hand may not hold on to a piece while the cars run, also if it took it before."""
        level = self.table(0)
        number = self.spare[0]
        level.touching = lambda: {(-2, 100 + number)}  # the detector of contact says: the robot touches this piece all the time
        self.run_for(level, 0.3)
        self.assertFalse(level.game.over)
        self.assertEqual(self.last(self.pull(level)), "track_touched_while_running")

    def test_a_trial_start_to_see_which_car_is_first(self):
        """Nobody can start the cars, look who comes first, and start again: the first start is the only one."""
        level = self.table(1)
        game = self.pull(level)
        self.assertTrue(game.over)
        self.assertFalse(game.completed)
        before = len(game.events)
        level.lever = Held(0.02, 0.0)
        self.run_for(level, 1.0)
        self.assertEqual(len(game.events), before)

    def test_cars_that_start_before_the_track_is_done(self):
        """A short track for car 1 alone does not hold the others back: they leave the track or stand still, and that ends the round."""
        level = self.table(2)
        plan = level.plan
        keep = set()
        cell, heading = after(tuple(plan["starts"][0][:2]), plan["starts"][0][2]), plan["starts"][0][2]
        while cell in self.layout:
            keep.add(cell)
            heading = joins(*self.layout[cell])[heading]
            cell = after(cell, heading)
        for k, (where, _) in list(level.cell_of.items()):
            if where not in keep:
                self.put(level, f"piece {k}", -0.20, -0.30 - 0.08 * k, 0.001, 0.0)
        self.run_for(level, 0.3)
        game = self.pull(level)
        self.assertFalse(game.completed)
        self.assertIn(self.last(game), ("car_derailed", "car_stranded", "cars_collided", "wrong_coupling_order"))


@unittest.skipUnless(READY, "needs MuJoCo and the model of the robot")
class Hands(Board):
    """The arm does it, on a board where the small layout lies."""

    def act(self, level, move, more=0.0):
        """Runs a movement of the arm to its end, and then the table for some seconds more."""
        for _ in move:
            level.step()
            if level.game.over:
                return level.game
        for _ in range(round(more / 0.02)):
            if level.game.over:
                break
            level.step()
        return level.game

    def lever(self, level, *angles):
        """Takes the lever, moves it to one angle after the other, and lets go."""
        robot, (x, y), high = level.robot, lay.LEVER, scene.LEVER_LONG - 0.012
        yield from robot.over(x, y, 0.0)
        yield from robot.move(x, y, scene.LEVER_UP + high, fast=0.25)
        robot.fingers = CLOSED
        yield from robot.wait(0.3)
        for begin, end in zip((0.0, *angles), angles):
            for i in range(1, 31):
                angle = begin + (end - begin) * i / 30
                robot.place = robot.place * 0 + (x - high * math.sin(angle), y, scene.LEVER_UP + high * math.cos(angle))
                yield
        robot.fingers = 255.0
        yield from robot.wait(0.3)

    def test_the_hand_pushes_a_car_ahead(self):
        """A buffer stands behind each car, so the fingers press on its roof and drag it along."""
        level = self.table(0)
        x, y, z, angle = level.pose_of("car 1")
        roof = z + lay.CAR[2]

        def push():
            level.robot.fingers = CLOSED
            yield from level.robot.over(x, y, 0.0)
            yield from level.robot.move(x, y, roof - 0.002, fast=0.2)
            yield from level.robot.move(x + 0.03 * math.cos(angle), y + 0.03 * math.sin(angle), roof - 0.002, fast=0.1)

        self.assertIn(self.last(self.act(level, push(), 0.5)), ("car_touched", "car_pushed"))

    def test_the_hand_goes_for_the_track_while_the_cars_run(self):
        level = self.table(0)
        last = next(k for k, (cell, _) in level.cell_of.items() if cell == (4, level.plan["exit_row"]))

        def grab():
            yield from level.robot.pull_lever()
            x, y, *_ = level.pose_of(f"piece {last}")
            level.robot.fingers = CLOSED
            yield from level.robot.over(x, y, 0.0)
            yield from level.robot.move(x, y, lay.BED, fast=0.4)

        game = self.act(level, grab(), 1.0)
        self.assertTrue(game.over and not game.completed)
        self.assertIn(self.last(game), ("track_touched_while_running", "car_touched"))

    def test_half_a_pull_tells_nothing(self):
        """The lever can be moved a little and let go. No car moves then, and the one real start comes later."""
        level = self.table(0)
        before = [level.pose_of(f"car {k}")[:2] for k in level.cars]
        game = self.act(level, self.lever(level, scene.LEVER_ON - 0.15, 0.0), 0.5)
        self.assertFalse(game.over or game.running)
        self.assertLess(max(math.dist(a, level.pose_of(f"car {k}")[:2]) for k, a in zip(level.cars, before)), 0.001)
        self.assertEqual(self.last(self.act(level, level.robot.pull_lever(), 12.0)), "wrong_coupling_order")

    def test_a_pull_cannot_be_taken_back(self):
        """Nobody can start the cars, look who leads, push the lever back, and build on."""
        level = self.table(0)
        game = self.act(level, self.lever(level, scene.LEVER_END - 0.03, 0.0), 12.0)
        self.assertEqual([e["event"] for e in game.events].count("dispatched"), 1)
        self.assertEqual(self.last(game), "wrong_coupling_order")


if __name__ == "__main__":
    unittest.main()
