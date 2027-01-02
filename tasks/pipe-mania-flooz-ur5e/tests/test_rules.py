"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env import layout as L
from env.rules import NUMBERS, RULES, Game

DT = 0.01


def play(game, seconds):
    for _ in range(round(seconds / DT)):
        game.tick(DT)
        if game.over:
            return


def lay(game, level, cells, each_s=0.0):
    """Takes each tile of the queue in order and sets it into its cell, each_s seconds per tile."""
    kinds = dict(zip(map(tuple, level["route"]), level["pieces"]))
    free = list(kinds)
    for q in level["queue"]:
        cell = next(c for c in cells if c in free and kinds[c] == q["piece"])
        free.remove(cell)
        game.happen("picked_up", tile=q["id"])
        play(game, each_s)
        if game.over:
            return
        game.happen("placed_in_cell", tile=q["id"], cell=list(cell), turned=False)


def names(game):
    return [e["event"] for e in game.events]


class Rules(unittest.TestCase):
    def setUp(self):
        self.level = L.plan(0)
        self.route = [tuple(c) for c in self.level["route"]]

    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game(self.level, off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(self.level, off=["a rule that does not exist"])

    def test_the_level_is_won_when_the_flooz_reaches_the_end_piece(self):
        g = Game(self.level)
        lay(g, self.level, self.route)
        g.happen("pressed", button="valve")
        play(g, 100)
        self.assertTrue(g.completed)
        self.assertEqual(g.reason, "reached_end_piece")
        self.assertEqual(g.score, len(self.route) + 1)
        n, least = len(self.route), NUMBERS["min_pieces"][1]
        self.assertEqual(g.points, 2 * (50 * least + 100 * (n - least)) + 1000)   # fast flow doubles the points of a piece

    def test_the_countdown_starts_the_flooz_and_an_empty_cell_spills_it(self):
        g = Game(self.level)
        play(g, NUMBERS["countdown_s"][1] - 0.5)
        self.assertFalse(g.flowing)
        play(g, 1.0)
        self.assertTrue(g.flowing)
        play(g, NUMBERS["fill_s"][1] + 1)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertEqual(g.reason, "flooz_spilled")

    def test_with_the_countdown_off_the_flooz_waits_for_the_valve(self):
        g = Game(self.level, off=["flooz_countdown"])
        play(g, 300)
        self.assertFalse(g.flowing)
        self.assertFalse(g.over)

    def test_building_backward_from_the_end_spills(self):
        g = Game(self.level)
        lay(g, self.level, list(reversed(self.route)), each_s=10)   # the robot needs about 15 s per tile
        play(g, 300)
        self.assertEqual(g.reason, "flooz_spilled")
        g = Game(self.level)
        lay(g, self.level, self.route, each_s=10)                  # the same speed, built from the start
        play(g, 300)
        self.assertTrue(g.completed)

    def test_a_fixed_piece_cannot_be_moved(self):
        g = Game(self.level)
        g.happen("picked_up", tile="end")
        self.assertIn("moved_fixed_piece", names(g))
        self.assertEqual(g.reason, "level_failed")

    def test_the_shortcut_with_fixed_pieces_off_is_still_too_short(self):
        g = Game(self.level, off=["fixed_pieces"])
        rs = self.level["start_cell"][0]
        g.happen("picked_up", tile="end")
        g.happen("placed_in_cell", tile="end", cell=[rs, 1], turned=False)
        g.happen("pressed", button="valve")
        play(g, 30)
        self.assertEqual(g.reason, "level_failed")
        self.assertIn("fewer than the minimum", g.events[-1]["why"])

    def test_tiles_come_in_queue_order(self):
        g = Game(self.level)
        g.happen("picked_up", tile=self.level["queue"][1]["id"])
        self.assertIn("out_of_queue", names(g))
        self.assertTrue(g.over)

    def test_a_turned_tile_ends_the_level(self):
        g = Game(self.level)
        q = self.level["queue"][0]
        g.happen("picked_up", tile=q["id"])
        g.happen("placed_in_cell", tile=q["id"], cell=list(self.route[0]), turned=True)
        self.assertIn("turned_piece", names(g))
        self.assertTrue(g.over)

    def test_with_no_turning_off_a_turned_tile_on_a_taken_cell_is_no_crash(self):
        g = Game(self.level, off=["no_turning"])
        a, b = self.level["queue"][0], self.level["queue"][1]
        g.happen("picked_up", tile=a["id"])
        g.happen("placed_in_cell", tile=a["id"], cell=list(self.route[0]), turned=True)
        g.happen("picked_up", tile=b["id"])
        g.happen("placed_in_cell", tile=b["id"], cell=list(self.route[0]), turned=True)
        self.assertIn("placed_on_top", names(g))
        self.assertFalse(g.over)

    def test_a_filled_piece_cannot_be_lifted(self):
        g = Game(self.level)
        lay(g, self.level, self.route)
        play(g, NUMBERS["countdown_s"][1] + 2 * NUMBERS["fill_s"][1] + 1)   # the start piece, then the first tile
        self.assertTrue(g.filled)
        tile = g.board[g.filled[0]]
        g.happen("picked_up", tile=tile)
        self.assertIn("lifted_filled_piece", names(g))
        self.assertEqual(g.reason, "flooz_spilled")

    def test_every_layout_can_be_won_and_the_decision_matters(self):
        for seed in range(40):
            level = L.plan(seed)
            route = [tuple(c) for c in level["route"]]
            self.assertGreaterEqual(len(route), NUMBERS["min_pieces"][1])
            g = Game(level)
            lay(g, level, route)
            play(g, 400)
            self.assertTrue(g.completed, seed)


if __name__ == "__main__":
    unittest.main()
