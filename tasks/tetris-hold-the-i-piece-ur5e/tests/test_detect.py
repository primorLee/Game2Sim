"""The detectors on their own, fed with positions whose result is known."""

import math
import unittest

from env import detect as D
from env import layout as L
from env.rules import COLS, turned

Z = L.WELL_Z + L.THICK / 2


class Detectors(unittest.TestCase):
    def test_passing_through_does_not_lock(self):
        lock = D.Held(start_s=0.5)
        self.assertEqual([lock.step(0.1, True) for _ in range(4)], [None] * 4)
        self.assertIsNone(lock.step(0.1, False))
        self.assertEqual([lock.step(0.1, True) for _ in range(6)], [None] * 4 + ["began", None])

    def test_every_piece_and_turn_is_read_back_as_its_cells(self):
        for name in L.NAMES:
            for turns in range(4):
                cells = sorted((c + 3, r + 2) for c, r in turned(name, turns))
                x, y = L.middle(cells)
                self.assertEqual(D.cells_of(name, (x + 0.004, y - 0.004, Z), turns * math.pi / 2), cells, (name, turns))

    def test_a_piece_off_the_grid_turned_or_raised_fills_nothing(self):
        x, y = L.middle([(0, 0), (1, 0), (2, 0), (3, 0)])
        self.assertIsNotNone(D.cells_of("I", (x, y, Z), 0.0))
        self.assertIsNone(D.cells_of("I", (x + 0.010, y, Z), 0.0))
        self.assertIsNone(D.cells_of("I", (x, y, Z), math.radians(10)))
        self.assertIsNone(D.cells_of("I", (x, y, Z + L.THICK), 0.0))       # on top of other blocks

    def test_hold_and_button(self):
        self.assertTrue(D.on_hold((L.HOLD[0], L.HOLD[1], Z)))
        self.assertFalse(D.on_hold((L.HOLD[0] + 0.06, L.HOLD[1], Z)))
        self.assertFalse(D.on_hold((L.HOLD[0], L.HOLD[1], Z + 0.02)))
        self.assertTrue(D.pressed(0.008))
        self.assertFalse(D.pressed(0.005))


if __name__ == "__main__":
    unittest.main()
