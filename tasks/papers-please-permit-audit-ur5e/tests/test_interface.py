"""The way in for a model. Needs MuJoCo and the robot, and draws nothing."""

import unittest

from env import layout as lay

try:
    from by_tools import pixel, play
    from env import arms
    from interface import Session

    MISSING = None if all((arms.DOWNLOADS / folder).is_dir() for folder in arms.this_robot().folders) else "the model of the robot is missing, run env/get_robot.py"
except ImportError as fault:
    MISSING = str(fault)


@unittest.skipIf(MISSING, MISSING)
class Interface(unittest.TestCase):
    def setUp(self):
        self.play = Session(seed=3)

    def test_look_tells_numbers_and_no_secrets(self):
        seen = self.play.look(pictures=False)
        self.assertEqual(sorted(seen), ["citations", "clock", "completed", "credits", "credits_needed", "over", "robot", "seconds", "travellers_left"])
        for traveller in self.play.level.plan["travellers"]:
            self.assertNotIn(traveller["passport"]["number"], str(seen) + self.play.briefing)

    def test_a_pixel_gives_its_place(self):
        self.play.start("call_next")
        while not self.play.level.at_desk():
            self.play.wait(0.5)
        x, y, z, _ = self.play.level.pose_of("passport")
        found = self.play.point("desk", *pixel(self.play, "desk", (x, y, z + lay.PASSPORT[2])))
        for a, b in zip(found, (x, y, z + lay.PASSPORT[2])):
            self.assertAlmostEqual(a, b, delta=0.001)

    def test_what_makes_no_sense_is_refused(self):
        self.assertRaises(ValueError, self.play.start, "sing")
        for tool, words in (("pick_up", {"x": 5, "y": 0, "z": 0}), ("stamp", {"color": "blue", "y": -0.03}), ("stamp", {"color": "red", "y": 0.3}), ("put_down", {"x": 0.5, "y": 0.1, "z": 0.4})):
            self.assertTrue(self.play.start(tool, **words).startswith("refused"), tool)
        for tool, words, missing in (("look_at", {"x": 0.5}, "y"), ("pick_up", {"x": 0.5, "y": 0.0}, "z"), ("put_down", {}, "x and y and z"), ("stamp", {"y": -0.03}, "color"), ("stamp", {"color": "red"}, "y")):
            self.assertEqual(self.play.start(tool, **words), f"refused: {tool} needs {missing}")
        self.assertEqual(self.play.start("look_at", x="left", y=None), "refused: x, y, z, and heading are numbers")
        self.assertIsNone(self.play.task)
        self.assertEqual(self.play.start("rest"), "started")
        self.assertTrue(self.play.start("rest").startswith("refused"))

    def test_the_tools_are_enough_for_one_traveller(self):
        """The first traveller only. by_tools.py plays a whole day."""
        level, happen = self.play.level, self.play.game.happen

        def stop_after_one(event, **facts):
            happen(event, **facts)
            if event == "handed_back":
                self.play.game.over = True

        self.play.game.happen = stop_after_one
        play(level)
        self.assertEqual((self.play.game.right, self.play.game.citations), (1, 0))


if __name__ == "__main__":
    unittest.main()
