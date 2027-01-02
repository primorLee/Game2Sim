import unittest

from env.detect import Detector


class Evidence(unittest.TestCase):
    def test_impulses_until_separation(self):
        for dt in (0.002, 0.001):
            detector = Detector()
            for _ in range(round(0.02 / dt)):
                self.assertFalse(detector.impacts(dt, {(4, "bar"): 5}))
            hits = detector.impacts(dt, {})
            self.assertAlmostEqual(hits[0][1], 0.1)
            self.assertFalse(detector.impacts(dt, {}))

    def test_press(self):
        d = Detector()
        for hand, travel in [(False, 0.05), (True, 0.005)]:
            for _ in range(10):
                self.assertFalse(d.press(0.02, hand, travel))
        self.assertFalse(d.press(0.02, True, 0.02))
        self.assertFalse(d.press(0.02, False, 0.02))
        self.assertTrue(d.press(0.02, True, 0.02))
        self.assertFalse(d.press(0.03, False, 0.02))
        self.assertFalse(d.press(0.02, True, 0.02))

    def test_settle(self):
        d = Detector()
        for bad in [
            (False, True, 0, 0),
            (True, False, 0, 0),
            (True, True, 0.2, 0),
            (True, True, 0, 1),
        ]:
            self.assertFalse(d.settled(0.25, *bad))
        for _ in range(9):
            self.assertFalse(d.settled(0.02, True, True, 0.01, 0.02))
        self.assertTrue(d.settled(0.02, True, True, 0.01, 0.02))
