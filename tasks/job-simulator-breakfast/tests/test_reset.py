"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"  # the name you import, such as mujoco or isaaclab


@unittest.skipUnless(find_spec(SIMULATOR.partition(".")[0]), f"needs {SIMULATOR}")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start(self):
        from env.kitchen import Kitchen  # imported here, so that this file loads without the simulator

        # The starts are compared as text, because == between two arrays gives one answer per number.
        first, second, other = (str(Kitchen(seed).start()) for seed in (0, 0, 1))
        self.assertEqual(first, second)
        self.assertNotEqual(first, other, "another seed moves the plate, the printer, the bacon, and the egg")

    def test_the_level_stands_still_for_a_minute(self):
        from tests.test_actions import watch

        game, k, start = watch(0, lambda k: iter(()), 60.0)
        self.assertEqual(game.events, [])
        self.assertEqual(game.score, 0)
        for name in ("bacon", "egg"):
            self.assertLess(max(abs(a - b) for a, b in zip(k.pos(name), start[name])), 0.002, name)
        for name in ("drawer", "ticket", "dial"):
            self.assertLess(abs(k.joint(name) - start[name]), 0.002, name)
        self.assertLess(k.joint("bell lift"), -0.09, "the bell stays hidden")


if __name__ == "__main__":
    unittest.main()
