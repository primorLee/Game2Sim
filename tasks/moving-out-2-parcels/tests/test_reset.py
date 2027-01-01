import importlib.util
import unittest

if importlib.util.find_spec("pybullet") is None:
    raise unittest.SkipTest("Install PyBullet to run the physics tests")

from env.interface import Session
from env.trial import run
from env.world import layout


class PhysicsTests(unittest.TestCase):
    def test_layout_seed(self):
        self.assertEqual(layout(200), layout(200))
        self.assertNotEqual(layout(200), layout(201))

    def test_one_box_smoke(self):
        carried = []

        def check_lift(world, game):
            body = world.parcels["box_1"]
            (x, _, z), _ = world.b.getBasePositionAndOrientation(body)
            if abs(x) < 0.3 and z > 0.20:
                links = {point[4] for point in world.b.getContactPoints(body, world.robot)}
                carried.append({1, 2}.issubset(links))

        result = run("short_route", 200, count=1, observer=check_lift)
        self.assertTrue(any(carried))
        self.assertTrue(result["completed"])
        self.assertEqual(result["source_score"], 1)

    def test_policy_entry_point(self):
        with Session(200) as session:
            initial = session.observe()
            after = session.act("drive", dx=0.1)
            self.assertEqual(initial["rgba"].shape, (200, 320, 4))
            self.assertLess(after["remaining_seconds"], initial["remaining_seconds"])

    def test_tight_pickup_row(self):
        carried = set()

        def check_crossings(world, game):
            if game.tick % 6:
                return
            for name, body in world.parcels.items():
                (x, _, z), _ = world.b.getBasePositionAndOrientation(body)
                if abs(x) < 0.3 and z > 0.20:
                    links = {point[4] for point in world.b.getContactPoints(body, world.robot)
                             if point[9] > 0}
                    if {1, 2}.issubset(links):
                        carried.add(name)

        result = run("short_route", 212, observer=check_crossings)
        self.assertTrue(result["completed"])
        self.assertEqual(carried, set(result["start"]))
