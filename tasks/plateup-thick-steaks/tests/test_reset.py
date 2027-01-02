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


if __name__ == "__main__":
    unittest.main()
