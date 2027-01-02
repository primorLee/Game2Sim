import unittest

from env.rules import Game, legal, schedule
from policies.plans import choice


def play(seed, mode, off=()):
    g = Game(off)
    for dice in schedule(seed):
        g.reveal(dice)
        if not g.over and g.roll:
            g.close(choice(g.open, g.roll, mode))
        if g.over:
            break
    return g


class Rules(unittest.TestCase):
    def test_seed_family(self):
        for s in range(160):
            a, b = play(s, "win"), play(s, "lose")
            self.assertEqual((a.completed, a.penalty), (True, 0))
            self.assertEqual((b.events[-1]["event"], b.penalty), ("no_move", 9))
            self.assertEqual(sum(e["event"] == "close" for e in a.events), 8)
            self.assertEqual(a.events[:-5][:11], b.events[:11])
            self.assertTrue(play(s, "lose", ["stop_on_miss"]).completed)
            self.assertEqual(play(s, "shortcut").events[-1]["event"], "wrong_sum")
            self.assertTrue(play(s, "shortcut", ["exact_sum"]).completed)

    def test_alternatives(self):
        self.assertEqual(list(legal({4, 5, 9}, 9)), [(9,), (4, 5)])
        self.assertFalse(list(legal({9}, 5)))

    def test_nonempty_and_unique(self):
        for tiles in [(), (2, 2), (10,)]:
            g = Game()
            g.reveal((2, 2))
            g.close(tiles)
            self.assertEqual(g.events[-1]["event"], "not_open")
            self.assertEqual(g.penalty, 45)

    def test_no_reuse(self):
        g = Game()
        g.reveal((1, 2))
        g.close((3,))
        g.reveal((2, 1))
        g.close((3,))
        self.assertEqual(g.penalty, 42)
        self.assertEqual(g.events[-1]["event"], "not_open")

    def test_extra_press_and_finality(self):
        g = Game()
        g.reveal((1, 2))
        g.reveal((1, 1))
        g.close((3,))
        self.assertEqual(g.events[-1]["event"], "unrequested_roll")
        self.assertEqual(g.penalty, 45)

    def test_timeout(self):
        g = Game()
        g.stop("watchdog")
        self.assertTrue(g.timed_out and not g.completed)

    def test_bad_dice(self):
        with self.assertRaises(ValueError):
            Game().reveal((7, 2))
