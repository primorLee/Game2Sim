"""The detectors on their own, fed with motions whose result is known."""

import math
import unittest

from env import detect as D
from env import layout as L


class Detectors(unittest.TestCase):
    def test_passing_through_is_not_held(self):
        grip = D.Held(start_s=0.5)
        self.assertEqual([grip.step(0.1, True) for _ in range(4)], [None] * 4)
        self.assertIsNone(grip.step(0.1, False))
        self.assertEqual([grip.step(0.1, True) for _ in range(6)], [None] * 4 + ["began", None])

    def test_a_short_gap_does_not_end_it(self):
        held = D.Held(end_s=0.3)
        self.assertEqual(held.step(0.1, True), "began")
        self.assertEqual([held.step(0.1, on) for on in (False, False, True, False, False, False)], [None] * 5 + ["ended"])

    def test_a_tile_in_a_socket_is_found_and_one_beside_it_is_not(self):
        z = L.BOARD_Z + L.TILE[2]
        for r in range(L.ROWS):
            for c in range(L.COLS):
                x, y = L.cell_xy(r, c)
                self.assertEqual(D.in_cell((x + 0.005, y - 0.005, z)), (r, c))
        x, y = L.cell_xy(2, 2)
        self.assertIsNone(D.in_cell((x + L.PITCH / 2, y, z)))           # between two sockets
        self.assertIsNone(D.in_cell((x, y, z + 0.05)))                  # held above the socket
        self.assertIsNone(D.in_cell((L.cell_xy(0, 0)[0] - L.PITCH, y, z)))   # west of the board

    def test_turning(self):
        self.assertAlmostEqual(D.turned(0.1, 0.0), 0.1)
        self.assertAlmostEqual(D.turned(math.pi - 0.1, -math.pi + 0.1), 0.2)
        self.assertGreater(D.turned(math.pi / 2, 0.0), D.TURN_LIMIT)

    def test_a_button_counts_as_pressed_deep_enough(self):
        self.assertFalse(D.pressed(0.5 * L.BUTTON[2]))
        self.assertTrue(D.pressed(0.8 * L.BUTTON[2]))

    def test_the_floor(self):
        self.assertTrue(D.on_floor((1.0, 1.0, 0.02)))
        self.assertFalse(D.on_floor((1.0, 1.0, L.BENCH_Z + 0.02)))


if __name__ == "__main__":
    unittest.main()
