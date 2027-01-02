"""The tools of agent/tools.py. The schema tests need nothing; the others need MuJoCo and the Panda."""

import importlib.util
import unittest

from agent import tools as T
from env import layout as L
from env import world as W

HAVE = importlib.util.find_spec("mujoco") is not None and (W.PANDA / "panda.xml").exists()


class Schema(unittest.TestCase):
    def test_every_tool_has_a_method_and_a_schema(self):
        for t in T.TOOLS:
            self.assertTrue(hasattr(T.Tools, t["name"]), t["name"])
            self.assertEqual(t["input_schema"]["type"], "object")

    def test_every_place_has_a_pose_where_the_base_fits(self):
        p = T.places(L.plan(0))
        self.assertEqual(sorted(p), sorted(T.PLACES))
        for name, pose in p.items():
            self.assertIsNone(L.base_hits(*pose), name)


@unittest.skipUnless(HAVE, "needs mujoco and python env/fetch_assets.py")
class Tools(unittest.TestCase):
    def test_wrong_calls_say_so(self):
        from env.trial import Task

        tools = T.Tools(Task(0))
        self.assertIn("error", tools.call("fly", {}))
        self.assertIn("error", tools.call("go", {"place": "roof"}))
        self.assertIn("error", tools.call("go", {}))
        self.assertFalse(tools.call("plant", {"lane": 2})["done"])     # it stands at the collector, not at lane 2

    def test_press_at_the_collector_then_go_to_a_lane(self):
        from env.trial import Task

        task = Task(2)
        tools = T.Tools(task)
        tools.call("wait", {"seconds": 10.5})
        self.assertTrue(tools.call("press_sun", {})["done"])
        self.assertEqual(task.game.sun, 75)
        self.assertTrue(tools.call("go", {"place": "lane3"})["done"])
        self.assertFalse(tools.call("press_sun", {})["done"])


if __name__ == "__main__":
    unittest.main()
