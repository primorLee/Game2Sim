"""The detectors on their own, fed with positions whose result is known."""

import math
import unittest

from env import detect as D
from env import layout as L


class Detectors(unittest.TestCase):
    def test_passing_through_does_not_count(self):
        rest = D.Held(start_s=0.5)
        self.assertEqual([rest.step(0.1, True) for _ in range(4)], [None] * 4)
        self.assertIsNone(rest.step(0.1, False))
        self.assertEqual([rest.step(0.1, True) for _ in range(6)], [None] * 4 + ["began", None])

    def test_every_place_is_read_back(self):
        self.assertEqual(len(L.SLOTS), 10)
        for slot, (x, y) in L.SLOTS.items():
            for yaw in (0.0, 0.1, math.pi, -math.pi):
                self.assertEqual(D.slot_of((x + 0.006, y - 0.006, L.REST_Z), yaw), slot)

    def test_a_card_beside_turned_or_raised_lies_nowhere(self):
        x, y = L.SLOTS["jokers", 2]
        self.assertIsNone(D.slot_of((x + 0.02, y, L.REST_Z), 0.0))
        self.assertIsNone(D.slot_of((x + L.PITCH / 2, y, L.REST_Z), 0.0))
        self.assertIsNone(D.slot_of((x, y, L.REST_Z), math.radians(12)))
        self.assertIsNone(D.slot_of((x, y, L.REST_Z), math.pi / 2))
        self.assertIsNone(D.slot_of((x, y, L.REST_Z + L.CARD[2]), 0.0))       # on top of another card

    def test_slot_one_is_the_one_on_the_left(self):
        for row in L.ROWS:
            xs = [L.SLOTS[row, k][0] for k in range(5)]
            self.assertEqual(xs, sorted(xs))

    def test_button(self):
        self.assertTrue(D.pressed(0.008))
        self.assertFalse(D.pressed(0.005))


if __name__ == "__main__":
    unittest.main()
