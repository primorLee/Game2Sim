"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env.rules import RULES, Game


class Rules(unittest.TestCase):
    # TODO one test per row of RULES.md: send the event, look at the score and at whether the level is over.

    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game(off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["a rule that does not exist"])


if __name__ == "__main__":
    unittest.main()
