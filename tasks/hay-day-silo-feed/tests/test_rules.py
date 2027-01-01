import unittest
from itertools import permutations

from env.layout import describe, layout
from env.rules import Game


def play(order, off=()):
    g = Game(order[0], order[1:], off)
    for i in range(5):
        g.receive(i, True)
        while g.ready and not g.end:
            g.press()
    return g


class TestSilo(unittest.TestCase):
    def test_all_orders(self):
        orders = set(permutations("WWWWCC"))
        self.assertEqual(len(orders), 15)
        self.assertEqual(sum(play(o).queued == 4 for o in orders), 4)
        for o in orders:
            self.assertEqual(play(o, ["capacity"]).queued, 4)

    def test_all_valid_paths_by_preload(self):
        for preload, expected in (("W", {"CWWCW", "CWCWW"}), ("C", {"WWWCW", "WWCWW"})):
            candidates = {
                "".join(o[1:]) for o in permutations("WWWWCC") if o[0] == preload
            }
            self.assertEqual(
                {o for o in candidates if play(preload + o).end == "success"}, expected
            )
            self.assertTrue(all(o[0] != preload for o in expected))

    def test_one_choice(self):
        for prefix in ("WCWW", "CWWW"):
            win = play(prefix + "CW")
            lose = play(prefix + "WC")
            self.assertEqual((win.queued, win.end), (4, "success"))
            self.assertEqual((lose.queued, lose.end), (2, "silo_deadlock"))
            self.assertEqual((lose.wheat, lose.corn), (4, 0))
            self.assertFalse(lose.receive(4, True))
            self.assertEqual(play(prefix + "WC", ["capacity"]).queued, 4)

    def test_inventory(self):
        g = Game("C", "WWWWC")
        g.press()
        self.assertEqual(g.queued, 0)
        self.assertFalse(g.receive(0, False))
        self.assertTrue(g.receive(0, True))
        self.assertFalse(g.receive(0, True))
        self.assertFalse(g.receive(1, True))
        g.press()
        self.assertEqual((g.wheat, g.corn, g.queued), (0, 1, 1))
        self.assertTrue(g.receive(1, True))
        self.assertFalse(g.receive(2, True))
        g.press()
        self.assertEqual((g.wheat, g.corn, g.queued), (0, 0, 2))

    def test_preload_changes_first_choice(self):
        for crop in "CW":
            g = Game(crop, crop)
            g.receive(0, True)
            self.assertEqual(g.end, "silo_deadlock")

    def test_shortcut_control(self):
        g = Game("C", "WWWWC", ("release",))
        self.assertTrue(g.receive(0, False))
        self.assertEqual(g.events[-2]["event"], "unreleased_credit")
        self.assertFalse(g.receive(0, False))

    def test_bad_slot_cannot_alias_or_mutate_the_silo(self):
        g = Game("W", "CWWCW")
        for idx in (-1, 5, True, 1.0):
            with self.assertRaises(ValueError):
                g.receive(idx, True)
        self.assertFalse(g.admitted)
        self.assertEqual((g.wheat, g.corn, len(g.events)), (2, 0, 1))

    def test_layout(self):
        for i in range(200, 360):
            self.assertEqual(layout(i), layout(i))
            self.assertEqual(describe(i)["problems"], [])
