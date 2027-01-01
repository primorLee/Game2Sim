import unittest
from itertools import permutations
from env.rules import Game, by, layout, faults, N


class TestRules(unittest.TestCase):
    def setUp(self):
        self.books = layout(1234)

    def score(self, ids, off=()):
        g = Game(self.books, off)
        g.update(dict(enumerate(ids)))
        g.submit()
        return g.completed

    def test_all_permutations(self):
        orders = set()
        for k in ("height", "thickness"):
            order = tuple(by(self.books, k))
            orders.update((order, order[::-1]))
        self.assertEqual(len(orders), 4)
        self.assertEqual({p for p in permutations(range(N)) if self.score(p)}, orders)

    def test_ablation(self):
        bad = by(self.books, "light")
        self.assertFalse(self.score(bad))
        self.assertTrue(self.score(bad, ["order"]))
        self.assertFalse(self.score(bad[:5], ["order"]))
        self.assertFalse(self.score([1] * N, ["order"]))
        with self.assertRaises(ValueError):
            Game(self.books, ["bogus"])

    def test_attack(self):
        for off in ([], ["unique"]):
            g = Game(self.books, off)
            for j in range(N):
                g.update({j: 0})
            g.submit()
            self.assertEqual(g.completed, bool(off))
            self.assertEqual(len(g.slots), 1)

    def test_safety_cap(self):
        g = Game(self.books)
        g.tick(60)
        g.submit()
        self.assertTrue(g.timed_out and not g.completed)
        self.assertEqual(g.events[-1]["event"], "simulation_cap")

    def test_generator(self):
        for s in range(1000, 1160):
            self.assertEqual(faults(layout(s)), [])
        for key, value in [
            ("x", 0.9),
            ("y", -0.1),
            ("height", 300),
            ("thickness", 80),
            ("x", self.books[1]["x"]),
            ("light", self.books[1]["light"]),
        ]:
            b = layout(1234)
            b[0][key] = value
            self.assertTrue(faults(b))
        self.assertTrue(faults(self.books[:-1]))
        for b in self.books:
            b["light"] = b["height"]
        self.assertIn("confounded cue", faults(self.books))
