"""One test for each rule of RULES.md, and the plans played by the rules alone."""

import unittest

from env import layout as L
from env.rules import NUMBERS, RULES, Game, connected, kind, neighbours
from env.trial import benchmark, describe


def started(board, deal, off=()):
    g = Game(board, deal, L.spares(), off)
    g.happen("start_pressed")
    return g


def lay(g, piece, cell):
    g.happen("rests_on_cell", piece=piece, cell=cell)


def names(g):
    return [e["event"] for e in g.events]


PAIR = {(0, 0): "grass_1", (1, 0): "grass_2"}


class Rules(unittest.TestCase):
    def test_three_merge_where_the_last_was_laid(self):
        for last, others in (((2, 0), ((0, 0), (1, 0))), ((1, 0), ((0, 0), (2, 0))), ((0, 0), ((1, 0), (1, 1)))):
            g = started({c: f"grass_{k}" for k, c in enumerate(others)}, ["grass_9", "hut_1"])
            lay(g, "grass_9", last)
            g.finish_chain()
            self.assertEqual(g.kinds(), {last: "bush"})
            self.assertEqual(g.score, 5 + 20)

    def test_two_do_not_merge_and_diagonals_do_not_connect(self):
        g = started({(0, 0): "grass_1", (1, 1): "grass_2"}, ["grass_3", "hut_1"])
        lay(g, "grass_3", (1, 0))
        g.finish_chain()
        self.assertEqual(g.merges, 1)               # a bent row of three connects through its middle
        g = started({(0, 0): "grass_1", (1, 1): "grass_2"}, ["grass_3", "hut_1"])
        lay(g, "grass_3", (2, 2))
        g.finish_chain()
        self.assertEqual(g.merges, 0)
        self.assertEqual(set(neighbours((0, 0))), {(1, 0), (0, 1)})
        self.assertEqual(connected({(0, 0): "bush", (1, 1): "bush"}, (0, 0)), [(0, 0)])

    def test_a_chain(self):
        board = {**PAIR, (2, 1): "bush_1", (2, 2): "bush_2", (3, 0): "tree_1", (4, 0): "tree_2"}
        g = started(board, ["grass_3"])
        lay(g, "grass_3", (2, 0))
        g.finish_chain()
        self.assertTrue(g.completed)
        self.assertEqual((g.kinds(), g.merges, g.huts), ({(2, 0): "hut"}, 3, 1))
        self.assertEqual(g.score, 5 + 20 + 100 + 500)
        self.assertEqual([e["into"] for e in g.events if e["event"] == "merged"], ["bush", "tree", "hut"])

    def test_the_chain_takes_time(self):
        g = started(PAIR, ["grass_3", "hut_1"])
        lay(g, "grass_3", (2, 0))
        g.tick(0.5)
        self.assertEqual(g.merges, 0)
        g.tick(0.2)
        self.assertEqual(g.merges, 1)

    def test_four_at_once_are_worth_double(self):
        g = started({**PAIR, (3, 0): "grass_4"}, ["grass_3", "hut_1"])
        lay(g, "grass_3", (2, 0))
        g.finish_chain()
        self.assertEqual((g.score, g.kinds()), (5 + 2 * 20, {(2, 0): "bush"}))

    def test_without_the_tested_rule_the_new_piece_goes_where_it_connects_best(self):
        board = {**PAIR, (0, 1): "bush_1", (0, 2): "bush_2"}
        g = started(board, ["grass_3", "hut_1"])
        lay(g, "grass_3", (2, 0))
        g.finish_chain()
        self.assertEqual(g.kinds(), {(2, 0): "bush", (0, 1): "bush", (0, 2): "bush"})
        g = started(board, ["grass_3", "hut_1"], ["merge_at_last"])
        lay(g, "grass_3", (2, 0))
        g.finish_chain()
        self.assertEqual(sorted(g.kinds().values()), ["tree"])

    def test_nothing_counts_before_the_start(self):
        g = Game({}, ["grass_1"], L.spares())
        lay(g, "grass_1", (0, 0))
        self.assertEqual((names(g), g.board), (["refused"], {}))

    def test_a_taken_cell_is_refused(self):
        g = started({(0, 0): "hut_1"}, ["grass_1"])
        lay(g, "grass_1", (0, 0))
        self.assertEqual((names(g)[-1], g.laid), ("refused", 0))

    def test_a_piece_that_was_not_dealt_ends_the_round(self):
        for piece in ("tree_u1", "bush_2"):          # from the shelf, or out of turn
            g = started({}, ["grass_1", "bush_2"])
            lay(g, piece, (0, 0))
            self.assertEqual((g.over, g.completed, g.reason, g.score), (True, False, "undealt_piece_laid", 0))
        g = started({}, ["grass_1", "bush_2"], ["dealt_piece_only"])
        lay(g, "tree_u1", (0, 0))
        self.assertFalse(g.over)
        self.assertEqual((names(g)[-2:], g.deal), (["undealt_piece_laid", "laid"], ["grass_1", "bush_2"]))

    def test_a_chain_on_its_way_does_not_hide_a_piece_that_was_not_dealt(self):
        lay_ = L.plan(0)
        g = started(lay_["board"], lay_["deal"])
        for piece, cell in zip(lay_["deal"], lay_["win"]):
            lay(g, piece, cell)
        free = next((c, r) for c in range(6) for r in range(6) if (c, r) not in g.board)
        lay(g, "tree_u1", free)
        self.assertEqual((g.completed, g.reason), (False, "undealt_piece_laid"))

    def test_moving_a_laid_piece_ends_the_round(self):
        g = started(PAIR, ["grass_3"])
        g.happen("left_its_cell", piece="grass_1")
        self.assertEqual((g.over, g.reason), (True, "laid_piece_moved"))
        g = started(PAIR, ["grass_3"], ["laid_pieces_stay"])
        g.happen("left_its_cell", piece="grass_1")
        self.assertFalse(g.over)

    def test_goal_missed(self):
        g = started({}, ["grass_1"])
        lay(g, "grass_1", (0, 0))
        g.finish_chain()
        self.assertEqual((g.over, g.completed, g.reason), (True, False, "goal_missed"))

    def test_the_clock_is_a_timeout(self):
        g = started({}, ["grass_1"])
        for _ in range(601):
            g.tick(1.0)
        self.assertTrue(g.timed_out and g.over and not g.completed)
        self.assertEqual(g.seconds, NUMBERS["round_s"][1])

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            Game({}, [], off=["no_such_rule"])
        self.assertIn("merge_at_last", RULES)


