"""The detectors, each with a case that must fire and one that must not."""

import unittest

from env import layout as lay
from env.detect import Held, in_visa


class Detectors(unittest.TestCase):
    def test_held_needs_its_time(self):
        held = Held(0.05, 0.05)
        self.assertEqual([held.step(0.01, True) for _ in range(5)], [None] * 4 + ["began"])
        self.assertIsNone(held.step(0.01, False))
        self.assertIsNone(held.step(0.01, True))
        self.assertEqual([held.step(0.01, False) for _ in range(5)][-1], "ended")

    def test_a_short_touch_is_no_stamp(self):
        held = Held(0.05, 0.05)
        self.assertEqual([held.step(0.01, i < 4) for i in range(10)], [None] * 10)

    def test_a_stamp_has_to_lie_within_the_visa_page(self):
        middle = lay.VISA[0]
        self.assertTrue(in_visa(0.0, middle, 0.0, lay.VISA, lay.PAD))
        self.assertTrue(in_visa(0.007, middle - 0.006, 0.0, lay.VISA, lay.PAD))
        self.assertFalse(in_visa(0.0, middle + 0.009, 0.0, lay.VISA, lay.PAD))
        self.assertFalse(in_visa(0.010, middle, 0.0, lay.VISA, lay.PAD))

    def test_all_four_corners_of_a_turned_stamp_count(self):
        middle = lay.VISA[0]
        self.assertTrue(in_visa(0.0, middle, 0.1, lay.VISA, lay.PAD))
        self.assertFalse(in_visa(0.0, middle, 0.73, lay.VISA, lay.PAD))  # 42 degrees

    def test_covered(self):
        every = len(lay.text_points(lay.PAPER))
        self.assertEqual(lay.covered((0, 0, 0), (0.001, 0.001, 0.01)), every)
        self.assertEqual(lay.covered((0, 0.175, 0), (0, 0, 0)), 0)
        self.assertTrue(0 < lay.covered((0, 0.05, 0), (0, 0, 0)) < every)


if __name__ == "__main__":
    unittest.main()
