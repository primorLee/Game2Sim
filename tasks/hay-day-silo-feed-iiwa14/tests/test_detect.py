import unittest

from env.detect import Lot, Switch


class Sensors(unittest.TestCase):
    def test_debounce_and_release(self):
        s = Switch()
        for depth, finger in [(0.01, False), (0.003, True)]:
            self.assertFalse(any(s.update(depth, finger) for _ in range(50)))
        for _ in range(2):
            self.assertEqual(sum(s.update(0.008, True) for _ in range(400)), 1)
            s.update(0, False)

    def test_contact_without_lift(self):
        lot = Lot()
        for _ in range(100):
            self.assertEqual(
                lot.update(False, 0.064, True, True, True, True), (False, False)
            )

    def test_rest_and_release(self):
        lot = Lot()
        for _ in range(12):
            lot.update(True, 0.12, False, False, False, False)
        self.assertTrue(lot.lifted)
        for x, y, z in [(False, True, True), (True, False, True), (True, True, False)]:
            for _ in range(40):
                self.assertEqual(
                    lot.update(False, 0.064, x, y, z, True), (False, False)
                )
        for _ in range(40):
            released, held = lot.update(True, 0.064, True, True, True, False)
        self.assertTrue(held)
        self.assertFalse(released)
        for i in range(32):
            self.assertEqual(
                lot.update(False, 0.064, True, True, True, True), (i == 31, False)
            )
