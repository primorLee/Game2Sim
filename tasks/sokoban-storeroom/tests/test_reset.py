"""The environment itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec
from pathlib import Path

READY = find_spec("mujoco") and (Path(__file__).resolve().parents[1] / "downloads" / "franka_emika_panda" / "panda.xml").exists()


@unittest.skipUnless(READY, "needs mujoco and the model of the robot, see env/get_robot.py")
class Reset(unittest.TestCase):
    def test_the_same_seed_gives_the_same_start_whatever_the_rules(self):
        from env.world import World

        first, second, off = World(0, 2).start(), World(0, 2).start(), World(0, 2, ["no pulling"]).start()
        self.assertEqual(first, second)
        self.assertEqual(first, off)
        self.assertNotEqual(first, World(2, 2).start())

    def test_nobody_acts_for_a_minute_and_nothing_happens(self):
        from env.world import World

        for crates in (2, 3):
            world = World(1, crates)
            start = world.start()
            world.robot.wait(60)
            self.assertEqual((world.game.events, world.game.score, world.game.over), ([], 0, False))
            for name, where in world.start().items():
                if name.startswith("crate"):
                    for a, b in zip(where, start[name]):
                        self.assertAlmostEqual(a, b, delta=0.002)


if __name__ == "__main__":
    unittest.main()
