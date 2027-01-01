"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env import level
from env.flat import Board, play
from env.rules import BREAKS, RULES, Game
from policies.plans import farthest_first, nearest_first, pull_it_back

SEEDS = range(7000, 7100)


class Rules(unittest.TestCase):
    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game(off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["a rule that does not exist"])

    def test_a_stored_crate_counts_and_stops_counting_when_it_leaves(self):
        game = Game()
        game.happen("stored", crate=0, place=0)
        self.assertEqual(game.score, 100)
        game.happen("left its place", crate=0)
        self.assertEqual((game.score, game.over), (0, False))

    def test_all_crates_stored_completes_the_level_whichever_stands_where(self):
        for first, second in ((0, 1), (1, 0)):
            game = Game(crates=2)
            game.happen("stored", crate=0, place=first)
            self.assertFalse(game.over)
            game.happen("stored", crate=1, place=second)
            self.assertTrue(game.over and game.completed)
            self.assertEqual(game.score, 5200)

    def test_every_eighth_push_costs_ten_points(self):
        game = Game()
        for count, score in ((7, 0), (1, -10), (7, -10), (1, -20)):
            for _ in range(count):
                game.happen("pushed", crate=0)
            self.assertEqual(game.score, score)

    def test_a_forbidden_move_stops_the_level_unless_its_rule_is_off(self):
        for event, rule in BREAKS.items():
            game = Game()
            game.happen(event, crate=0)
            self.assertEqual((game.over, game.completed), (True, False), event)
            game = Game(off=[rule])
            game.happen(event, crate=0)
            self.assertFalse(game.over, event)

    def test_every_forbidden_move_has_its_rule(self):
        self.assertEqual(BREAKS, {"pulled": "no pulling", "pushed two at once": "one at a time", "moved diagonally": "no diagonals"})

    def test_a_tipped_crate_stops_the_level(self):
        game = Game(off=list(RULES))
        game.happen("tipped over", crate=0)
        self.assertEqual((game.over, game.completed), (True, False))

    def test_nothing_counts_after_the_end(self):
        game = Game()
        game.happen("pulled", crate=0)
        seen = len(game.events)
        game.happen("stored", crate=0, place=0)
        game.tick(1.0)
        self.assertEqual((len(game.events), game.seconds, game.score), (seen, 0.0, 0))

    def test_time_alone_ends_nothing(self):
        game = Game()
        game.tick(1e5)
        self.assertFalse(game.over or game.timed_out)


class Moves(unittest.TestCase):
    ROW = frozenset((x, 0) for x in range(4))

    def after(self, crates, man, pull=(), free=ROW, frame=frozenset()):
        room = level.Level(free, (), crates, man, frame, 1)
        return {(move.kind, move.direction): (crates, man) for move, crates, man in level.moves(room, crates, man, pull)}

    def test_a_push_moves_the_crate_one_cell_and_the_man_behind_it(self):
        self.assertEqual(self.after(((1, 0),), (0, 0)), {("push", (1, 0)): (((2, 0),), (1, 0))})

    def test_no_push_against_a_wall_or_a_second_crate(self):
        self.assertNotIn(("push", (1, 0)), self.after(((3, 0),), (2, 0)))
        self.assertEqual(self.after(((1, 0), (2, 0)), (0, 0)), {})

    def test_a_pull_exists_only_when_it_is_allowed(self):
        self.assertNotIn(("pull", (1, 0)), self.after(((0, 0),), (1, 0)))
        self.assertEqual(self.after(((0, 0),), (1, 0), pull=level.HANDLES)["pull", (1, 0)], (((1, 0),), (2, 0)))

    def test_the_frame_lets_the_man_through_and_no_crate(self):
        frame = frozenset(((1, 0), (2, 0)))
        self.assertEqual(self.after(((1, 0),), (0, 0), frame=frame), {})
        self.assertIn(("walk", (1, 0)), self.after((), (1, 0), frame=frame))

    def test_no_pull_through_the_frame(self):
        frame, free = frozenset(((1, 0), (2, 0))), frozenset((x, 0) for x in range(5))
        self.assertNotIn(("pull", (-1, 0)), self.after(((2, 0),), (1, 0), pull=level.HANDLES, free=free, frame=frame))

    def test_handles_are_on_two_faces_only(self):
        self.assertEqual(set(level.HANDLES), {(1, 0), (-1, 0)})

    def test_there_are_four_directions(self):
        square = frozenset((x, y) for x in range(3) for y in range(3))
        self.assertEqual({d for _, d in self.after((), (1, 1), free=square)}, {(1, 0), (-1, 0), (0, 1), (0, -1)})


