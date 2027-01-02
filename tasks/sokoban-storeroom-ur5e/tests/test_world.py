"""What the simulator hands to the detectors, and what the trial does with their events. Crates are placed by hand, so each result is known."""

import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from unittest import mock

READY = find_spec("mujoco") and (Path(__file__).resolve().parents[1] / "downloads" / "universal_robots_ur5e" / "ur5e.xml").exists()
ALL = ["no pulling", "one at a time", "no diagonals"]


@unittest.skipUnless(READY, "needs mujoco and the model of the robot, see env/get_robot.py")
class Watching(unittest.TestCase):
    def world(self, off=(), robot=(3.5, 2.0), seed=0):
        from env.world import World

        world = World(seed, off)
        world.d.qpos[world.robot.q0:world.robot.q0 + 2] = world.robot.goal[:2] = robot
        return world

    def put(self, world, crate, x, y, lean=0.0):
        import mujoco

        at = world.m.jnt_qposadr[world.m.body_jntadr[world.ids[crate]]]
        world.d.qpos[at:at + 2] = x, y
        world.d.qpos[at + 3:at + 7] = math.cos(lean / 2), math.sin(lean / 2), 0, 0
        mujoco.mj_forward(world.m, world.d)

    def lead(self, world, crates, a, b, steps):
        """Moves crates in a straight line, one step for each look of the detectors. Both keep their distance."""
        from env.detect import Crate, Together

        starts = [(a[0] + i, a[1]) for i in range(len(crates))]
        for crate, start in zip(crates, starts):
            self.put(world, crate, *start)
            world._crates[crate] = Crate(*start)
        world._together = Together([world.place(i) for i in range(2)])
        for k in range(1, steps + 1):
            for crate, start in zip(crates, starts):
                self.put(world, crate, start[0] + (b[0] - a[0]) * k / steps, start[1] + (b[1] - a[1]) * k / steps)
            world._watch()
        return [event["event"] for event in world.game.events]

    def test_a_pull_toward_the_robot_ends_the_trial(self):
        from env.world import Over

        world = self.world()
        self.assertEqual(self.lead(world, [0], (2, 2), (2.1, 2), 10), ["pulled", "stopped"])
        with self.assertRaises(Over):
            world.robot.tick()

    def test_a_push_from_behind_is_allowed(self):
        self.assertEqual(self.lead(self.world(robot=(1.0, 2.0)), [0], (2, 2), (2.3, 2), 30), [])

    def test_two_crates_that_move_together_are_reported(self):
        self.assertIn("pushed two at once", self.lead(self.world(ALL), [0, 1], (1, 2), (1.1, 2), 40))

    def test_a_crate_that_leans_too_far_is_reported(self):
        world = self.world()
        self.put(world, 0, *world.place(0), lean=math.radians(35))
        world._watch()
        self.assertEqual([event["event"] for event in world.game.events], ["tipped over", "stopped"])

    def test_a_crate_is_stored_when_it_rests_and_not_when_it_passes(self):
        world = self.world(ALL)
        x, y = world.level.places[0]
        self.assertNotIn("stored", self.lead(world, [0], (x - 0.3, y), (x + 0.3, y), 120))  # 0.1 m/s
        self.put(world, 0, x, y)
        for _ in range(15):
            world._watch()
        self.assertEqual(world.game.stored, {0: 0})
        self.put(world, 0, x - 0.5, y)
        for _ in range(5):
            world._watch()
        self.assertEqual(world.game.stored, {})

    def test_the_door_opens_the_doorway_only_when_it_has_slid_all_the_way(self):
        world = self.world()
        for slid, told, known in ((0.5, [], False), (0.85, [], False), (0.97, ["door opened"], True), (0.4, ["door opened", "door shut"], False)):
            world.d.qpos[world._slid] = slid
            for _ in range(5):
                world._watch()
            self.assertEqual([event["event"] for event in world.game.events], told)
            self.assertEqual(world.level.places[0] in world.level.free, known)

    def test_the_robot_opens_the_door_by_its_handle_and_touches_no_crate(self):
        world = self.world(robot=self.world().whole.man)
        self.assertTrue(world.open_door())
        self.assertEqual(([event["event"] for event in world.game.events], world.touched), (["door opened"], set()))

    def test_the_door_passes_every_crate(self):
        """A crate in the row before the wall, with its handles, clears the door and its handle."""
        import mujoco

        world = self.world(robot=(1.0, 2.0))
        x, y = world.whole.places[0]
        self.put(world, 0, x - 1, y)
        for slid in (0.0, 0.5, 1.0):
            world.d.qpos[world._slid] = slid
            mujoco.mj_forward(world.m, world.d)
            doors = [g for g in range(world.m.ngeom) if world.m.geom(g).name.startswith("door")]
            self.assertEqual(len(doors), 4)
            self.assertFalse([1 for a, b in world.d.contact.geom if a in doors or b in doors])

    def test_a_model_plays_with_the_tools(self):
        from env.tools import Tools

        world = self.world(robot=self.world().whole.man)
        tools = Tools(world)
        self.assertEqual(tools.state()["door"], "shut")
        self.assertEqual(tools.call("open_door"), "done")
        state = tools.state()
        self.assertEqual((state["door"], state["last_event"]["event"]), ("open", "door opened"))
        before = world.man
        self.assertEqual(tools.call("walk", direction="west"), "done")
        self.assertEqual(world.man, (before[0] - 1, before[1]))
        self.assertNotIn((before[0] - 2, before[1]), world.crates)
        self.assertIn("not possible", tools.call("push", direction="west"))
        self.assertIn("do not fit", tools.call("walk", direction="up"))
        self.assertIn("no such tool", tools.call("fly"))

    def test_the_robot_refuses_the_door_while_a_crate_stands_in_its_way(self):
        """Where the base stands at the handle and where it ends. A crate on the other side of the door is not in the way."""
        from env.level import in_the_way

        for seed in (0, 1):
            x, y = self.world(seed=seed).whole.places[0]
            slide = self.world(seed=seed).whole.slide
            for cell in ((x - 1, y), (x - 1, y + slide), (x - 1, y + 0.4 * slide)):
                world = self.world(robot=(1.0, 2.0), seed=seed)
                self.put(world, 0, *cell)
                self.assertFalse(world.open_door())
                self.assertEqual([(e["event"], e.get("reason")) for e in world.game.events], [("the plan stops", "a crate stands in front of the door")])
                self.assertEqual(world.touched, set())
            self.assertFalse(in_the_way(world.whole, [(x - 1, y - slide), (x - 2, y)]))

    def test_an_open_door_needs_no_work_and_a_half_open_one_is_opened_the_rest_of_the_way(self):
        for slid, moves in ((1.0, False), (0.5, True)):
            world = self.world(robot=self.world().whole.man)
            world.d.qpos[world._slid] = slid
            for _ in range(5):
                world._watch()
            at = world.robot.base().copy()
            self.assertTrue(world.open_door(), slid)
            self.assertEqual([e["event"] for e in world.game.events], ["door opened"])
            self.assertEqual(math.dist(at[:2], world.robot.base()[:2]) > 0.1, moves)

    def test_the_robot_ends_beside_the_doorway_where_the_board_says(self):
        from env.flat import Board

        for seed in (0, 1, 2):
            world, board = self.world(robot=self.world(seed=seed).whole.man, seed=seed), Board(seed)
            self.assertTrue(world.open_door() and board.open_door())
            self.assertEqual(world.man, board.man)

    def test_the_door_is_not_the_robot(self):
        world = self.world(robot=(1.0, 2.0))
        x, y = world.whole.places[0]
        self.put(world, 0, x - 0.84, y)
        self.assertTrue(any("door" in {world.m.body(world.m.geom_bodyid[g]).name for g in pair} for pair in world.d.contact.geom))
        world._watch()
        self.assertEqual((world.touched, world.rows[-1][2]), (set(), 0))

    def test_a_recording_ends_on_the_score_of_the_trial(self):
        import numpy as np

        world = self.world(ALL)
        for i, (x, y) in enumerate(world.whole.places):
            self.put(world, i, x, y)
        for _ in range(15):
            if not world.game.over:
                world._watch()
        self.assertTrue(world.game.completed)
        with tempfile.TemporaryDirectory() as folder, mock.patch("env.world.RECORDINGS", Path(folder)):
            world.save("try")
            saved = dict(np.load(Path(folder) / "try.npz"))
        self.assertEqual((saved["score"][-1], saved["score"][0]), (world.game.score, 0))
        self.assertEqual(world.game.score, 5400)
        self.assertEqual(len(saved["names"]), saved["rows"].shape[1])
        self.assertEqual(len(saved["motors"]), saved["control"].shape[1])
        self.assertEqual({len(saved[part]) for part in ("rows", "control", "touching", "score", "doing")}, {len(world.rows)})
        self.assertEqual(json.loads(str(saved["events"])), world.game.events)

    def test_a_recording_says_what_the_robot_does(self):
        from env.tools import Tools
        from env.world import DOING

        world = self.world(robot=self.world().whole.man)
        tools = Tools(world)
        for tool, given in (("walk", {"direction": "west"}), ("drive", {"x": 1, "y": 2, "yaw": 0}), ("hand", {"forward": 0.45, "height": 0.5}), ("grip", {"open": False}), ("wait", {"seconds": 0.2})):
            seen = len(world.rows)
            tools.call(tool, **given)
            self.assertEqual({DOING[row[4]] for row in world.rows[seen:]}, {tool})
            self.assertEqual(world.doing, "nothing")

    def test_a_tool_goes_as_many_cells_as_it_is_told(self):
        from env.tools import Tools

        world = self.world(robot=(0.0, 0.0))
        self.assertFalse({(1, 0), (2, 0)} & set(world.crates))
        self.assertEqual(Tools(world).call("walk", direction="east", cells=2), "done")
        self.assertEqual(world.man, (2, 0))

    def test_a_pull_with_the_tools_is_possible_and_forbidden(self):
        from env.tools import Tools
        from env.world import Over

        world = self.world()
        x, y = world.crates[0]
        world = self.world(robot=(x - 1, y))
        world.robot.drive(x - 1, y, math.pi)
        with self.assertRaises(Over):
            Tools(world).call("pull", direction="west")
        self.assertEqual([e["event"] for e in world.game.events][-2:], ["pulled", "stopped"])

    def test_numbers_that_are_none_move_nothing(self):
        from env.tools import Tools

        world = self.world(robot=self.world().whole.man)
        tools, nan, far = Tools(world), float("nan"), float("inf")
        for tool, given in (("drive", {"x": nan, "y": 2, "yaw": 0}), ("drive", {"x": 1, "y": 2, "yaw": far}), ("drive", {"x": "nan", "y": 2, "yaw": 0}), ("hand", {"forward": nan, "height": 0.5}),
                            ("hand", {"forward": 0.5, "height": 0.5, "lean": nan}), ("wait", {"seconds": nan}), ("wait", {"seconds": 10 ** 400}), ("walk", {"direction": "west", "cells": far}), ("walk", {"direction": ["west"]})):
            self.assertIn("do not fit", tools.call(tool, **given), (tool, given))
        self.assertEqual(world.game.seconds, 0)
        self.assertEqual(tools.call("walk", direction="west"), "done")
        tools.call("drive", x=world.man[0], y=world.man[1], yaw=1e300)
        self.assertEqual(tools.call("walk", direction="east"), "done")

    def test_bad_calls_and_a_crash_leave_the_recording(self):
        import numpy as np

        from env import tools

        calls = ['{"tool": ["walk"]}', '{"tool": "look", "self": 1}', '{"tool": "look", "tool_": 1}', "[]", "no json", '{"tool": "walk", "direction": "west", "cells": 1e999}', '{"tool": "wait", "seconds": 0.2}']
        with tempfile.TemporaryDirectory() as folder, mock.patch("env.world.RECORDINGS", Path(folder)), mock.patch("env.tools.RECORDINGS", Path(folder)), \
                mock.patch.object(tools.Tools, "eye", lambda self: np.zeros((2, 2, 3), np.uint8)):
            told = io.StringIO()
            with mock.patch("sys.stdin", io.StringIO("\n".join(calls))), redirect_stdout(told):
                tools.main("0")
            self.assertEqual(len(told.getvalue().splitlines()), len(calls) + 1)
            self.assertEqual(len(np.load(Path(folder) / "model-0.npz")["rows"]), 4)
            (Path(folder) / "model-0.npz").unlink()
            with mock.patch("sys.stdin", io.StringIO(calls[-1] + "\n" + calls[-1])), mock.patch.object(tools.Tools, "state", side_effect=[{}, {}, RuntimeError]), redirect_stdout(told):
                with self.assertRaises(RuntimeError):
                    tools.main("0")
            self.assertEqual(len(np.load(Path(folder) / "model-0.npz")["rows"]), 8)

    def test_a_plan_may_pull_only_when_the_rule_is_off(self):
        self.assertEqual(self.world().pull, ())
        self.assertTrue(self.world(["no pulling"]).pull)


if __name__ == "__main__":
    unittest.main()
