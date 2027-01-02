"""The kitchen itself. The check on GitHub has no simulator, so these tests skip themselves there."""

import unittest
from importlib.util import find_spec

SIMULATOR = "mujoco"
OFF = ("order patience", "food patience", "delivery patience")


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Kitchen(unittest.TestCase):
    def world(self, seed=0, off=OFF):
        from env.world import World  # imported here, so that this file loads without the simulator

        return World(seed, off, record=False)

    def names(self, world, *events):
        return [event["event"] for event in world.game.events if event["event"] in events]

    def test_the_same_seed_gives_the_same_start(self):
        self.assertEqual(str(self.world().start()), str(self.world().start()))
        self.assertNotEqual(str(self.world().start()), str(self.world(1).start()))

    def test_the_look_touches_nothing_and_weighs_nothing(self):
        import numpy as np
        from env.level import make
        from env.scene import build

        seen, plain = build(make(3)), build(make(3), plain=True)
        self.assertGreater(seen.ngeom, plain.ngeom)
        for name in ("body_mass", "body_inertia", "body_ipos", "body_iquat", "qpos0", "dof_damping"):
            np.testing.assert_array_equal(getattr(seen, name), getattr(plain, name), name)

        def touching(model):
            able = np.flatnonzero(model.geom_contype | model.geom_conaffinity)
            return [(model.geom(i).name, model.geom_bodyid[i], *model.geom_size[i], *model.geom_pos[i], *model.geom_friction[i]) for i in able]

        self.assertEqual(touching(seen), touching(plain))

    def test_no_plain_shape_is_left_in_the_picture(self):
        from env.level import make
        from env.scene import build

        model = build(make(3))
        robot = model.body("base_link").id
        left = [model.geom(i).name for i in range(model.ngeom) if model.body_rootid[model.geom_bodyid[i]] != robot
                and (model.geom_contype[i] or model.geom_conaffinity[i]) and model.geom_group[i] < 3]
        self.assertEqual(left, ["floor"])

    def test_nothing_happens_by_itself(self):
        for seed in (0, 1):
            world = self.world(seed)
            before = {name: world.place(name) for name in world.things}
            world.wait(60)
            for name, place in before.items():
                self.assertLess(abs(world.place(name) - place).max(), 0.002, name)
            self.assertEqual({event["event"] for event in world.game.events}, {"ready to order"})

    def test_an_order_is_taken_by_pressing_the_button(self):
        world = self.world()
        world.wait(11)
        world.take_order(1)
        self.assertEqual([world.seen(table)["phase"] for table in (0, 1)], ["order", "food"])
        self.assertEqual(self.names(world, "order taken"), ["order taken"])

    def test_a_steak_goes_on_the_hob_and_into_a_dish_and_to_a_table(self):
        world = self.world(off=(*OFF, "right dish"))
        world.wait(11)
        world.take_order(0)
        world.cook(0)
        self.assertEqual(world.on_hob, [0])
        world.plate(0)
        self.assertEqual(world.on_hob, [])
        world.serve(0, 0)
        world.wait(1)
        self.assertEqual(self.names(world, "on hob", "off hob", "served", "thrown", "not taken"), ["on hob", "off hob", "served"])

    def test_dropping_a_dish_from_a_height_is_a_throw(self):
        world = self.world(off=(*OFF, "right dish"))
        world.wait(11)
        world.take_order(0)
        world.plate(0)
        world._release = lambda: None  # the hand stays shut over the table
        world.serve(0, 0)
        self.assertEqual(self.names(world, "served", "thrown"), [])
        world.robot.grip = 0.0
        world.wait(2)
        self.assertIn("thrown", self.names(world, "served", "thrown"))
        self.assertNotIn("served", self.names(world, "served", "thrown"))


