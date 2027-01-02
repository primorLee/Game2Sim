import unittest

from env.rules import Game


def advance(game, t, items=(), press=False, raised=False, plate=False, hover=False):
    if press:
        game.tick(t - 0.05, items, raised, plate, hover, False, True, True, tap=True)
    return game.tick(t, items, raised, plate, hover, press, True, True)


class CookingTests(unittest.TestCase):
    def first(self, off=(), early=False):
        g = Game(off)
        advance(g, 1, press=True)
        if early:
            advance(g, 2, press=True)
        advance(g, 3, [0, 1])
        self.assertIsNone(advance(g, 4.19, [0, 1]))
        self.assertEqual(advance(g, 4.2, [0, 1]), ((0, 1), 3))
        return g

    def test_selector_and_burner_are_independent(self):
        g = Game()
        g.tick(1, [], False, False, False, True, False, True)
        self.assertFalse(g.water)
        g.tick(1.9, [], False, False, False, False, True, False, tap=True)
        g.tick(2, [], False, False, False, True, True, False)
        self.assertTrue(g.water)
        for t in (3, 9):
            self.assertIsNone(
                g.tick(t, [0, 1], False, False, False, False, True, False)
            )
        self.assertEqual(g.batch, 0)

    def test_can_alone_and_empty_pitcher(self):
        g = self.first()
        advance(g, 5, raised=True, plate=True)
        g.tick(5.1, [], False, False, False, True, True, True)
        self.assertFalse(g.water)
        advance(g, 6, press=True)
        advance(g, 7, [3])
        self.assertEqual(advance(g, 8.2, [3]), ((3,), 4))
        self.assertTrue(g.completed)

    def test_nested_recipe(self):
        g = self.first()
        self.assertFalse(g.water)
        advance(g, 5, raised=True, plate=True)
        advance(g, 6, press=True)
        advance(g, 7, [3, 2])
        self.assertEqual(advance(g, 8.2, [3, 2]), ((2, 3), 4))
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 10)

    def test_early_fill_cannot_be_banked(self):
        for off in [(), ("consume_water",)]:
            g = self.first(off, True)
            self.assertEqual(g.water, bool(off))
            advance(g, 5, raised=True, plate=True)
            advance(g, 7, [3, 2])
            advance(g, 9, [3, 2])
            self.assertEqual(g.completed, bool(off))

    def test_hover_cannot_cook(self):
        for off in [(), ("containment",)]:
            g = self.first(off)
            advance(g, 5, raised=True, plate=True)
            advance(g, 6, press=True)
            advance(g, 7, [2], hover=True)
            advance(g, 9, [2], hover=True)
            self.assertEqual(g.completed, bool(off))
            if not off:
                g.finish("ended")
                self.assertIn("hover_only", [e["event"] for e in g.events])

    def test_recovery_and_lineage(self):
        g = self.first()
        advance(g, 5, press=True)
        advance(g, 6, [2, 3])
        advance(g, 8, [2, 3])
        self.assertFalse(g.completed)
        advance(g, 9, raised=True)
        advance(g, 10, [1, 2])
        advance(g, 12, [1, 2])
        self.assertTrue(g.over)
        self.assertFalse(g.completed)

    def test_interrupted_heat_restarts_timer(self):
        g = Game()
        advance(g, 0, press=True)
        advance(g, 1, [1, 2])
        advance(g, 2, [1])
        advance(g, 3, [1, 2])
        self.assertIsNone(advance(g, 4, [1, 2]))
        self.assertEqual(advance(g, 4.2, [1, 2]), ((1, 2), 3))

    def test_timeout_and_invalid_rule(self):
        g = Game()
        advance(g, 60)
        self.assertFalse(g.over)
        advance(g, 180)
        self.assertEqual(g.score, 0)
        self.assertTrue(g.timed_out)
        with self.assertRaises(ValueError):
            Game(("unknown",))
