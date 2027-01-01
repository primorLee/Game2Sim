"""Ways to win without comparing the ways of the cars. Somebody thought of each of these, and none of them may work.

Here the pieces are put where they belong at once, and no robot carries them, so a round takes a second. The tests skip themselves where MuJoCo or the
robot is missing, as on GitHub. tests/test_luck.py has the tricks that need no physics.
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
    from env.world import World

    READY = scene.ROBOT.is_file()
except ImportError:
    READY = False

SEEDS = (0, 1)


@unittest.skipUnless(READY, "needs MuJoCo and the model of the robot")
class Tricks(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
