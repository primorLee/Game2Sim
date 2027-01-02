"""The puzzle on paper: pieces, ways, and the search. No robot and no simulator."""

import random
import unittest
from itertools import product

from env.track import CELLS, COLUMNS, CURVE, ROWS, STRAIGHT, as_layout, count_of, far_from, joins, order_of, piece_for, search, spacing, way, ways


class Track(unittest.TestCase):
    def test_pieces_join_what_the_search_says(self):
        for out in range(4):
            for first in (out, (out + 1) % 4, (out + 3) % 4):
                piece, turn = piece_for(out, (first,))
                self.assertEqual(joins(piece, turn)[first], out)
            for side in ((out + 1) % 4, (out + 3) % 4):
                piece, turn = piece_for(out, (out, side))
                self.assertIn(piece, ("left", "right"))
                self.assertEqual({joins(piece, turn)[out], joins(piece, turn)[side]}, {out})
                self.assertEqual(piece_for(out, (side, out)), (piece, turn))
        self.assertIsNone(piece_for(0, (1, 3)))  # two curves into one track would need a piece that we do not have

    def test_a_way_by_hand(self):
        row = {(c, 1): ("straight", 0) for c in range(1, COLUMNS)}
        self.assertEqual(way(row, (0, 1, 0), 1), 0.5 + 4 * STRAIGHT)
        self.assertIsNone(way({k: v for k, v in row.items() if k != (3, 1)}, (0, 1, 0), 1))
        found = [(a, b) for a, b in product(range(4), repeat=2) if way({(4, 0): ("curve", a), (4, 1): ("curve", b)}, (3, 0, 0), 1)]
        self.assertEqual(len(found), 1)
        self.assertEqual(way({(4, 0): ("curve", found[0][0]), (4, 1): ("curve", found[0][1])}, (3, 0, 0), 1), 0.5 + 2 * CURVE)

    def test_every_layout_that_the_search_finds_holds_when_one_follows_the_track(self):
        rng, seen = random.Random(1), 0
        while seen < 400:
            exit_row, taken = rng.randrange(ROWS), rng.sample([c for c in CELLS if c[0] < COLUMNS - 1], 4)
            starts, rocks = [(*cell, rng.randrange(4)) for cell in taken[:3]], taken[3:]
            found = search(starts, exit_row, rocks, 9, 10**6)
            self.assertEqual(len({str(flow) for _, _, flow in found}), len(found), "each layout once")
            for pieces, far, flow in found[:60]:
                layout = as_layout(flow)
                seen += 1
                self.assertEqual((len(layout), sum(count_of(flow))), (pieces, pieces))
                self.assertFalse(set(layout) & set(taken))
                for a, b in zip(ways(layout, starts, exit_row), far):
                    self.assertAlmostEqual(a, b)

    def test_order_and_gap(self):
        self.assertEqual(order_of([3.0, 1.0, 2.0]), (1, 2, 0))
        self.assertEqual(spacing([3.0, 1.0, 2.5]), 0.5)
        self.assertEqual(far_from(0, set())[(0, 0)], COLUMNS)


if __name__ == "__main__":
    unittest.main()