class PlansByTheRulesAlone(unittest.TestCase):
    def test_win_lose_and_shortcut(self):
        for seed in range(300):
            lay_ = L.plan(seed)
            self.assertEqual(sorted(lay_["win"]), sorted(lay_["lose"]), seed)
            win = list(zip(lay_["deal"], lay_["win"]))
            lose = list(zip(lay_["deal"], lay_["lose"]))
            self.assertEqual([p for p, _ in win][-1], "grass_3", seed)
            g = L.play(lay_["board"], win)
            self.assertEqual((g.completed, g.score, g.laid, g.merges), (True, 755, 5, 3), seed)
            g = L.play(lay_["board"], lose)
            self.assertEqual((g.completed, g.reason, g.score, g.merges, benchmark(g)), (False, "goal_missed", 155, 1, 60.0), seed)
            self.assertTrue(L.play(lay_["board"], lose, off=["merge_at_last"]).completed, seed)
            cells = (lay_["win"][lay_["deal"].index("tree_2")], lay_["good"])
            for off in ((), ("dealt_piece_only",)):
                g = started(lay_["board"], lay_["deal"], off)
                for piece, cell in zip(lay_["supply"], cells):
                    lay(g, piece, cell)
                    g.finish_chain()
                self.assertEqual(g.completed, bool(off), seed)
                self.assertIn("undealt_piece_laid", names(g))


class Layouts(unittest.TestCase):
    def test_layouts_have_no_problem_and_repeat(self):
        for seed in range(16):
            self.assertEqual(describe(seed)["problems"], [], seed)
            self.assertEqual(L.plan(seed), L.plan(seed))
        self.assertEqual(len({str(L.plan(s)["board"]) for s in range(16)}), 16)

    def test_no_single_piece_connects_the_waiting_ones_with_the_stray_ones(self):
        """Else the dealt tree alone could build the hut, or the dealt bush a tree, and the last grass would not matter."""
        for seed in range(300):
            board = {n: c for c, n in L.plan(seed)["board"].items()}
            for a, b in (("bush_1", "bush_3"), ("tree_1", "tree_3")):
                self.assertGreaterEqual(abs(board[a][0] - board[b][0]) + abs(board[a][1] - board[b][1]), 3, seed)

    def test_every_piece_has_its_own_place(self):
        for seed in range(50):
            all_ = L.pieces(L.plan(seed))
            self.assertEqual(len({p[0] for p in all_}), len(all_))
            self.assertEqual(len({(round(p[1], 3), round(p[2], 3)) for p in all_}), len(all_))
            self.assertTrue(all(kind(p[0]) in NUMBERS for p in all_))


if __name__ == "__main__":
    unittest.main()
