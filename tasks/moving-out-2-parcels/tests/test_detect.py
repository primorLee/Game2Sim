import unittest

from env.detect import Delivery, inside
from env.rules import HZ


class DeliveryTests(unittest.TestCase):
    def test_requires_whole_box_inside(self):
        self.assertTrue(inside(((1.30, -0.20, 0), (1.55, 0.20, 0.2))))
        self.assertFalse(inside(((1.17, -0.20, 0), (1.55, 0.20, 0.2))))

    def test_no_credit_while_held_and_credit_removed_on_exit(self):
        detector = Delivery()
        for _ in range(HZ):
            self.assertIsNone(detector.update(True, False))
        for _ in range(HZ // 3 - 1):
            self.assertIsNone(detector.update(True, True))
        self.assertEqual(detector.update(True, True), "delivered")
        self.assertIsNone(detector.update(True, True))
        self.assertEqual(detector.update(False, False), "removed")

    def test_lifting_a_credited_carton_revokes_the_point(self):
        detector = Delivery()
        for _ in range(HZ // 3):
            detector.update(True, True)
        self.assertEqual(detector.update(True, False), "removed")

    def test_lenient_rule_credits_held_box(self):
        self.assertEqual(Delivery().update(True, False, lenient=True), "delivered")
