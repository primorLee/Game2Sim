"""The tools for a model, played by a script that uses nothing else. Skips itself without the simulator."""

import os
import unittest
from importlib.util import find_spec
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")   # the camera renders off screen
from env import robot as R  # noqa: E402

ARM = Path(__file__).resolve().parent.parent / "downloads" / "mujoco_menagerie" / R.ARM_FILE[0] / R.ARM_FILE[1]


@unittest.skipUnless(find_spec("mujoco") and find_spec("numpy") and ARM.exists(), "needs mujoco, numpy, and python env/fetch_assets.py")
class ToolsOnly(unittest.TestCase):
    def test_one_order_by_tools_alone(self):
        from agent.tools import PLACES, TOOLS, Tools
        from env import layout as L
        from env.trial import Task

        task = Task(0)
        tools = Tools(task, camera=(180, 320), privileged=True)     # the test uses "seen" to check the camera
        self.assertEqual({t["name"] for t in TOOLS}, {"look", "go", "pick", "place_on_griddle", "place_on_tray", "press", "release", "wait"})
        self.assertIn("error", tools.call("go", {"where": "stove"}))
        plain = Tools(task, camera=(180, 320)).call("look", {"camera": "player"})
        for secret in ("seen", "patty", "on_tray", "holding"):
            self.assertNotIn(secret, plain)     # only the picture and the screen of the game
        seen = tools.call("look", {"camera": "player"})
        self.assertEqual(seen["image"].shape, (180, 320, 3))
        self.assertEqual(seen["ticket"], ["bun", "patty", "cheese", "tomato"])
        self.assertFalse([p for p in PLACES if any(n in p for n in L.NAMES)])    # no place names a food: the agent has to look
        # a pick where no food lies still moves and takes time, and the fingers feel nothing: no free oracle
        t0 = task.game.seconds
        blind = tools.call("pick", {"food": "patty"})
        self.assertFalse(blind["closed_on_something"])
        self.assertGreater(task.game.seconds - t0, 3.0)
        self.assertNotIn("holding", blind)
        self.assertIn("no place of the tray", tools.call("place_on_tray", {})["said"])     # from the robot's own pose
        self.assertIn("no bell", tools.call("press", {"button": "bell"})["said"])
        # switch the stove on, and lay the patty on the griddle
        self.assertTrue(tools.call("go", {"place": "stove"})["done"])
        self.assertTrue(tools.call("press", {"button": "stove"})["done"])
        self.assertEqual(task.hud()["stove"], "on")
        # the test knows from the layout on which pantry place each food lies; a model has to look
        slot = {f["name"]: f["slot"] for f in task.layout["food"]}
        self.assertTrue(tools.call("go", {"place": f"pantry:{slot['patty']}"})["done"])
        self.assertIn("patty", tools.call("look", {"camera": "robot_head"})["seen"])
        self.assertTrue(tools.call("pick", {"food": "patty"})["closed_on_something"])
        self.assertEqual(task.hud()["holding"], ["patty"])
        self.assertIn("no griddle", tools.call("place_on_griddle", {})["said"])
        tools.call("go", {"place": "stove"})
        self.assertTrue(tools.call("place_on_griddle", {})["done"])
        for _ in range(4):
            if task.hud()["patty"] == "cooked":
                break
            tools.call("wait", {"seconds": 8})
        self.assertEqual(task.hud()["patty"], "cooked")
        self.assertTrue(tools.call("pick", {"food": "patty"})["done"])
        tools.call("go", {"place": "pass:spot0"})
        self.assertTrue(tools.call("place_on_tray", {})["done"])
        for spot, food in enumerate(("bun", "cheese", "tomato"), start=1):
            place = slot[food]
            tools.call("go", {"place": f"pantry:{place}"})
            self.assertTrue(tools.call("pick", {"food": food})["closed_on_something"], food)
            tools.call("go", {"place": f"pass:spot{spot}"})
            self.assertTrue(tools.call("place_on_tray", {})["done"], food)
        tools.call("wait", {"seconds": 1})
        self.assertEqual(task.hud()["on_tray"], ["bun", "cheese", "patty", "tomato"])
        tools.call("go", {"place": "pass:bell"})
        from env.skills import RoundOver

        try:
            tools.call("press", {"button": "bell"})
        except RoundOver:
            pass
        self.assertTrue(task.game.completed, task.game.events[-1])
        self.assertEqual(task.game.score, 6)


if __name__ == "__main__":
    unittest.main()
