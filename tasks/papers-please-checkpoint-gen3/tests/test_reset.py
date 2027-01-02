"""Reset and one short stretch of a trial in MuJoCo. Skips itself without the simulator or the robot model."""

import unittest
from importlib.util import find_spec
from pathlib import Path

import json  # noqa: E402

MANIFEST = json.loads((Path(__file__).resolve().parent.parent / "env" / "assets.json").read_text(encoding="utf-8"))
ARM = [Path(__file__).resolve().parent.parent / "downloads" / "mujoco_menagerie" / f / "LICENSE" for f in MANIFEST["folders"]]


@unittest.skipUnless(find_spec("mujoco") and find_spec("numpy") and all(p.exists() for p in ARM), "needs mujoco, numpy, and python env/fetch_assets.py")
class Reset(unittest.TestCase):
    def test_same_seed_same_start_and_nothing_moves(self):
        from env.trial import Task

        a, b = Task(4), Task(4)
        self.assertEqual(a.start, b.start)
        before = {n: a.sim.pos(n) for n in a.names if n.startswith("stamp")}
        a.skills.wait(1.0)
        for n, p in before.items():
            self.assertLess(abs(a.sim.pos(n) - p).max(), 0.002)
        self.assertEqual(a.game.events[0]["event"], "arrived")
        doc = a.document()
        self.assertEqual(doc["nationality"], a.layout["entrants"][0]["country"])
        p = a.sim.pos("passport0")
        self.assertLess(abs(p[1] - 0.55), 0.03)          # in the inbound tray
        self.assertGreater(a.sim.up("passport0"), 0.99)

    def test_tools_read_only_at_the_pad(self):
        from agent.tools import TOOLS, Tools
        from env.trial import Task

        task = Task(0)
        tools = Tools(task)
        self.assertEqual({t["name"] for t in TOOLS}, {"look", "read_passport", "go", "pull_bar", "pick", "place", "press_stamp", "release", "wait"})
        self.assertIsNone(tools.call("read_passport", {})["passport"])     # the passport is still in the inbound tray
        self.assertIn("error", tools.call("go", {"place": "nowhere"}))
        tools.call("go", {"place": "inbound"})
        tools.call("pick", {})
        tools.call("go", {"place": "pad"})
        tools.call("place", {})
        page = tools.call("read_passport", {})["passport"]
        self.assertEqual(page["nationality"], task.layout["entrants"][0]["country"])


if __name__ == "__main__":
    unittest.main()
