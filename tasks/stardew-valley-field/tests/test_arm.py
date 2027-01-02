"""The joints of the arm for a place of the hand. The formula needs no simulator, and the comparison with MuJoCo does."""

import math
import unittest
from importlib.util import find_spec

from env.arm import JOINTS, MOUNT, joints


class Arm(unittest.TestCase):
    def test_every_place_of_the_work_is_within_the_limits(self):
        for far in (.45, .55, .65, .76):
            for high in (.14, .17, .49, .62):
                for turn in (-math.pi / 4, 0, math.pi / 4):
                    self.assertEqual(len(joints(far, high, turn)), 7)

    def test_the_can_can_be_tilted_over_a_plot(self):
        from env.layout import STAND
        for off in (-.075, 0, .04):
            self.assertEqual(len(joints(STAND - .225 + off, .56, 0, 0, 1.05)), 7)

    def test_a_place_out_of_reach_is_refused(self):
        for far, high in ((1.1, .2), (.2, .62)):
            with self.assertRaises(ValueError):
                joints(far, high, 0)

    @unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
    def test_the_hand_gets_where_the_formula_says(self):
        import mujoco
        from env.world import World
        w = World(0)
        for far, high, turn, swing in ((.45, .62, 0, 0), (.65, .15, .7, 0), (.75, .49, -.7, 0), (.5, .5, 0, 1.2)):
            w.d.qpos[:] = 0
            for name, angle in zip(JOINTS, joints(far, high, turn, swing)):
                w.d.qpos[w.q[name]] = angle
            mujoco.mj_forward(w.m, w.d)
            tip = (w.d.geom("left").xpos + w.d.geom("right").xpos) / 2 - w.d.body("base").xpos
            for got, wanted in zip(tip, (MOUNT[0] + (far - MOUNT[0]) * math.cos(swing), (far - MOUNT[0]) * math.sin(swing), high)):
                self.assertAlmostEqual(got, wanted, places=5)


if __name__ == "__main__":
    unittest.main()