class Plans(unittest.TestCase):
    def test_the_same_seed_gives_the_same_level(self):
        self.assertEqual(level.make(7), level.make(7))

    def test_the_plans_end_as_the_rules_say(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                self.assertTrue(play(farthest_first, seed).game.completed)
                lost = play(nearest_first, seed)
                self.assertFalse(lost.game.completed or lost.game.over)
                self.assertTrue(play(nearest_first, seed, off=["no pulling"]).game.completed)

    def test_the_winning_plan_opens_the_door_and_stores_four_crates(self):
        for seed in SEEDS:
            told = [event["event"] for event in play(farthest_first, seed).game.events]
            self.assertEqual((told[0], told.count("door opened"), told.count("stored"), told[-1]), ("door opened", 1, 4, "completed"))

    def test_nobody_gets_into_the_doorway_before_the_door_is_open(self):
        for seed in SEEDS:
            board = Board(seed)
            self.assertIsNone(level.way(board.level, board.crates, board.man, {board.level.places[0]}))
            self.assertTrue(board.open_door())
            self.assertIsNotNone(level.way(board.level, board.crates, board.man, {board.level.places[0]}))

    def test_the_door_stays_shut_while_a_crate_stands_in_front_of_it(self):
        for seed in SEEDS:
            x, y = level.make(seed).places[0]
            slide = level.make(seed).slide
            for cell, opens in (((x - 1, y), False), ((x - 1, y + slide), False), ((x - 1, y - slide), True), ((x - 2, y), True)):
                board = Board(seed)
                board.man, board.crates = (0, 0) if cell != (0, 0) else (0, 1), (cell, *board.crates[1:])
                self.assertEqual((board.open_door(), board.door_open), (opens, opens))
                self.assertNotIn(board.man, board.crates)

    def test_an_open_door_moves_nobody(self):
        board = Board(7000)
        self.assertTrue(board.open_door())
        board.man = (0, 0)
        self.assertTrue(board.open_door())
        self.assertEqual((board.man, [event["event"] for event in board.game.events]), ((0, 0), ["door opened"]))

    def test_the_board_reports_pulls_and_empty_places(self):
        board = play(nearest_first, 7000, off=["no pulling"])
        told = [event["event"] for event in board.game.events]
        self.assertIn("pulled", told)
        self.assertEqual(told.count("left its place") + len(board.level.places), told.count("stored"))
        self.assertIn("left its place", told)
        self.assertEqual(told.count("pushed"), board.game.pushes)

    def test_the_shortcut_is_stopped_by_its_rule_and_works_without(self):
        for seed in SEEDS:
            stopped = play(pull_it_back, seed)
            self.assertEqual((stopped.game.completed, stopped.game.events[-1]["reason"]), (False, "no pulling"))
            self.assertTrue(play(pull_it_back, seed, off=["no pulling"]).game.completed)

    def test_a_crate_in_the_doorway_is_final(self):
        """Not only the losing plan is stuck there: no legal moves at all complete the level."""
        for seed in SEEDS:
            with self.subTest(seed=seed):
                board = play(nearest_first, seed)
                self.assertIn(board.level.places[0], board.crates)
                self.assertIsNone(level.search(board.level, board.crates, board.man, board.level.places))


if __name__ == "__main__":
    unittest.main()
