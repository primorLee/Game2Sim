"""The tools for a model. They have to work from pictures alone, and must not tell what a player could not see."""

import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Tools(unittest.TestCase):
    def setUp(self):
        from env.tools import Session
        from env.world import World
        self.world = World(3)
        self.session = Session(self.world, pictures=False)

    def test_wrong_calls_cost_no_time(self):
        before = self.world.game.seconds
        for name, arguments in (("fly", {}), ("water", {}), ("water", {"picture": "sky", "x": 1, "y": 1}), ("water", {"picture": "farm", "x": "a", "y": 1}),
                                ("water", {"picture": "farm", "x": 5000, "y": 1}), ("wait", {"seconds": -1}), ("wait", {"seconds": float("nan")}), ("wait", {"seconds": True}),
                                ("water", {"picture": "farm", "x": 640, "y": 5})):
            self.assertNotEqual(self.session.call(name, arguments)["text"], "Done.", (name, arguments))
        self.assertEqual(self.world.game.seconds, before)

    def test_the_gripper_holds_one_thing(self):
        before, at = self.world.game.seconds, {"picture": "farm", "x": 640, "y": 400}
        for name in ("water", "press_pump", "put_can_back"):
            self.assertIn("take it first", self.session.call(name, at if name != "put_can_back" else {})["text"])
        self.assertEqual(self.world.game.seconds, before)
        self.session.call("take_can")
        before = self.world.game.seconds
        for name in ("pick", "drop", "take_can"):
            self.assertIn("put it back first", self.session.call(name, at if name != "take_can" else {})["text"])
        self.assertEqual(self.world.game.seconds, before)

    def test_the_middle_of_a_plot_is_measured(self):
        import numpy as np
        for x, y in (self.world.lay["plots"][i] for i in self.world.lay["dry"]):
            mx, my = self.session.bed("farm", np.array([x + .04, y - .05, .04]))
            self.assertLess(abs(mx - x) + abs(my - y), .012)
        self.assertEqual(self.session.bed("farm", np.array([0.0, -1.0, 0.0])), (0.0, -1.0))

    def test_the_walls_of_the_bin_are_measured(self):
        from env.layout import BIN, BIN_BACK
        w = self.world
        bx, by = w.lay["bin"]
        for off, aside in ((0, 0), (.2, .15), (-.2, -.15), (-.28, -.3)):
            w.go(bx - BIN_BACK, by + aside)
            w.face(bx, by + aside)
            for found, true in zip(self.session.walls(bx + off, by + aside), (bx - BIN[0], by - BIN[1], by + BIN[1])):
                self.assertAlmostEqual(found, true, delta=.015)
        w.go(0, -1.0)
        w.face(1, -1.0)
        self.assertIsNone(self.session.walls(1, -1.0))

    def test_the_arm_does_not_hide_the_bin(self):
        from env.layout import BIN, BIN_BACK
        w = self.world
        x, y, _ = w.lay["crops"][w.lay["ripe"][0]]
        w.go(x, y - .65)
        w.face(x, y)
        w.pluck(*self.session.stem(x, y))
        bx, by = w.lay["bin"]
        for aside in (-.3, -.2, -.1, 0, .1, .2, .3):
            w.go(bx - BIN_BACK - .1, by + aside)
            w.face(bx, by + aside)
            for off in (-.2, 0, .2):
                found = self.session.walls(bx + off, by + aside)
                self.assertIsNotNone(found, (aside, off))
                for got, true in zip(found, (bx - BIN[0], by - BIN[1], by + BIN[1])):
                    self.assertAlmostEqual(got, true, delta=.015)

    def test_an_answer_gives_nothing_away(self):
        self.assertEqual(set(self.session.call("look")["data"]), {"clock", "seconds_left", "gold", "water", "robot", "over"})

    def test_a_tool_cannot_be_told_from_its_answer_whether_it_worked(self):
        from env.world import SOIL
        from pilot.by_tools import pixel
        import random
        self.assertEqual(self.session.call("take_can")["text"], "Done.")
        x, y = self.world.lay["plots"][self.world.lay["dry"][0]]
        told = self.session.call("water", pixel(self.session, random.Random(0), x, y, SOIL))
        self.assertEqual((told["text"], self.world.game.events[-1]["event"]), ("Done.", "sprayed_empty"))

    def test_a_point_beside_a_plant_finds_it(self):
        import random
        import numpy as np
        from env.world import SET, STEM
        from pilot.by_tools import pixel
        s = self.session
        for crop in self.world.lay["ripe"]:
            x, y, _ = self.world.lay["crops"][crop]
            at = pixel(s, random.Random(0), x, y, SET + STEM, off=0)
            for dx, dy in ((0, 0), (2, 2), (-2, 2), (2, -2), (-2, -2)):
                u, v = at["x"] + dx, at["y"] + dy
                q = s.plant("farm", u, v, s.point("farm", u, v))
                self.assertLess(float(np.hypot(q[0] - x, q[1] - y)), .05, (crop, dx, dy))
            far = s.point("farm", at["x"] + 20, at["y"])
            self.assertIs(s.plant("farm", at["x"] + 20, at["y"], far), far)

    def test_the_stem_is_found_from_above(self):
        w = self.world
        crop = w.lay["ripe"][0]
        px, py = w.lay["plots"][crop]
        w.go(px, py - .65)
        x, y, _ = w.lay["crops"][crop]
        w.face(x, y)
        mx, my, _ = self.session.stem(x + .015, y - .015)
        self.assertLess(abs(mx - x) + abs(my - y), 0.008)


if __name__ == "__main__":
    unittest.main()