@unittest.skipUnless(find_spec(SIMULATOR), f"needs {SIMULATOR}")
class Watching(unittest.TestCase):
    """What the kitchen reports, with things put somewhere by the test. Only a test may do that."""

    TABLE, SEAT = -1.16, 0.25

    def setUp(self):
        from env.world import World

        self.world = World(0, (*OFF, "right dish"), record=False)
        self.world.wait(10.5)
        for table in (0, 1):
            self.world.game.happen("order taken", table=table)
        self.y = self.world.level.tables[0]

    def put(self, name, x, y, z, turned=(1, 0, 0, 0), speed=(0, 0, 0)):
        d, joint = self.world.d, self.world.m.joint(int(self.world.m.body(name).jntadr[0]))
        d.qpos[joint.qposadr[0]:joint.qposadr[0] + 7] = (x, y, z, *turned)
        d.qvel[joint.dofadr[0]:joint.dofadr[0] + 6] = (*speed, 0, 0, 0)

    def dish(self, *steaks, x=TABLE, z=0.75, **more):
        """Dish 0 on table 0, with steaks in a pile."""
        self.put("dish0", x, self.y + self.SEAT, z, **more)
        for k, steak in enumerate(steaks):
            self.put(f"steak{steak}", x, self.y + self.SEAT, z + 0.0255 + 0.0305 * k, **more)

    def told(self, *events, wait=1.5):
        if wait:
            self.world.wait(wait)
        return [event["event"] for event in self.world.game.events if event["event"] in events]

    def test_a_dish_with_one_steak_is_served(self):
        self.dish(0)
        self.assertEqual(self.told("served", "thrown"), ["served"])

    def test_a_pile_of_steaks_is_not(self):
        self.dish(0, 1)
        self.assertEqual(self.told("served"), [])

    def test_a_dish_beside_the_table_is_not(self):
        self.dish(0, x=-0.6, z=0.002)
        self.assertEqual(self.told("served"), [])

    def test_a_dish_on_something_is_not(self):
        self.put("dish1", self.TABLE, self.y + self.SEAT, 0.75)
        self.dish(0, z=0.785)
        self.assertEqual(self.told("served"), [])

    def test_a_dish_that_still_moves_is_not(self):
        self.dish(0)
        for _ in range(80):
            self.world.wait(0.01)
            self.put("dish0", *self.world.place("dish0"), speed=(0, 0.2, 0))
        self.assertEqual(self.told("served", wait=0), [])

    def test_a_dish_that_falls_is_thrown_and_not_served(self):
        self.dish(0, z=0.80)
        self.assertIn("thrown", self.told("served", "thrown"))
        self.assertEqual(self.told("served"), [])

    def test_a_steak_that_is_thrown_into_a_dish_is_not_served(self):
        self.dish()
        self.put("steak0", self.TABLE, self.y + self.SEAT, 0.86)
        self.assertEqual(self.told("served", "thrown"), ["thrown"])

    def test_a_dish_that_the_robot_touches_is_not_served(self):
        for name in ("dish0", "steak0"):
            self.setUp()
            touching = self.world._touching

            def held():
                robot, support, hot, pressed = touching()
                return robot | {name}, support, hot, pressed

            self.world._touching = held
            self.dish(0)
            self.assertEqual(self.told("served"), [], name)

    def test_a_steak_cooks_only_with_its_middle_on_the_hob(self):
        hob = self.world.level.hobs[0]
        self.put("steak0", 1.12, hob + 0.055, 0.7855)
        self.assertEqual(self.told("on hob"), [])
        self.put("steak0", 1.12, hob + 0.02, 0.7855)
        self.assertEqual(self.told("on hob"), ["on hob"])

    def test_a_steak_that_falls_onto_the_hob_does_not_cook(self):
        self.put("steak0", 1.12, self.world.level.hobs[0], 0.9)
        self.assertEqual(self.told("on hob", "thrown"), ["thrown"])

    def test_only_the_robot_presses_the_button_and_all_the_way(self):
        from env.scene import TRAVEL

        world, touching = self.world, self.world._touching
        world.game.phase[0] = "order"
        for robot, depth, taken in ((False, TRAVEL, 2), (True, 0.3 * TRAVEL, 2), (True, TRAVEL, 3)):
            world._touching = lambda robot=robot: (*touching()[:3], {0} if robot else set())
            for _ in range(30):
                world.d.joint("button0").qpos[0], world.d.joint("button0").qvel[0] = depth, 0.0
                world._watch()
            self.assertEqual(len(self.told("order taken", wait=0)), taken)

    def test_a_thing_on_the_button_takes_no_order(self):
        from env.scene import BUTTON_X

        world = self.world
        world.game.phase[0] = "order"
        for _ in range(50):
            self.put("steak0", BUTTON_X, self.y, 0.780)
            world.d.joint("button0").qpos[0] = 0.015
            world.wait(0.01)
        self.assertEqual(len(self.told("order taken", wait=0)), 2)

    def test_a_button_that_is_held_takes_the_order_when_the_table_is_ready(self):
        world, touching = self.world, self.world._touching
        world.game.phase[0] = "thinking"
        world._touching = lambda: (*touching()[:3], {0})
        for phase, taken in (("thinking", 2), ("order", 3)):
            world.game.phase[0] = phase
            for _ in range(30):
                world.d.joint("button0").qpos[0] = 0.015
                world._watch()
            self.assertEqual(len(self.told("order taken", wait=0)), taken)


if __name__ == "__main__":
    unittest.main()
