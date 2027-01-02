"""Check the scheduling interface without waiting for a trial or scoring."""

import unittest

from .test_detect import HAS_MJ


@unittest.skipUnless(HAS_MJ, "needs MuJoCo")
class TestQueues(unittest.TestCase):
    def test_tools_at_same_times_give_same_targets(self):
        import numpy as np

        from env.motion import Request, schedule

        head = ("carry", "slide", "fold")
        a = schedule(6101, Request())
        b = schedule(
            6101, Request(left=head + ("L1", "L2"), right=head + (2.4, "R1", "R2"))
        )
        np.testing.assert_allclose(a[0], b[0], atol=1e-11)
        self.assertEqual(a[1:3], b[1:3])

    def test_empty_wrong_and_repeated(self):
        from env.motion import Request, schedule

        self.assertEqual(len(schedule(6101, Request(left=(), right=()))[0]), 1)
        for bad in (
            ("slide",),
            ("carry", "fold", "R1"),
            (-1,),
            ("carry", "carry"),
            (float("nan"),),
        ):
            with self.assertRaises(ValueError):
                schedule(6101, Request(left=bad, right=()))
        q = ("carry", "fold", "L2", "L2", "L1")
        _, events, _, _ = schedule(6101, Request(left=q, right=()))
        self.assertEqual(sum(("L2", "grasp") in v for v in events.values()), 2)


class TestContactStop(unittest.TestCase):
    def test_arm_contact_excludes_cargo(self):
        from env.trial import cross_contact

        self.assertIsNone(
            cross_contact(
                {"L1/R1", "L2/Rhand", "Llink3/R2", "cabinet/target", "Lhand/Llink4"}
            )
        )
        self.assertEqual(cross_contact({"Lcart/Rcart", "L1/R2"}), "Lcart/Rcart")
        self.assertEqual(
            cross_contact({"Lbracelet_link/Rbracelet_link"}),
            "Lbracelet_link/Rbracelet_link",
        )
