"""What the simulator hands to the detectors, and what the trial does with their events. Crates are placed by hand, so each result is known."""

import math
import unittest
from importlib.util import find_spec
from pathlib import Path

READY = find_spec("mujoco") and (Path(__file__).resolve().parents[1] / "downloads" / "franka_emika_panda" / "panda.xml").exists()
ALL = ["no pulling", "one at a time", "no diagonals"]


@unittest.skipUnless(READY, "needs mujoco and the model of the robot, see env/get_robot.py")
class Watching(unittest.TestCase):
    def world(self, off=(), robot=(3.5, 2.0)):
        from env.world import World

        world = World(0, off)
        world.d.qpos[world.robot.q0:world.robot.q0 + 2] = robot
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
        for slid, told, known in ((0.5, [], False), (0.97, ["door opened"], True), (0.4, ["door opened", "door shut"], False)):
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
        self.assertIn("not possible", tools.call("push", direction="west") if (before[0] - 2, before[1]) not in world.crates else "not possible")
        self.assertIn("do not fit", tools.call("walk", direction="up"))
        self.assertIn("no such tool", tools.call("fly"))

    def test_a_plan_may_pull_only_when_the_rule_is_off(self):
        self.assertEqual(self.world().pull, ())
        self.assertTrue(self.world(["no pulling"]).pull)


if __name__ == "__main__":
    unittest.main()
