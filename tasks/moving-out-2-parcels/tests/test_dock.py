import importlib.util
import unittest


@unittest.skipUnless(importlib.util.find_spec("pybullet"), "Install PyBullet for CPU replay")
class Clearance(unittest.TestCase):
    def test_both_routes_clear_the_shutter_and_pallet(self):
        from env.trial import run

        def check(world, game):
            for obstacle in world.perimeter:
                if world.b.getContactPoints(world.robot, obstacle):
                    self.fail(f"Robot hit scenery at tick {game.tick}")

        for plan in ("short_route", "detour_route"):
            run(plan, 200, observer=check)
