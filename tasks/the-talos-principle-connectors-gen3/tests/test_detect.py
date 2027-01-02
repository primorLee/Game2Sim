"""The detectors on their own, fed with motions whose result is known. No simulator."""

import unittest

from env import layout as L
from env.detect import Held, crossed, lifted, pressed, upright_on_floor


class Detectors(unittest.TestCase):
    def test_passing_through_is_not_held(self):
        held = Held(start_s=0.2, end_s=0.3)
        self.assertEqual([held.step(0.1, True) for _ in range(1)], [None])
        self.assertIsNone(held.step(0.1, False))
        self.assertEqual([held.step(0.1, True) for _ in range(3)], [None, "began", None])

    def test_a_short_gap_does_not_end_it(self):
        held = Held(end_s=0.3)
        self.assertEqual(held.step(0.1, True), "began")
        self.assertEqual([held.step(0.1, on) for on in (False, False, True, False, False, False)], [None] * 5 + ["ended"])

    def test_lifted(self):
        self.assertFalse(lifted((0, 0, 0.005), "c0"))
        self.assertTrue(lifted((0, 0, 0.10), "c0"))
        top = L.PLINTH_Z + L.SIGIL["half"][2]
        self.assertFalse(lifted((0, 0, top), "sigil"))
        self.assertTrue(lifted((0, 0, top + 0.05), "sigil"))

    def test_upright_on_the_floor_or_dropped(self):
        self.assertTrue(upright_on_floor((0, 0, 0.008), 0.999))
        self.assertFalse(upright_on_floor((0, 0, 0.008), 0.9))      # it leans: dropped
        self.assertFalse(upright_on_floor((0, 0, 0.14), 0.999))     # still in the air

    def test_pressed_needs_most_of_the_travel(self):
        travel = L.CONNECTOR["cap_travel"]
        self.assertFalse(pressed(0.5 * travel))
        self.assertTrue(pressed(0.8 * travel))

    def test_crossing_the_barrier_only_inside_the_doorway(self):
        self.assertTrue(crossed((0.0, -0.1, 0.1), (0.0, 0.1, 0.1), door_x=0.0))
        self.assertFalse(crossed((0.0, -0.3, 0.1), (0.0, -0.1, 0.1), door_x=0.0))    # does not reach the plane
        self.assertFalse(crossed((3.0, -0.1, 0.1), (3.0, 0.1, 0.1), door_x=0.0))     # far from the doorway


if __name__ == "__main__":
    unittest.main()
