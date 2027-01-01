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

        world = World(0, 2, off)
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

    def test_a_plan_may_pull_only_when_the_rule_is_off(self):
        self.assertEqual(self.world().pull, ())
        self.assertTrue(self.world(["no pulling"]).pull)


if __name__ == "__main__":
    unittest.main()
