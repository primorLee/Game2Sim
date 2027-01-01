import unittest

from env.detect import Detector, inside
from env.layout import OFFSET, X, Z


class Sensors(unittest.TestCase):
    def test_crop_on_edge(self):
        self.assertTrue(inside(X, OFFSET, Z + 0.03, 0))
        self.assertFalse(inside(X, OFFSET + 0.05, Z + 0.03, 0))
        self.assertFalse(inside(X, OFFSET, Z + 0.07, 0))

    def test_one_jaw_or_low_is_not_harvest(self):
        sensor = Detector()
        for contact, high in [(False, True), (True, False)]:
            for _ in range(20):
                self.assertFalse(
                    sensor.sample(contact, high, False, False, False, False)[0]
                )

    def test_lift_is_sustained(self):
        sensor = Detector()
        for i in range(6):
            self.assertEqual(
                sensor.sample(True, True, False, False, False, False)[0], i == 5
            )

    def test_each_rest_condition(self):
        for k in range(4):
            sensor = Detector()
            flags = [True] * 4
            flags[k] = False
            for _ in range(25):
                self.assertFalse(sensor.sample(False, False, *flags)[1])
            for i in range(15):
                self.assertEqual(
                    sensor.sample(False, False, True, True, True, True)[1], i == 14
                )
