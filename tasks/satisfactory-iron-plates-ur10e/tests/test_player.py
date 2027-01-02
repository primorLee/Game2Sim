import unittest
from unittest.mock import patch

from env.player import Player
from env.trial import play
from policies import plans


class InterfaceTests(unittest.TestCase):
    def test_custom_policy(self):
        seen = []
        with patch.object(plans, "extra_plan", seen.append, create=True):
            play("extra_plan", object())
            play(seen.append, object())
        self.assertEqual(len(seen), 2)
        for action in seen:
            self.assertIsInstance(action, Player)
            self.assertFalse(hasattr(action, "read"))
            self.assertFalse(hasattr(action, "pick_position"))
