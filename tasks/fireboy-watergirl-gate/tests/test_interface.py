"""The way in for a model. policies/by_tools.py plays a whole level through it."""

import unittest
from importlib.util import find_spec
from pathlib import Path

READY = find_spec("mujoco") and (Path(__file__).parent.parent / "downloads").is_dir()


@unittest.skipUnless(READY, "needs mujoco and the model of the robot")
class Tools(unittest.TestCase):
    def test_a_level_can_be_won_with_the_tools(self):
        from env.trial import run

        told = run("by_tools", 100)
        self.assertTrue(told["completed"], told["events"][-1])
        self.assertEqual(told["benchmark_score"], 100.0)

    def test_it_does_not_tell_what_a_player_has_to_see(self):
        from env.interface import Session

        play = Session(seed=100)
        told = play.look(pictures=False)
        self.assertEqual(set(told), {"seconds", "gems", "over", "completed", "robots"})
        self.assertEqual(set(told["robots"]["red"]), {"pose", "busy", "last"})
        self.assertEqual(play.start("red", "stow"), "started")
        self.assertTrue(play.start("red", "press").startswith("refused"))
        with self.assertRaises(ValueError):
            play.start("red", "teleport")

    def test_a_grasp_says_the_same_with_and_without_a_gem(self):
        from env.interface import Session

        play = Session(seed=100)
        play.start("red", "grasp")
        while play.tasks["red"] is not None:
            play.wait(30)
        self.assertEqual(play.look(pictures=False)["robots"]["red"]["last"], "grasp: the movement is complete")


if __name__ == "__main__":
    unittest.main()
