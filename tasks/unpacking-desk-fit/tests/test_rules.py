import unittest

from env.rules import DWELL, LIMIT, Puzzle


class Validation(unittest.TestCase):
    def test_dwell_and_removal(self):
        game = Puzzle(["book"])
        for _ in range(DWELL - 1):
            game.evaluate({"book": (True, 0, True)})
        self.assertFalse(game.valid)
        game.evaluate({"book": (True, 0, True)})
        self.assertEqual(game.valid, {"book"})
        game.evaluate({"book": (True, 0, False)})
        self.assertFalse(game.valid)

    def test_no_shared_space(self):
        game = Puzzle(["red", "blue"])
        for _ in range(DWELL):
            game.evaluate({"red": (True, 1, True), "blue": (True, 1, True)})
        self.assertFalse(game.valid)

    def test_allow_anywhere_still_requires_unpacking_and_release(self):
        game = Puzzle(["case"], ["fit"])
        game.opened = True
        for _ in range(DWELL):
            game.evaluate({"case": (True, None, False)})
        self.assertFalse(game.valid)
        for _ in range(DWELL):
            game.evaluate({"case": (False, None, True)})
        self.assertFalse(game.valid)
        for _ in range(DWELL):
            game.evaluate({"case": (True, None, True)})
        game.finish()
        self.assertEqual(game.outcome, "complete")

    def test_cap_and_submission_have_distinct_endings(self):
        game = Puzzle(["item"])
        game.finish(submit=True)
        self.assertEqual(game.outcome, "incomplete")
        game = Puzzle(["item"])
        game.tick = LIMIT
        game.finish()
        self.assertEqual(game.outcome, "administrative_timeout")
