"""Ways to win without comparing the ways of the cars. Somebody thought of each of these, and none of them may work.

Here the pieces are put where they belong at once, so a round takes a few seconds. In the class Hands, the robot itself tries what it must not do. The
tests skip themselves where MuJoCo or the robot is missing, as on GitHub. tests/test_luck.py has the tricks that need no physics.
"""

import math
import unittest

from env import layout as lay
from env.rules import Game
from env.track import after, joins, order_of, ways

try:
    import mujoco

    from env import arms, scene
    from env.detect import Held
    from env.arms import CLOSED
    from env.robot import WIDE
    from env.world import World

    READY = arms.downloaded(arms.this_robot())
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
            level.look()
            level.looks += 1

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

    def felt(self, level, pair, on, off, times):
        """The feeling for the hand says: the robot touches this for `on` steps of the physics, then lets go for `off` steps, and so on."""
        true, steps = level.touching, iter([True] * on + [False] * off for _ in range(times))
        pattern = [touch for some in steps for touch in some]
        level.touching = lambda: true() | ({pair} if pattern and pattern.pop(0) else set())

    def test_many_short_touches_count_like_a_long_one(self):
        """Gemini found this: a detector that forgets a touch of less than 0.03 s lets a robot tap as often as it likes. Now all touches of a round add up."""
        for pair, event in (((-2, 1), "car_touched"), ((-2, 100), "track_touched_while_running")):
            for times, ends in ((3, False), (6, True)):  # 0.006 s each
                level = self.table(0, in_order=True)
                level.data.qpos[level.lever_q] = scene.LEVER_END - 0.01
                self.run_for(level, 1.0)
                self.felt(level, pair, 3, 20, times)
                self.run_for(level, 14.0)
                self.assertEqual(self.last(level.game), event if ends else "train_complete")

    def test_one_short_hard_knock(self):
        """A hit can be over in 0.01 s and still throw a car back. So it counts what becomes of the car, and not only how long the touch was."""
        for speed, wanted in ((-0.5, "car_pushed"), (0.5, "car_pushed"), (0.1, "train_complete")):
            level = self.table(0, in_order=True)
            level.data.qpos[level.lever_q] = scene.LEVER_END - 0.01
            self.run_for(level, 1.0)
            angle = level.pose_of("car 2")[3]
            level.data.qvel[level.v["car 2"]:level.v["car 2"] + 2] = speed * math.cos(angle), speed * math.sin(angle)
            self.felt(level, (-2, 2), 5, 0, 1)
            self.run_for(level, 14.0)
            self.assertEqual(self.last(level.game), wanted, speed)

    def test_a_piece_thrown_in_front_of_a_car(self):
        level = self.table(0, in_order=True)
        level.data.qpos[level.lever_q] = scene.LEVER_END - 0.01
        self.run_for(level, 1.0)
        self.assertFalse(level.game.over)
        self.put(level, f"piece {self.spare[0]}", lay.cell_at(0, level.plan["exit_row"])[0], -0.33, lay.TOP + 0.006, 0.5)
        self.run_for(level, 0.1)
        self.assertEqual(self.last(level.game), "loose_piece")

    def test_a_car_that_bounces_off_the_train_counts_once(self):
        """Gemini found this too: the engine counted as a car when car 1 met it again."""
        for off in ((), ("coupling_order",)):
            level = self.table(0, in_order=True, off=off)
            level.data.qpos[level.lever_q] = scene.LEVER_END - 0.01
            for car in (1, 2):
                while car not in level.game.train:
                    self.run_for(level, 0.01)
                    self.assertFalse(level.game.over)
                self.run_for(level, 0.05)
                for k in range(1, car + 1):  # the whole train back by 25 mm
                    x, y, z, angle = level.pose_of(f"car {k}")
                    self.put(level, f"car {k}", x - 0.025 * math.cos(angle), y - 0.025 * math.sin(angle), z, angle)
                self.run_for(level, 0.15)
                self.assertNotIn((0, 1), level.touching())
            self.run_for(level, 5.0)
            self.assertTrue(level.game.completed)
            self.assertEqual([e["car"] for e in level.game.events if e["event"] == "coupled"], [1, 2, 3])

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
        yield from robot.over(x, y, 0.0, scene.LEVER_UP + scene.LEVER_LONG + 0.020)
        yield from robot.wait(0.3)
        yield from robot.move(x, y, scene.LEVER_UP + high, fast=0.25)
        robot.fingers = CLOSED
        yield from robot.wait(0.3)
        for begin, end in zip((0.0, *angles), angles):
            for i in range(1, 31):
                angle = begin + (end - begin) * i / 30
                robot.place = robot.place * 0 + (x - high * math.sin(angle), y, scene.LEVER_UP + high * math.cos(angle))
                yield
        robot.fingers = WIDE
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

    def test_the_hand_drums_on_the_roof_of_a_running_car(self):
        """The arm taps the first car 8 times a second, each time a little lower, until the taps are enough. With the old detector it did so 18 times, 0.26 s in all, and no event came.

        With the rule off, the same taps end nothing, and the cars run on, to a wrong order or off the track, if a tap came in a bend. The hand goes up after the taps."""
        for off in ((), ("hands_off",)):
            level = self.table(0, off=off)
            first = order_of(lay.ways_of(level.plan, self.layout))[0] + 1
            old, seen, detect = Held(0.03, 0.10), [], level.detect
            told = lambda: "car_touched" in [e["event"] for e in level.game.events]

            def drum():
                robot, roof, up = level.robot, lay.TOP + lay.CAR_UP + 2 * lay.CAR[2], 0.018
                yield from robot.pull_lever()
                robot.fingers = CLOSED
                yield from robot.move(lay.cell_at(0, level.plan["exit_row"])[0], lay.cell_at(4, 0)[1] - 0.02, lay.TOP + 0.066, 0.0, fast=1.0)
                for k in range(1, 400):
                    x, y, *_ = level.pose_of(f"car {first}")
                    up -= 0.0 if level.on_car[first] else 0.00006
                    robot.place[:] = x, y, roof + (0.060 if told() else up + 0.025 * math.sin(2 * math.pi * 8.0 * k * 0.02))
                    yield

            level.detect = lambda dt: (None if told() else seen.append(old.step(dt, (-2, first) in level.touching())), detect(dt))
            game = self.act(level, drum())
            self.assertTrue(told())
            self.assertEqual(self.last(game) == "car_touched", not off)
            self.assertFalse(game.completed)
            self.assertNotIn("began", seen)  # so these were short taps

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
