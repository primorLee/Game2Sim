import unittest

from env.detect import Witness, settled
from env.layout import CLOSED, OPEN


class Detector(unittest.TestCase):
    def test_no_motion_or_no_finger(self):
        for kind, active, end in (
            ("bar", 0.045, 0),
            ("key", 0.009, 0),
            ("tile", 1.82, CLOSED),
        ):
            for value, touch in ((active, False), (0, True)):
                w = Witness(kind)
                for _ in range(50):
                    w.update(value, 0, touch)
                for _ in range(50):
                    w.update(end, 0, False)
                self.assertFalse(w.earned)

    def test_switch_requires_travel_dwell_and_return(self):
        for kind, distance in (("key", 0.006), ("bar", 0.035)):
            w = Witness(kind)
            for _ in range(9):
                w.update(distance, 0, True)
            w.update(distance, 0, False)
            self.assertFalse(w.tripped)
            for _ in range(12):
                w.update(distance, 0, True)
            self.assertTrue(w.tripped)
            self.assertFalse(w.earned)
            for _ in range(35):
                w.update(0.001, 0, False)
            self.assertTrue(w.earned)

    def test_hinge_must_pass_vertical_and_settle(self):
        w = Witness("tile")
        for _ in range(12):
            w.update(1.2, 1.0, True)
            w.update(1.2, 1.0, False)
        self.assertFalse(w.tripped)
        w.update(1.66, 2.0, True)
        for _ in range(40):
            w.update(CLOSED, 0.3, False)
        self.assertFalse(w.earned)
        for _ in range(35):
            w.update(CLOSED, 0, False)
        self.assertTrue(w.earned)

    def test_wrong_tile_or_unstable(self):
        positions = [OPEN] * 8 + [CLOSED]
        self.assertTrue(settled(positions, [0] * 9, {9}))
        self.assertFalse(settled(positions, [0] * 9, {8}))
        self.assertFalse(settled(positions, [0] * 8 + [2], {9}))
