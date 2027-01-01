import unittest

from env.rules import DEADLINE_S, Game


class RulesTests(unittest.TestCase):
    def test_completion_at_deadline(self):
        game = Game(1, 120, ())
        game.tick = DEADLINE_S * 120
        game.delivery("delivered", "box_1")
        game.finish_step()
        self.assertTrue(game.completed)
        self.assertFalse(game.timed_out)

    def test_deadline_toggle(self):
        for rules_off in ((), ("deadline",)):
            game = Game(5, 120, rules_off)
            game.tick = DEADLINE_S * 120
            game.finish_step()
            self.assertEqual(game.timed_out, not rules_off)
