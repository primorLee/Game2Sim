import unittest
from env.rules import Game, SLOT


def ideal(switch=False, duck=True, off=()):
    game = Game(40, off)
    for cue in game.cues:
        game.tick(SLOT)
        if cue.kind == "duck":
            game.happen("clear" if duck else "head_hit")
        else:
            hand = cue.pad
            if hand == "center":
                hand = game.owner
                if switch:
                    hand = "left" if hand == "right" else "right"
            game.happen("contact", pad=cue.pad, hand=hand)
    return game


class Rules(unittest.TestCase):
    def test_streak(self):
        g = ideal()
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 7)
        self.assertAlmostEqual(g.seconds, 8 * SLOT)

    def test_memory(self):
        self.assertEqual(ideal(True).events[-1]["event"], "hand_switch")
        self.assertTrue(ideal(True, off=["same_hand"]).completed)

    def test_head(self):
        self.assertEqual(ideal(duck=False).events[-1]["event"], "head_hit")
        self.assertTrue(ideal(duck=False, off=["head_gate"]).completed)

    def test_wrong_hand(self):
        for seed in range(8):
            g = Game(seed)
            g.happen("contact", pad=g.cues[0].pad, hand="none")
            self.assertTrue(g.over)
            self.assertEqual(g.score, 0)

    def test_terminal(self):
        for event in ["fall", "miss", "timeout"]:
            g = Game(4)
            g.happen(event)
            g.tick(1)
            self.assertEqual(g.seconds, 0)
            self.assertEqual(g.timed_out, event == "timeout")
            self.assertFalse(g.completed)
        with self.assertRaises(ValueError):
            Game(4, ["other"])
