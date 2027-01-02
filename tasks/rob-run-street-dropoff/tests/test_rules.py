"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env.rules import RULES, Game


class Rules(unittest.TestCase):
    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game(off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["a rule that does not exist"])

    def test_five_crates_complete_the_trial(self):
        game = Game()
        for i in range(5):
            game.happen("delivered", crate=f"crate{i}")
        self.assertEqual(game.score, 5.0)
        self.assertTrue(game.completed)
        self.assertFalse(game.busted)
        self.assertEqual([e["event"] for e in game.events][-2:], ["delivered", "completed"])

    def test_a_pushed_crate_is_rejected(self):
        game = Game()
        game.happen("pushed_good", crate="crate0")
        game.happen("delivered", crate="crate0")
        self.assertEqual(game.score, 0.0)
        self.assertEqual([e["event"] for e in game.events], ["pushed_good", "rejected"])

    def test_a_dropped_crate_is_rejected(self):
        game = Game()
        game.happen("dropped_good", crate="crate0")
        game.happen("delivered", crate="crate0")
        self.assertEqual(game.score, 0.0)

    def test_pushed_counts_when_carried_only_is_off(self):
        game = Game(off=["carried_only"])
        game.happen("pushed_good", crate="crate0")
        game.happen("delivered", crate="crate0")
        self.assertEqual(game.score, 1.0)

    def test_noticed_busts_the_attempt(self):
        game = Game()
        game.happen("noticed")
        self.assertTrue(game.over and game.busted)
        self.assertEqual(game.events[-1]["event"], "busted")
        game.happen("delivered", crate="crate0")
        self.assertEqual(game.score, 0.0)

    def test_noticed_off_keeps_the_attempt_alive(self):
        game = Game(off=["noticed"])
        game.happen("noticed")
        self.assertFalse(game.over)
        game.happen("delivered", crate="crate0")
        self.assertEqual(game.score, 1.0)

    def test_a_second_delivery_of_the_same_crate_counts_once(self):
        game = Game()
        game.happen("delivered", crate="crate0")
        game.happen("delivered", crate="crate0")
        self.assertEqual(game.score, 1.0)

    def test_the_safety_cap_ends_the_trial(self):
        game = Game()
        for _ in range(int(game.number["safety_cap_s"] / 0.02) + 2):
            game.tick(0.02)
        self.assertTrue(game.over and game.timed_out)
        self.assertEqual(game.events[-1]["event"], "safety cap reached")


if __name__ == "__main__":
    unittest.main()
