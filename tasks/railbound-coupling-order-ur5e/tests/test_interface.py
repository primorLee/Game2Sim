"""The way in for a model. No picture is drawn here. These tests skip themselves where MuJoCo or the robot is missing, as on GitHub."""

import math
import unittest

from env import layout as lay

try:
    from by_tools import pixel, play
    from env import arms, scene
    from env.rules import Game
    from env.world import World
    from interface import TOOLS, Session, briefing

    READY = arms.downloaded(arms.this_robot())
except ImportError:
    READY = False


@unittest.skipUnless(READY, "needs MuJoCo and the model of the robot")
class Interface(unittest.TestCase):
    def test_a_level_can_be_won_with_the_tools(self):
        level = World(lay.layout_of(1), Game())
        self.assertTrue(play(level).look(pictures=False)["completed"])
        self.assertEqual((set(level.on_car.values()), level.on_track), ({0.0}, 0.0), "a fair round touches no car, and no track once the cars run")

    def test_a_piece_can_be_laid_moved_and_put_back(self):
        play = Session(seed=2)
        level, number = play.level, next(k for k, thing in enumerate(play.level.plan["tray"]) if thing[0] == "curve")
        taken = {tuple(s[:2]) for s in level.plan["starts"]} | {tuple(r) for r in level.plan["rocks"]}
        cells = [(c, r) for c in range(5) for r in range(4) if (c, r) not in taken]
        for cell, turns in ((cells[2], 1), (cells[-3], 0)):
            x, y, _, before = level.pose_of(f"piece {number}")
            self.assertEqual(play.start("lay", x=x, y=y, column=cell[0], row=cell[1], quarter_turns=turns), "started")
            self.assertEqual(play.start("rest"), "refused: the robot is still busy")
            play.wait(40)
            play.wait(0.3)
            self.assertEqual(level.cell_of[number][0], cell)
            after = level.pose_of(f"piece {number}")[3]
            self.assertLess(abs((after - before - turns * math.pi / 2 + math.pi) % (2 * math.pi) - math.pi), math.radians(6))
        x, y, *_ = level.pose_of(f"piece {number}")
        self.assertEqual(play.start("put_back", x=x, y=y), "started")
        play.wait(40)
        play.wait(0.3)
        self.assertNotIn(number, level.cell_of)
        self.assertLess(min(math.dist(level.pose_of(f"piece {number}")[:2], slot) for slot in lay.TRAY), 0.004)
        self.assertFalse(play.game.over)

    def test_what_is_refused(self):
        play = Session(seed=2)
        x, y, *_ = play.level.pose_of("piece 0")
        column, row, _ = play.level.plan["starts"][0]
        self.assertIn("refused", play.start("lay", x=0.9, y=-0.5, column=0, row=0, quarter_turns=0))
        self.assertIn("refused", play.start("lay", x=x, y=y, column=7, row=0, quarter_turns=0))
        self.assertIn("refused", play.start("lay", x=x, y=y, column=column, row=row, quarter_turns=0))
        self.assertIn("refused", play.start("put_back", x=x, y=y))
        with self.assertRaises(ValueError):
            play.start("fly")
        for words in ({}, {"x": x, "y": y}, {"x": "left", "y": y, "column": 1, "row": 1, "quarter_turns": 0}, {"x": x, "y": float("nan"), "column": 1, "row": 1, "quarter_turns": 0},
                      {"x": x, "y": y, "column": 1.5, "row": 1, "quarter_turns": 0}, {"x": x, "y": y, "column": None, "row": 1, "quarter_turns": 0}):
            self.assertIn("refused", play.start("lay", **words))

    def test_a_pixel_and_its_place(self):
        play = Session(seed=3)
        for number in (0, 5, 15):
            x, y, *_ = play.level.pose_of(f"piece {number}")
            place = play.point("above", *pixel(play, (x, y, lay.TOP)))
            self.assertLess(math.dist(place[:2], (x, y)), 0.004)

    def test_a_pixel_of_what_stands_still(self):
        """The camera above hangs in the world, and the table, the board, the ponds, and the engine belong to the world too."""
        play = Session(seed=3)
        plan, track = play.level.plan, lay.cell_at(0, play.level.plan["exit_row"])[0]
        taken = {tuple(s[:2]) for s in plan["starts"]} | {tuple(r) for r in plan["rocks"]}
        empty = next((c, r) for c in range(5) for r in range(4) if (c, r) not in taken)
        for x, y, z in ((*lay.cell_at(*empty), lay.BED), (*lay.cell_at(*plan["rocks"][0]), lay.TOP), (0.30, -0.45, lay.BED), (0.85, -0.45, 0.0), (track, lay.CORNER[1] - 5 * lay.PITCH - lay.ENGINE_FRONT - 0.03, 0.05)):
            place = play.point("above", *pixel(play, (x, y, z)))
            self.assertIsNotNone(place, (x, y, z))
            self.assertLess(math.dist(place[:2], (x, y)), 0.010, (x, y, z))
        play.start("rest")  # a robot on wheels has to be at the table before its hand sees it
        play.wait(40)
        self.assertIsNotNone(play.point("hand", 640, 360))

    def test_nothing_is_given_away(self):
        """What a model gets without a picture holds no kind of a piece, no number of a car, and no way."""
        play = Session(seed=3)
        self.assertEqual(set(play.look(pictures=False)), {"seconds_left", "over", "completed", "ended_by", "robot"})
        self.assertIn("car 1 first", briefing(play.level.plan))
        self.assertEqual(set(TOOLS), {"lay", "put_back", "rest", "pull_lever"})


if __name__ == "__main__":
    unittest.main()
