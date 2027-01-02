"""Whether the robot can carry every kind of piece into every cell with every turn, and take it back to the tray, without a joint that has to turn too fast.

Nothing falls or touches here: only the targets of the joints are worked out, step by step, as in a trial. The test takes the cells at the edge, which are the hardest. All
cells, turns, and pieces take some minutes for each robot:    python tests/test_ways.py [part/parts]
"""

import math
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from env import layout as lay
from env.track import PIECES

try:
    import numpy as np

    from env import arms
    from env.robot import HOLD, RobotFailed
    from env.rules import Game
    from env.world import World

    READY = arms.downloaded(arms.this_robot())
except ImportError:
    READY = False

SEED = 113  # its board has the most rows
MIDWAY = 3.0  # mm. At the end of each way, follow() itself asks for 1
EDGE = [(column, row) for column in (0, 4) for row in (-1, 4)]


def ways(cells, pieces=PIECES, turns=range(4)):
    """Carries pieces to these cells and back. Yields (piece, cell, turn, seconds, the largest share of a speed limit, how far the solver was off in mm, what went wrong)."""
    level = World(lay.layout_of(SEED), Game())
    robot, drive, data, tray = level.robot, level.drive, level.data, level.plan["tray"]
    level.start()
    if robot.away:
        robot.away = False  # it stands where it parks
        drive.set_base(data, *drive.stand[:2], 0.0)
    begin = {number: data.qpos[level.q[f"piece {number}"] : level.q[f"piece {number}"] + 7].copy() for number in range(len(tray))}
    for count, (cell, piece, turn) in enumerate((c, p, t) for c in cells for p in pieces for t in turns):
        same = [k for k, thing in enumerate(tray) if thing[0] == piece]
        number = same[count % len(same)]
        place, (x, y) = level.q[f"piece {number}"], lay.cell_at(*cell)
        drive.fastest[:], drive.missed, steps, wrong = 0.0, 0.0, 0, ""
        _, *slot, heading = tray[number]

        def go(moves):
            nonlocal steps
            for _ in moves:
                drive.step(data, robot.place, robot.turn, robot.fingers)
                steps += 1

        try:
            go(robot.lay_piece(number, cell, turn))
            goal = lay.heading_of(turn)
            data.qpos[place : place + 7] = [x, y, lay.BED, math.cos(goal / 2), 0, 0, math.sin(goal / 2)]
            import mujoco

            mujoco.mj_kinematics(level.model, data)
            go(robot.carry(number, *slot, [heading + quarter * math.pi / 2 for quarter in range(4)]))
        except (RobotFailed, ValueError) as fault:
            wrong = str(fault)
        data.qpos[place : place + 7] = begin[number]
        mujoco.mj_kinematics(level.model, data)
        yield piece, cell, turn, steps * arms.CONTROL_S, float(drive.fastest.max()), 1000 * drive.missed, wrong


@unittest.skipUnless(READY, "needs MuJoCo and the model of the robot")
class Ways(unittest.TestCase):
    def test_the_corners_of_the_board(self):
        for piece, cell, turn, seconds, fastest, missed, wrong in ways(EDGE, ("curve", "left"), (0, 1)):
            with self.subTest(piece=piece, cell=cell, turn=turn):
                self.assertEqual(wrong, "")
                self.assertLessEqual(fastest, 0.951)
                self.assertLess(missed, MIDWAY)
                self.assertLess(seconds, 30)

    def test_a_place_out_of_reach_ends_the_movement(self):
        """The hand does not stand there for ever, and no joint is asked for more than it may."""
        level = World(lay.layout_of(SEED), Game())
        level.start()
        robot, drive = level.robot, level.drive
        if robot.away:
            robot.away = False
            drive.set_base(level.data, *drive.stand[:2], 0.0)
        with self.assertRaises(RobotFailed):
            for _ in robot.move(1.3, 0.0, HOLD):
                drive.step(level.data, robot.place, robot.turn, robot.fingers)
        self.assertLessEqual(drive.fastest.max(), 1.0)

    def test_such_a_trial_counts_and_is_not_won(self):
        from env import trial

        def too_far(level):
            yield from level.robot.move(1.3, 0.0, HOLD, fast=3.0)

        self.addCleanup(setattr, trial, "ROUNDS", trial.ROUNDS)
        with tempfile.TemporaryDirectory() as place:
            trial.ROUNDS = Path(place)
            told = trial.run(too_far, SEED)
        self.assertEqual((told["completed"], told["timed_out"], told["events"][-1]["event"]), (False, False, "robot_failed"))
        self.assertTrue(told["notes"].startswith("robot failed: "))


if __name__ == "__main__":
    part, parts = (int(n) for n in (sys.argv[1] if len(sys.argv) > 1 else "1/1").split("/"))
    low, high = lay.layout_of(SEED)["rows"]
    cells = [(column, row) for row in range(low, high) for column in range(lay.COLUMNS)][part - 1 :: parts]
    rows = list(ways(cells))
    bad = [row for row in rows if row[-1] or row[4] > 1.0 or row[5] > MIDWAY]
    for row in bad:
        print("FAILED", *row)
    print(f"{arms.this_robot().title}: {len(rows) - len(bad)} of {len(rows)} ways to cells and back are good. The longest took {max(r[3] for r in rows):.1f} s, "
          f"the largest share of a speed limit is {max(r[4] for r in rows):.3f}, the hand was asked to be late by {max(r[5] for r in rows):.3f} mm at most")
    sys.exit(bool(bad))
