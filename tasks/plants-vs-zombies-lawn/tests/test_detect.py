"""The detectors, without a simulator."""

import unittest

from env import detect as D
from env import layout as L


class Detectors(unittest.TestCase):
    def test_held_needs_its_time_to_begin_and_to_end(self):
        h = D.Held(start_s=0.2, end_s=0.1)
        out = [h.step(0.05, True) for _ in range(4)]
        self.assertEqual(out, [None, None, None, "began"])
        self.assertIsNone(h.step(0.05, False))
        self.assertEqual(h.step(0.05, False), "ended")

    def test_a_short_blink_does_not_count(self):
        h = D.Held(start_s=0.2, end_s=0.1)
        for _ in range(3):
            self.assertIsNone(h.step(0.05, True))
        self.assertIsNone(h.step(0.05, False))
        self.assertFalse(h.on)

    def test_cell_of(self):
        for lane, (cx, cy) in enumerate(L.CELL, start=1):
            self.assertEqual(D.cell_of((cx, cy, L.WORK_Z), 1.0), lane)
            self.assertEqual(D.cell_of((cx + 0.05, cy - 0.05, L.WORK_Z + 0.003), 0.99), lane)
        cx, cy = L.CELL[2]
        self.assertIsNone(D.cell_of((cx, cy, L.WORK_Z), 0.5))               # lying on its side
        self.assertIsNone(D.cell_of((cx + 0.3, cy, L.WORK_Z), 1.0))         # beside the cell
        self.assertIsNone(D.cell_of((cx, cy, 0.0), 1.0))                    # on the lawn

    def test_on_bench(self):
        self.assertTrue(D.on_bench((L.BENCH_X, L.POT_SLOTS[1], L.WORK_Z), 1.0))
        self.assertFalse(D.on_bench((L.BENCH_X, L.POT_SLOTS[1], L.WORK_Z), 0.3))
        self.assertFalse(D.on_bench((L.BENCH_X, L.POT_SLOTS[1], 0.0), 1.0))
        self.assertFalse(D.on_bench(L.CELL[0] + (L.WORK_Z,), 1.0))

    def test_pressed(self):
        self.assertFalse(D.pressed(0.0))
        self.assertFalse(D.pressed(0.5 * L.BUTTON[2]))
        self.assertTrue(D.pressed(0.75 * L.BUTTON[2]))


if __name__ == "__main__":
    unittest.main()
