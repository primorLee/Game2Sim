"""The tools for a model. They have to work from pictures alone, and must not tell what a player could not see."""

import random
import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("mujoco"), "needs mujoco")
class Tools(unittest.TestCase):
    def setUp(self):
        from env.tools import Session
        from env.world import World
        self.world = World(3)
        self.session = Session(self.world, pictures=False)

    def at(self, places):
        from pilot.by_tools import seen
        found = seen(self.session, random.Random(0), places, off=0)
        self.assertIsNotNone(found, "the picture does not show it")
        return found

    def test_wrong_calls_cost_no_time(self):
        before = self.world.game.seconds
        for name, arguments in (("fly", {}), ("take", {}), ("take", {"picture": "sky", "x": 1, "y": 1}), ("take", {"picture": "room", "x": "a", "y": 1}),
                                ("take", {"picture": "room", "x": 5000, "y": 1}), ("wait", {"seconds": -1}), ("wait", {"seconds": float("nan")}), ("wait", {"seconds": True}),
                                ("put", {"picture": "room", "x": 640, "y": 400}), ("drive_to", {"picture": "room", "x": 100, "y": 700})):
            self.assertNotEqual(self.session.call(name, arguments)["text"], "Done.", (name, arguments))
        self.assertEqual(self.world.game.seconds, before)

    def test_the_handle_is_measured(self):
        w = self.world
        for pot in (0, 4):
            for off in (0, .02, -.03):
                w.lower(w.lay["rack"][pot] + off)
                x, y = self.session.handle()
                self.assertLess(abs(x - w.lay["rack"][pot]) + abs(y), .004)
        w.reach(high=1.07)
        w.lower((w.lay["rack"][0] + w.lay["stoves"][0]) / 2)
        self.assertIsNone(self.session.handle())

    def test_the_middle_of_a_stove_is_measured(self):
        for x in self.world.lay["stoves"]:
            for off in (0, .15, -.2):
                self.assertAlmostEqual(self.session.stove((x + off, 0, .8)), x, delta=.011)
        self.assertIsNone(self.session.stove((self.world.lay["rack"][1], .1, .8)), "a table is no stove")

    def test_one_pot_from_the_table_to_the_window(self):
        from env.layout import PASS, TOP
        from pilot.by_tools import on_pot, on_stove
        s, w = self.session, self.world
        for name, places in (("take", lambda: on_pot(s, 0)), ("put", lambda: on_stove(s, 0)), ("press", lambda: on_stove(s, 0))):
            self.assertEqual(s.call(name, self.at(places()))["text"], "Done.", name)
        self.assertEqual(s.answer()["data"]["stoves"].count({"pot": False, "dish": None, "seconds_on": 0}), 2)
        s.call("wait", {"seconds": 8})
        self.assertEqual(s.call("take", self.at(on_pot(s, 0)))["text"], "Done.")
        told = s.call("put", self.at([(w.lay["counter"][0], PASS, TOP)]))
        self.assertEqual((told["text"], [e["event"] for e in w.game.events], w.bumps), ("Done.", ["started", "taken", "served"], 0))

    def test_the_pot_in_the_fridge_needs_the_door(self):
        from pilot.by_tools import on_pot, pixel
        s, w = self.session, self.world
        pot = w.lay["in_fridge"][0]
        x, y, z = on_pot(s, pot)[0]
        shut = pixel(s, random.Random(0), (x, y, z), off=0)
        before = w.game.seconds
        self.assertIn("open the fridge", s.call("take", shut)["text"])
        self.assertEqual(w.game.seconds, before)
        self.assertEqual(s.call("open_fridge")["text"], "Done.")
        self.assertIn("already", s.call("open_fridge")["text"])
        self.assertEqual(s.call("take", self.at(on_pot(s, pot)))["text"], "Done.")
        self.assertGreater(w.d.xpos[w.pot[pot]][2], .85)
        self.assertEqual(([e["event"] for e in w.game.events], w.bumps), (["fridge_opened"], 0))

    def test_the_gripper_holds_one_pot(self):
        from pilot.by_tools import on_pot
        s = self.session
        self.assertIn("take a pot first", s.call("put", self.at(on_pot(s, 1)))["text"])
        s.call("take", self.at(on_pot(s, 0)))
        before = self.world.game.seconds
        for name in ("take", "press"):
            self.assertIn("put it down first", s.call(name, self.at(on_pot(s, 4)))["text"])
        self.assertEqual(self.world.game.seconds, before)

    def test_an_answer_gives_nothing_away(self):
        data = self.session.call("look")["data"]
        self.assertEqual(set(data), {"seconds_left", "portions", "stoves", "robot", "over"})
        self.assertEqual(set(data["stoves"][0]), {"pot", "dish", "seconds_on"})

    def test_an_answer_does_not_say_that_a_pot_is_raw(self):
        from env.layout import PASS, TOP
        from pilot.by_tools import on_pot
        s, w = self.session, self.world
        s.call("take", self.at(on_pot(s, 0)))
        told = s.call("put", self.at([(w.lay["counter"][0], PASS, TOP)]))
        self.assertEqual((told["text"], w.game.events[-1]["event"]), ("Done.", "served_raw"))

    def test_the_words_hold_the_numbers_of_the_rules(self):
        from env.tools import instructions
        words = instructions(self.world)
        for part in ("330 seconds", "bun 7.5 s", "mushroom 75 s", "5 times", "bun 8, egg 10, mushroom 40, roast 15", "75%", f"{self.world.game.target} portions"):
            self.assertIn(part, words)


if __name__ == "__main__":
    unittest.main()
