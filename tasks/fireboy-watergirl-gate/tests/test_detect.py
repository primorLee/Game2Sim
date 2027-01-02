"""The detectors on their own, fed with motions whose result is known."""

import unittest

from env.detect import Flight, Held, inside


class Detectors(unittest.TestCase):
    def test_passing_through_is_not_placed(self):
        placed = Held(start_s=0.5)
        self.assertEqual([placed.step(0.1, True) for _ in range(4)], [None] * 4)
        self.assertIsNone(placed.step(0.1, False))
        self.assertEqual([placed.step(0.1, True) for _ in range(6)], [None] * 4 + ["began", None])

    def test_a_short_gap_does_not_end_it(self):
        held = Held(end_s=0.3)
        self.assertEqual(held.step(0.1, True), "began")
        self.assertEqual([held.step(0.1, on) for on in (False, False, True, False, False, False)], [None] * 5 + ["ended"])

    def test_a_gem_that_flies_sideways_is_thrown_once(self):
        flight = Flight(0.25)
        self.assertFalse(flight.step(0.0, 0.0, True))
        self.assertEqual([flight.step(0.1 * i, 0.0, False) for i in range(6)], [False, False, False, True, False, False])
        flight.step(0.6, 0.0, True)
        self.assertEqual(sum(flight.step(0.6 - 0.1 * i, 0.0, False) for i in range(6)), 1)

    def test_a_gem_that_falls_or_is_carried_is_not_thrown(self):
        flight = Flight(0.25)
        self.assertFalse(any(flight.step(0.0, 0.0, False) for _ in range(100)))
        self.assertFalse(any(flight.step(0.1 * i, 0.0, True) for i in range(100)))

    def test_inside(self):
        self.assertTrue(inside((1, 1), (0, 0), (2, 2)))
        self.assertFalse(inside((1, 3), (0, 0), (2, 2)))


if __name__ == "__main__":
    unittest.main()
