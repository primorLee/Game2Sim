"""The way in for a model: what it says, what it refuses, and what it must not give away."""

import unittest
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
READY = find_spec("mujoco") and (HERE / "downloads").is_dir()


class Words(unittest.TestCase):
    def test_the_briefing_says_what_the_manual_does(self):
        """Reads the lines on Memory back, and compares them with the table."""
        if not find_spec("mujoco"):
            self.skipTest("needs MuJoCo")
        import re

        from env.manual import MEMORY, STRIP
        from interface import WORDS, briefing

        text = briefing()
        for stage, row in MEMORY.items():
            line = next(line for line in text.splitlines() if line.startswith(f"- Stage {stage}."))
            self.assertEqual(re.findall(r"Display (\d): ([^.]*)\.", line), [(str(d), WORDS[how].format(n)) for d, (how, n) in row.items()])
        for color, digit in STRIP.items():
            self.assertIn(f"{color} strip: {digit}", text)


@unittest.skipUnless(READY, "needs MuJoCo and the robot")
class Tools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from interface import Session

        cls.play = Session(seed=100)
        while cls.play.task is not None:
            cls.play.wait(10)

    def test_look_gives_nothing_away(self):
        self.assertEqual(set(self.play.look(pictures=False)), {"over", "completed", "robot"})

    def test_it_refuses_what_makes_no_sense(self):
        self.assertIn("refused", self.play.start("press", x=0.0, y=0.5, z=0.0))
        self.assertIn("refused", self.play.start("turn_to", side="bottom"))
        self.assertIn("refused", self.play.start("release"))
        with self.assertRaises(ValueError):
            self.play.start("explode")

    def test_a_pixel_finds_its_wire(self):
        from env import layout as lay
        from interface import pixel

        plan, yaw = self.play.level.plan, self.play.level.yaw()
        u, v = lay.CELLS[plan["cells"]["wires"]]
        for slot in plan["slots"]:
            place = lay.place(plan, u + lay.wire_u(slot), v, lay.RISE + 0.006, yaw)
            found = self.play.point("wrist", *pixel(self.play, place))
            self.assertLess(abs(lay.on_bomb(plan, *found, yaw)[0] - u - lay.wire_u(slot)), 0.004)


if __name__ == "__main__":
    unittest.main()
