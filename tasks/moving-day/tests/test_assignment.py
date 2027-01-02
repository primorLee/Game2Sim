import unittest

from tests.dependencies import missing, requires_simulator
from env.rules import ready

if not missing:
    import numpy as np
    import mujoco as mj
    from env.move import Move


class AssignmentTest(unittest.TestCase):
    def test_long(self):
        for table in (0, 1):
            self.assertTrue(ready(table, (0, 1)))
            self.assertFalse(ready(table, (0,)))
            self.assertFalse(ready(table, (1, 1)))

    def test_short(self):
        for table in (2, 3, 4):
            self.assertTrue(ready(table, (1,)))
            self.assertFalse(ready(table, (0, 1)))


@requires_simulator
class DoorTest(unittest.TestCase):
    def test_wall(self):
        e = Move()
        with self.assertRaisesRegex(ValueError, "wall"):
            e.segment({0: (2.0, -2.0, 0.0)}, "ILLEGAL")
        e.xy[0] = [0.0, -2.0, 0.0]
        with self.assertRaisesRegex(ValueError, "Blocked"):
            e.tick(np.zeros(2), np.zeros(2), "ILLEGAL")

    def test_unraised_foot(self):
        e = Move()
        e.xy[0] = [-0.08, 0.0, 0.0]
        pose = e.pose

        def flat(speed, heading):
            pose(speed, heading)
            e.d.qpos[e.robot[0, :3]] = 0.0
            mj.mj_forward(e.m, e.d)

        e.pose = flat
        with self.assertRaisesRegex(ValueError, "Blocked|clearance"):
            e.tick(np.zeros(2), np.zeros(2), "ILLEGAL")
