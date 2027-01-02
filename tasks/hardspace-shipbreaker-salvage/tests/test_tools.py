"""The tools for a model, played by a script that uses nothing else. Skips itself without the simulator."""

import os
import unittest
from importlib.util import find_spec
from pathlib import Path

os.environ.setdefault("MUJOCO_GL", "egl")   # the camera renders off screen
import json  # noqa: E402

MANIFEST = json.loads((Path(__file__).resolve().parent.parent / "env" / "assets.json").read_text(encoding="utf-8"))
ARM = [Path(__file__).resolve().parent.parent / "downloads" / "mujoco_menagerie" / f / "LICENSE" for f in MANIFEST["folders"]]


@unittest.skipUnless(find_spec("mujoco") and find_spec("numpy") and all(p.exists() for p in ARM), "needs mujoco, numpy, and python env/fetch_assets.py")
class ToolsOnly(unittest.TestCase):
    def test_two_parts_by_tools_alone(self):
        from agent.tools import PLACES, TOOLS, Tools
        from env import layout as L
        from env.trial import Task

        task = Task(0)
        tools = Tools(task, camera=(180, 320), privileged=True)     # the test uses "seen" to check the camera
        self.assertEqual({t["name"] for t in TOOLS}, {"look", "go", "pick", "place_in_well", "release", "wait"})
        self.assertIn("error", tools.call("go", {"where": "furnace:0"}))
        plain = Tools(task, camera=(180, 320)).call("look", {"camera": "player"})
        for secret in ("seen", "holding"):
            self.assertNotIn(secret, plain)     # only the picture and the screen of the game
        self.assertEqual(plain["scanner"]["fuel_tank"]["material"], "aluminium fuel tank, volatile")
        seen = tools.call("look", {"camera": "player"})
        self.assertEqual(seen["image"].shape, (180, 320, 3))
        self.assertFalse([p for p in PLACES if any(n in p for n in L.NAMES)])    # no place names a part: the agent has to look
        # a pick where no part lies still moves and takes time, and the fingers feel nothing: no free oracle
        t0 = task.game.seconds
        blind = tools.call("pick", {"part": "computer"})
        self.assertFalse(blind["closed_on_something"])
        self.assertGreater(task.game.seconds - t0, 3.0)
        self.assertIn("no intake well", tools.call("place_in_well", {})["said"])     # from the robot's own pose
        # the test knows from the layout on which table place each part lies; a model has to look
        slot = {f["name"]: f["slot"] for f in task.layout["parts"]}
        for part, place in (("computer", "barge:0"), ("glass_pane", "furnace:0")):
            self.assertTrue(tools.call("go", {"place": f"table:{slot[part]}"})["done"])
            self.assertIn(part, tools.call("look", {"camera": "robot_head"})["seen"])
            self.assertTrue(tools.call("pick", {"part": part})["closed_on_something"], part)
            self.assertEqual(task.hud()["holding"], [part])
            self.assertTrue(tools.call("go", {"place": place})["done"])
            self.assertTrue(tools.call("place_in_well", {})["done"])
            tools.call("wait", {"seconds": 1})
        self.assertEqual(task.hud()["credits"], 600)
        self.assertEqual(task.game.score, 2)


if __name__ == "__main__":
    unittest.main()
