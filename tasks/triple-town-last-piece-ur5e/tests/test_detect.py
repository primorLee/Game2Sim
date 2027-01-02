"""The detectors on their own, fed with positions whose result is known."""

import math
import unittest

from env import detect as D
from env import layout as L
from env.rules import COLS, ROWS

Z = L.BOARD_Z


class Detectors(unittest.TestCase):
    def test_passing_through_does_not_lay_a_piece(self):
        rest = D.Held(start_s=0.5)
        self.assertEqual([rest.step(0.1, True) for _ in range(4)], [None] * 4)
        self.assertIsNone(rest.step(0.1, False))
        self.assertEqual([rest.step(0.1, True) for _ in range(6)], [None] * 4 + ["began", None])

    def test_every_cell_is_read_back(self):
        for c in range(COLS):
            for r in range(ROWS):
                x, y = L.middle((c, r))
                for turns in range(4):
                    self.assertEqual(D.cell_of((x + 0.006, y - 0.006, Z), turns * math.pi / 2), (c, r))

    def test_a_piece_between_cells_turned_raised_or_outside_is_on_no_cell(self):
        x, y = L.middle((2, 2))
        self.assertIsNone(D.cell_of((x + 0.015, y, Z), 0.0))
        self.assertIsNone(D.cell_of((x + 0.008, y + 0.008, Z), 0.0))     # 11 mm off, across the corner
        self.assertIsNone(D.cell_of((x, y, Z), math.radians(20)))
        self.assertIsNone(D.cell_of((x, y, Z + 0.02), 0.0))
        self.assertIsNone(D.cell_of((*L.middle((-1, 2)), Z), 0.0))
        self.assertIsNone(D.cell_of((*L.middle((2, 6)), Z), 0.0))

    def test_moved(self):
        x, y = L.middle((4, 1))
        self.assertFalse(D.moved((x + 0.008, y, Z), (4, 1)))       # a small push is no move
        self.assertTrue(D.moved((x + 0.02, y, Z), (4, 1)))
        far = (x + 0.007, y + 0.007, Z)                                 # the farthest a laid piece can be, 9.9 mm
        self.assertEqual(D.cell_of(far, 0.0), (4, 1))
        self.assertFalse(D.moved(far, (4, 1)))
        self.assertTrue(D.moved((x, y, Z + 0.03), (4, 1)))

    def test_button(self):
        self.assertTrue(D.pressed(0.008))
        self.assertFalse(D.pressed(0.005))


if __name__ == "__main__":
    unittest.main()
