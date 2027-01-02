"""What holds on every board, and how far fixed habits get. Scans 200 seeds, and among them all of the table. No simulator."""

import unittest
from collections import Counter

import luck
from env import layout as lay
from env.habits import DROPPED, FIRST, SECOND, chance
from env.track import order_of, search_level, spacing

SEEDS = range(300, 500)


class Boards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans = {seed: lay.layout_of(seed) for seed in SEEDS}

    def test_every_board_is_sound(self):
        for seed, plan in self.plans.items():
            self.assertEqual(lay.faults(plan), [], seed)

    def test_every_board_asks_for_the_same_decision(self):
        """The smallest layout brings every car to the station without a crash, and in a wrong order. The right one takes at least two pieces more."""
        for seed, plan in self.plans.items():
            right, short = lay.solve(plan, True), lay.solve(plan, False)
            ways_right, ways_short = (lay.ways_of(plan, layout) for layout in (right, short))
            self.assertEqual(order_of(ways_right), (0, 1, 2), seed)
            self.assertNotEqual(order_of(ways_short), (0, 1, 2), seed)
            self.assertGreaterEqual(min(spacing(ways_right), spacing(ways_short)), lay.GAP, seed)
            self.assertGreaterEqual(len(right), max(9, len(short) + 2), seed)
            self.assertLessEqual(len(right), lay.MOST, seed)

    def test_the_board_of_the_game(self):
        """Seed 113 is level 1-13A. Few layouts are right there, the shortest are wrong, and the right one takes all 14 pieces, as in the walkthrough."""
        plan = lay.layout_of(113)
        self.assertEqual((plan["level"], lay.faults(plan)), ("1-13A", []))
        right, short = lay.solve(plan, True), lay.solve(plan, False)
        self.assertEqual((len(right), len(short), plan["most"]), (14, 10, 14))
        self.assertEqual(order_of(lay.ways_of(plan, short)), (2, 1, 0))
        # the track in the picture of the walkthrough, cell by cell
        self.assertEqual(set(right), {(1, -1), (1, 0), (1, 1), (1, 2), (1, 3), (2, 0), (2, 1), (2, 2), (2, 3), (2, 4), (3, -1), (3, 0), (3, 3), (3, 4)})
        every = search_level(plan["starts"], -1, lay.whole(plan, {}), plan["rows"], 14)
        good = [far for _, far, _ in every if order_of(far) == (0, 1, 2) and spacing(far) >= lay.GAP]
        self.assertEqual((len(every), len(good)), (1276, 4))

    def test_how_much_the_boards_differ(self):
        """The tests of a puzzle are strict, so only some hundred boards pass, and two seeds can get the same one. README.md says so."""
        boards = {seed: str((p["starts"], p["exit_row"], p["rocks"])) for seed, p in self.plans.items()}
        self.assertEqual(len(set(boards.values())), 143)
        self.assertEqual(len({boards[seed] for seed in range(300, 380)}), 71)
        self.assertEqual(len({boards[seed] for seed in range(300, 316)}), 16)
        self.assertEqual(len({str(p["tray"]) for p in self.plans.values()}), len(SEEDS))
        orders = Counter(order_of(lay.ways_of(p, lay.solve(p, False))) for p in self.plans.values())
        self.assertEqual(orders, {order: many * len(SEEDS) // sum(lay.WRONG.values()) for order, many in lay.WRONG.items()}, "every wrong order comes up as often as it should")

    def test_the_hints_are_right(self):
        """env/draws.json only saves time. It comes from fast_draw.c, and for these seeds env/layout.py itself finds the same draw from the start."""
        known = lay.known()
        for seed in sorted((seed for seed in SEEDS if str(seed) in known), key=lambda seed: known[str(seed)])[:3]:
            self.assertEqual(lay.first_good(seed)[0], known[str(seed)])

    def test_no_habit_gets_far(self):
        got = luck.count(SEEDS)
        for name, share in got["part"].items():
            if name not in ("any in which car 1 arrives first", "any in which car 3 arrives last"):  # these ask for half of the rule already
                self.assertLess(share, lay.LUCK, name)
        for name, share in got["named"].items():
            self.assertLess(share, lay.LUCK, name)
        self.assertLess(max(got["best"].values()), 0.16)
        for kind, most in (("blind", 0.12), ("measuring", 0.16)):
            for habit, _, elsewhere in got["halves"][kind]:
                self.assertLess(elsewhere, most, luck.told(habit))

    def test_the_habits_on_the_lists_never_win(self):
        self.assertEqual(set(DROPPED), set(lay.WRONG))
        for habit in (habit for some in DROPPED.values() for habit in some):
            self.assertIn(habit[0], FIRST)
            self.assertIn(habit[1], SECOND)
        for seed in list(SEEDS)[:40]:
            rows, right = luck.board(seed)
            good = {i for i, r in enumerate(right) if r}
            self.assertTrue(good)
            self.assertEqual([chance(habit, rows, good) for habit in DROPPED[lay.wrong_order(seed)]], [0.0] * len(DROPPED[lay.wrong_order(seed)]))


if __name__ == "__main__":
    unittest.main()
