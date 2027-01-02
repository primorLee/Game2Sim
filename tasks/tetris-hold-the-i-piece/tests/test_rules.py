"""One test for each rule of RULES.md, and the plans played by the rules alone."""

import unittest

from env import layout as L
from env.rules import COLS, NUMBERS, RULES, Game, clear, drop, turned
from env.trial import describe


def rows(n, gap=9):
    """n full rows but for the column `gap`."""
    return [(c, r) for r in range(n) for c in range(COLS) if c != gap]


def started(stack, queue, off=()):
    g = Game(stack, queue, off)
    g.happen("start_pressed")
    return g


def lay(g, name, turns, col):
    g.happen("rests_in_well", piece=name, cells=drop(g.board, name, turns, col))


def names(g):
    return [e["event"] for e in g.events]


class Rules(unittest.TestCase):
    def test_points_for_lines_at_once(self):
        for n, points in ((1, 100), (2, 300), (3, 500), (4, 800)):
            g = started(rows(n), ["I", "O"])
            lay(g, "I", 1, 9)
            self.assertEqual((g.score, g.lines), (points, n))

    def test_without_the_tested_rule_every_line_gives_the_same(self):
        for n in (1, 2, 3, 4):
            g = started(rows(n), ["I", "O"], ["lines_at_once"])
            lay(g, "I", 1, 9)
            self.assertEqual(g.score, 200 * n)

    def test_full_rows_vanish_and_the_rest_moves_down(self):
        board = {(c, r): "stack" for c, r in rows(2, gap=None) + [(4, 2), (5, 4)]}
        left, full = clear(board)
        self.assertEqual(full, [0, 1])
        self.assertEqual(set(left), {(4, 0), (5, 2)})

    def test_seven_shapes_of_four_blocks(self):
        self.assertEqual(len({tuple(turned(n, 0)) for n in L.NAMES}), 7)
        for n in L.NAMES:
            self.assertEqual(turned(n, 4), turned(n, 0))
            self.assertEqual(len(set(turned(n, 1))), 4)

    def test_nothing_counts_before_the_start(self):
        g = Game([], ["I", "O"])
        lay(g, "I", 0, 0)
        g.happen("rests_on_hold", piece="I")
        self.assertEqual((names(g), g.queue, g.hold), (["refused", "refused"], ["I", "O"], None))

    def test_out_of_turn_ends_the_round(self):
        g = started([], ["I", "O"])
        lay(g, "O", 0, 0)
        self.assertTrue(g.over and not g.completed)
        self.assertEqual(g.reason, "out_of_turn")
        g = started([], ["I", "O"])
        g.happen("rests_on_hold", piece="O")
        self.assertEqual(g.reason, "out_of_turn")

    def test_out_of_turn_is_noted_when_the_rule_is_off(self):
        g = started([], ["I", "O"], ["queue_order"])
        lay(g, "O", 0, 0)
        self.assertFalse(g.over)
        self.assertIn("played_out_of_turn", names(g))

    def test_hold_once_until_a_piece_locks(self):
        g = started([], ["I", "O", "T", "L"])
        g.happen("rests_on_hold", piece="I")
        self.assertEqual((g.hold, g.queue), ("I", ["O", "T", "L"]))
        g.happen("rests_on_hold", piece="O")          # taken, and used in this turn
        self.assertEqual((g.hold, g.queue[0], names(g)[-1]), ("I", "O", "refused"))
        lay(g, "I", 0, 0)                             # back from hold in the same turn
        self.assertEqual((g.hold, g.left, names(g)[-1]), ("I", 4, "refused"))
        lay(g, "O", 0, 0)
        lay(g, "I", 0, 2)                             # from hold, while the T waits
        self.assertEqual((g.hold, g.left, g.queue), (None, 2, ["T", "L"]))
        g.happen("rests_on_hold", piece="T")
        self.assertEqual(g.hold, "T")

    def test_hold_used_is_refused_even_when_the_plate_is_free(self):
        g = started([], ["I", "O", "T"])
        g.hold_used = True
        g.happen("rests_on_hold", piece="I")
        self.assertEqual((g.hold, names(g)[-1]), (None, "refused"))

    def test_a_piece_has_to_fit_be_reachable_and_be_supported(self):
        g = started([(0, 0), (3, 3)], ["I", "O"])
        for cells, why in (([(0, 0), (1, 0), (2, 0), (3, 0)], "a cell is taken"),
                           ([(1, 0), (2, 0), (3, 0), (4, 0)], "it could not have been dropped there"),
                           ([(4, 2), (5, 2), (6, 2), (7, 2)], "nothing supports it"),
                           ([(-1, 0), (0, 1), (1, 1), (2, 1)], "a part is outside the well")):
            g.happen("rests_in_well", piece="I", cells=cells)
            self.assertEqual((names(g)[-1], g.events[-1]["why"]), ("refused", why))
        self.assertEqual(g.left, 2)

    def test_goal_missed(self):
        g = started([], ["O"])
        lay(g, "O", 0, 0)
        self.assertEqual((g.over, g.completed, g.reason), (True, False, "goal_missed"))

    def test_the_clock_is_a_timeout(self):
        g = started([], ["O"])
        for _ in range(601):
            g.tick(1.0)
        self.assertTrue(g.timed_out and g.over and not g.completed)
        self.assertEqual(g.seconds, NUMBERS["round_s"][1])

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            Game([], [], ["no_such_rule"])
        self.assertIn("lines_at_once", RULES)


class PlansByTheRulesAlone(unittest.TestCase):
    def play(self, seed, order, off=()):
        """Moves of a name to play, or of "hold" to put the front of the queue there."""
        lay_ = L.plan(seed)
        g = started(lay_["stack"], lay_["queue"], off)
        for name in order(lay_["queue"]):
            if name == "hold":
                g.happen("rests_on_hold", piece=g.queue[0])
            else:
                lay(g, name, *lay_["places"][name])
        return g

    def test_win_lose_and_shortcut(self):
        win = lambda q: [q[0], q[1], "hold", q[3], q[4], "I"]
        skip = lambda q: [q[0], q[1], q[3], q[4], "I"]
        for seed in range(300):
            g = self.play(seed, win)
            self.assertEqual((g.completed, g.score), (True, 800), seed)
            g = self.play(seed, list)
            self.assertTrue(g.over and not g.completed and g.score <= 600 and g.lines == 4, seed)
            g = self.play(seed, list, ["lines_at_once"])
            self.assertEqual((g.completed, g.score), (True, 800), seed)
            self.assertEqual(self.play(seed, skip).reason, "out_of_turn", seed)
            self.assertTrue(self.play(seed, skip, ["queue_order"]).completed, seed)


class Layouts(unittest.TestCase):
    def test_layouts_have_no_problem_and_repeat(self):
        for seed in range(12):
            self.assertEqual(describe(seed)["problems"], [], seed)
            self.assertEqual(L.plan(seed), L.plan(seed))
        self.assertGreater(len({str(L.plan(s)["stack"]) for s in range(16)}), 14)


if __name__ == "__main__":
    unittest.main()
