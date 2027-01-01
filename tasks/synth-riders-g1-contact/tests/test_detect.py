import unittest
from env.detect import Detector
from env.rules import Cue


class Detect(unittest.TestCase):
    def test_continuous_tap(self):
        d = Detector(Cue("tap", "left"))

        def touch(mm):
            return d.update(0.01, 1.0, {("left", "left")}, {"left": mm / 1000}, 1.26)

        for mm in (10, 10, 10, 4, 5, 5, 5):
            self.assertIsNone(touch(mm))
        self.assertEqual(touch(5)[0], "contact")
        self.assertIsNone(touch(10))

    def test_two_hands_overlap(self):
        d = Detector(Cue("hold", "both"))

        def hold(*hands):
            return d.update(
                0.01, 1.0, {(s, s) for s in hands}, {"left": 0.02, "right": 0.02}, 1.26
            )

        for side in ["left", "right"]:
            for _ in range(30):
                self.assertIsNone(hold(side))
        for _ in range(24):
            self.assertIsNone(hold("left", "right"))
        self.assertEqual(hold("left", "right")[1]["hand"], "both")

    def test_gate_boundary(self):
        for h, expected in [(1.21, "head_hit"), (1.209, "clear")]:
            d = Detector(Cue("duck", "gate"))
            for t, z in [(0.9, 1.26), (1.0, h), (1.249, 1.15)]:
                self.assertIsNone(d.update(0.001, t, set(), {}, z))
            self.assertEqual(d.update(0.001, 1.25, set(), {}, 1.26)[0], expected)
