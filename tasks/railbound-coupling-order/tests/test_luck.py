"""What holds on every board, and how far fixed habits get. Scans 200 seeds, and among them all of the table. No simulator."""

import unittest

import luck
from env import layout as lay
from env.habits import DROPPED, FIRST, SECOND, chance, loses
from env.track import order_of, spacing, ways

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
            ways_right, ways_short = (ways(layout, plan["starts"], plan["exit_row"]) for layout in (right, short))
            self.assertEqual(order_of(ways_right), (0, 1, 2), seed)
            self.assertNotEqual(order_of(ways_short), (0, 1, 2), seed)
            self.assertGreaterEqual(min(spacing(ways_right), spacing(ways_short)), lay.GAP, seed)
            self.assertGreaterEqual(len(right), max(9, len(short) + 2), seed)
            self.assertLessEqual(len(right), lay.MOST, seed)

    def test_the_boards_differ(self):
        self.assertEqual(len({str((p["starts"], p["exit_row"], p["rocks"])) for p in self.plans.values()}), len(SEEDS))
        orders = {order_of(ways(lay.solve(p, False), p["starts"], p["exit_row"])) for p in self.plans.values()}
        self.assertEqual(len(orders), 5, "every wrong order comes up in the smallest layouts")

    def test_the_hints_are_right(self):
        """env/draws.json only saves time. For these seeds the search from the start comes to the same draw."""
        known = lay.known()
        for seed in sorted((seed for seed in SEEDS if str(seed) in known), key=lambda seed: known[str(seed)])[:3]:
            self.assertEqual(lay.first_good(seed)[0], known[str(seed)])

    def test_no_habit_gets_far(self):
        got = luck.count(SEEDS)
        self.assertLess(got["random"], 0.05)
        self.assertLess(got["no crash"], 0.08)
        for name, share in got["named"].items():
            self.assertLess(share, 0.10, name)
        for habit, _, elsewhere in got["halves"]:
            self.assertLess(elsewhere, 0.10, luck.told(habit))

    def test_the_habits_on_the_list_never_win(self):
        for habit in DROPPED:
            self.assertIn(habit[0], FIRST)
            self.assertIn(habit[1], SECOND)
        for seed in list(SEEDS)[:40]:
            rows, right = luck.board(seed)
            good = {i for i, r in enumerate(right) if r}
            self.assertTrue(good)
            self.assertTrue(loses(rows, good))
            self.assertEqual([chance(habit, rows, good) for habit in DROPPED], [0.0] * len(DROPPED))


if __name__ == "__main__":
    unittest.main()
