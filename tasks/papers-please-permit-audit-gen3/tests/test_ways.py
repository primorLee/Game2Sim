"""Whether the robot reaches every place of this desk, and whether no joint has to turn too fast on the way.

A robot on wheels first drives to the desk, as in every trial. After that, nothing falls or touches: only the targets of the joints are worked out, step by step, as in a trial, and a passport between closed fingers goes where the hand goes.
Each skill runs with the papers in the middle and at the ends of what a seed can choose, and each tool of interface.py at the corners of what it takes.

    python tests/test_ways.py          all ways, with a line for each skill
"""

import itertools
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from env import layout as lay
from env.rules import Game

try:
    import mujoco  # noqa: F401
    import numpy as np

    from env import arms, trial
    from env.robot import GRIP_UP, SAFE, RobotFailed
    from env.world import STAND, World
    from interface import REACH, TURNED, Session

    READY = all((arms.DOWNLOADS / folder).is_dir() for folder in arms.this_robot().folders)
except ImportError:
    READY = False

MIDWAY = 3.0  # mm. At the end of each way, move() itself asks for 1
PAPERS = [(0.0, 0.0, 0.0), *itertools.product((-0.003, 0.003), (-0.004, 0.004), (-math.radians(2), math.radians(2)))]  # how far the papers lie from the middle, and their heading


class Ways:
    def __init__(self):
        plan = lay.layout_of(1)
        self.level = World(plan, Game(plan["travellers"]))
        self.robot, self.drive = self.level.robot, self.level.drive
        for _ in self.robot.arrive():  # the only way with physics: where the base stops decides how the arm stands
            self.level.step()
        self.told = []  # skill, where, seconds, the largest share of a speed limit, how far the solver was off in mm, how near a joint came to the end of its range in degrees, what went wrong

    def put(self, paper, x, y, z, turn):
        at = self.level.q[paper]
        self.level.data.qpos[at : at + 7] = [x, y, z, math.cos(turn / 2), 0, 0, math.sin(turn / 2)]

    def go(self, skill, where, moves):
        self.drive.fastest[:], self.drive.missed, steps, room, wrong = 0.0, 0.0, 0, np.inf, ""
        try:
            for _ in moves:
                self.drive.step(self.level.data, *self.robot.asks())
                steps += 1
                room = min(room, float(np.minimum(self.drive.joints - self.drive.low, self.drive.high - self.drive.joints).min()))
                if self.robot.fingers == arms.CLOSED and self.robot.doing in ("lifting", "placing"):
                    x, y, z = self.robot.place
                    self.put("passport", x, y, z - GRIP_UP + lay.PASSPORT[2], self.robot.turn)
        except RobotFailed as fault:
            wrong = str(fault)
        self.told.append((skill, where, steps * arms.CONTROL_S, float(self.drive.fastest.max()), 1000 * self.drive.missed, math.degrees(room), wrong))

    def skills(self, papers=PAPERS):
        """What the plans do with one traveller."""
        self.level.data.qpos[self.level.q["drawer"]] = 0.0
        for dx, dy, turn in papers:
            where = f"{1000 * dx:+.0f} {1000 * dy:+.0f} mm {math.degrees(turn):+.0f} degrees"
            for paper in ("paper", "passport"):
                self.put(paper, lay.DOC_X + dx, dy, STAND[paper], turn)
            self.go("call_next", where, self.robot.call_next())
            self.go("look_below", where, self.robot.look_below())
            for color in lay.STAMPS:
                self.go(f"stamp {color}", where, self.robot.stamp(color))
            self.go("hand_back", where, self.robot.hand_back())
        return self

    def tools(self, headings=None):
        """What a model may ask for, at the corners of what interface.py takes."""
        headings = headings or (-TURNED, 0.0, TURNED)  # not in the line above: without the simulator, there is no TURNED
        session = Session(level=self.level)
        for x, y in itertools.product(*REACH):
            self.go("look_at", f"{x} {y}", self.robot.look_at(x, y))
            for z, heading in itertools.product((0.0, 0.05), headings):
                self.go("pick_up", f"{x} {y} {z} {heading}", session._pick_up(x, y, z, heading))
                self.go("put_down", f"{x} {y} {z} {heading}", self.robot.put_passport(x, y, z, heading))
        for color, y in itertools.product(lay.STAMPS, (-0.06, 0.0)):
            self.go(f"stamp {color}", f"{y}", self.robot.stamp_at(color, y))
            self.go("rest", f"after {color} {y}", session._rest())
        return self

    def bad(self):
        return [row for row in self.told if row[-1] or row[3] > 0.951 or row[4] > MIDWAY]


@unittest.skipUnless(READY, "needs MuJoCo and the model of the robot")
class Reach(unittest.TestCase):
    def test_every_place_of_the_desk(self):
        self.assertEqual(Ways().skills(PAPERS[:1] + PAPERS[1::4]).bad(), [])

    def test_the_corners_of_the_tools(self):
        self.assertEqual(Ways().tools((-TURNED, TURNED)).bad(), [])

    def test_a_place_out_of_reach_ends_the_trial(self):
        """The hand does not stand there for ever, and no joint is asked for more than it may."""
        ways = Ways()
        ways.go("move", "1.3 0", ways.robot.move(1.3, 0.0, SAFE))
        self.assertIn("mm off", ways.told[0][-1])
        self.assertLessEqual(ways.told[0][3], 1.0)

    def test_such_a_day_counts_and_is_not_won(self):
        def out_of_reach(level):
            level.game.score = 60
            yield from level.robot.move(1.3, 0.0, SAFE)

        told = trial.run(out_of_reach, 1)
        (trial.ROUNDS / "out_of_reach-1.npz").unlink(missing_ok=True)
        self.assertEqual((told["completed"], told["timed_out"], told["events"][-1]["event"]), (False, False, "robot_failed"))
        self.assertIn("mm off", told["notes"])


if __name__ == "__main__":
    for name in sys.argv[1:] or ("skills", "tools"):
        ways = getattr(Ways(), name)()
        for skill in dict.fromkeys(row[0] for row in ways.told):
            mine = [row for row in ways.told if row[0] == skill]
            print(f"{arms.this_robot().name} {name} {skill}: {len(mine)} ways, {max(r[2] for r in mine):.2f} s at most, {100 * max(r[3] for r in mine):.0f} % of a speed limit, {max(r[4] for r in mine):.2f} mm off at most, {min(r[5] for r in mine):.0f} degrees to the end of a joint at least")
        for row in ways.bad():
            print("FAILED", *row)
        print(f"{arms.this_robot().name} {name}: {len(ways.told) - len(ways.bad())} of {len(ways.told)} ways are good", flush=True)
