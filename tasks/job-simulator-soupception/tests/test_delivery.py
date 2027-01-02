import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco"), "requires MuJoCo")
class DeliveryTests(unittest.TestCase):
    def test_lip_velocity_and_rim_matter(self):
        import numpy as np

        from env.detect import arrivals

        pose = np.array([0.516, -0.070, 0.110])
        rotation = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]])

        def flight(speed, y):
            return arrivals(pose, rotation, speed, 0, 9.81, (0.464, y), 0.067, 0.110)

        t, got = flight(0, 0)
        self.assertGreater(t, 0.05)
        self.assertEqual(got, 7)
        self.assertEqual(flight(0, 0.25)[1], 0)
        self.assertEqual(flight(4, 0)[1], 0)

    def test_spill_empties_pitcher_without_credit(self):
        from env.rules import Game

        g = Game()
        g.tick(1, [], False, False, False, False, True, True, tap=True)
        self.assertTrue(g.cup)
        g.tick(2, [], False, False, False, "spilled", True, True)
        self.assertFalse(g.cup or g.water or g.score)
        self.assertEqual(g.events[-1]["event"], "spill")

    def test_edge_contact_and_one_sample_do_not_stage_can(self):
        import mujoco as mj

        from env.trial import build

        r = build(0, record=False)
        i = r.free_joints[3]
        x, y = r.plate
        for delta, n, expected in ((0.088, 20, False), (0, 14, False), (0, 1, True)):
            r.d.qpos[i : i + 3] = (x + delta, y, 0.00399)
            mj.mj_forward(r.m, r.d)
            for _ in range(n):
                actual = r.detector.sample(r.d)[2]
            self.assertEqual(actual, expected)
