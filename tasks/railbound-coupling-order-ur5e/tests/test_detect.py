"""The detectors on their own. They need no simulator."""

import math
import unittest

from env.detect import Held, off_track, quarter


class Detectors(unittest.TestCase):
    def test_held_fires_once(self):
        held = Held(0.05, 0.05)
        self.assertEqual([held.step(0.01, k >= 2) for k in range(12)].count("began"), 1)
        self.assertEqual([held.step(0.01, False) for _ in range(12)].count("ended"), 1)

    def test_a_short_touch_does_not_count(self):
        held = Held(0.05, 0.05)
        self.assertEqual([held.step(0.01, k % 4 != 0) for k in range(40)].count("began"), 0)

    def test_quarters(self):
        most = math.radians(4)
        for turn in range(-4, 8):
            self.assertEqual(quarter(turn * math.pi / 2 + 0.9 * most, most), turn % 4)
            self.assertIsNone(quarter(turn * math.pi / 2 + 1.1 * most, most))

    def test_off_the_track(self):
        self.assertFalse(off_track(0.030, 0.02, 0.030))
        self.assertTrue(off_track(0.026, 0.02, 0.030))
        self.assertTrue(off_track(0.040, 0.02, 0.030))
        self.assertTrue(off_track(0.030, math.radians(13), 0.030))


if __name__ == "__main__":
    unittest.main()
