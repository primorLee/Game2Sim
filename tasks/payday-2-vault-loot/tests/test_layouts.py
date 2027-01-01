"""Inject each named failure in a healthy layout before accepting the scan."""

import json
import unittest
from math import dist, pi

from env.layout import describe, faults, flood, grid, layout_for, slot
from env.robot import stand


class Layouts(unittest.TestCase):
    def setUp(self):
        self.l = layout_for(20)
        self.assertEqual([], faults(self.l))

    def test_repeatable_unique(self):
        layouts = [layout_for(i) for i in range(160)]
        self.assertEqual(layouts, [layout_for(i) for i in range(160)])
        self.assertEqual(len({json.dumps(l, sort_keys=True) for l in layouts}), 160)
        for field in ("direction", "mirror", "lever_side"):
            self.assertEqual({l[field] for l in layouts}, {1, -1})
        for i in range(160):
            with self.subTest(seed=i):
                self.assertFalse(describe(i)["problems"])

    def test_door_too_narrow(self):
        self.l["door_width"] = 1.43
        self.assertIn("door_too_narrow", faults(self.l))

    def test_object_out_of_bounds(self):
        self.l["bags"][1] = (16, 0)
        self.assertIn("object_out_of_bounds", faults(self.l))

    def test_objects_overlap(self):
        self.l["bags"][3] = self.l["bags"][2]
        self.assertIn("objects_overlap", faults(self.l))

    def test_cover_not_blocking_sight(self):
        x, _y, w = self.l["pillars"][1]
        self.l["pillars"][1] = (x, 2.91 * self.l["mirror"], w)
        self.assertIn("cover_not_blocking_sight", faults(self.l))

    def test_guard_patrol_blocked(self):
        self.l["patrol"][1] = self.l["pillars"][0][:2]
        self.assertIn("guard_patrol_blocked", faults(self.l))

    def test_laser_corridor_gap(self):
        x, a, b = self.l["laser"]
        self.l["laser"] = (x, a, b - 0.5)
        self.assertIn("laser_corridor_gap", faults(self.l))

    def test_van_in_sight(self):
        self.l["escape"] = (6.10, self.l["mirror"] * 1.25)
        self.assertIn("van_in_sight", faults(self.l))

    def test_unreachable_objective(self):
        self.l["spawn"] = self.l["pillars"][1][:2] + (0,)
        self.assertIn("unreachable_objective", faults(self.l))

    def test_locked_vault_and_floor_marks(self):
        l = self.l
        closed, opened = flood(l, True), flood(l, False)
        self.assertTrue(all(i < 123 for i, _ in closed))
        for i, xy in enumerate(l["bags"]):
            self.assertIn(grid(stand(*xy, 0)), opened)
            self.assertNotIn(grid(stand(*xy, 0)), closed)
            self.assertIn(grid(stand(*slot(l, i), pi)), closed)
            self.assertAlmostEqual(dist(xy, stand(*xy, 0)[:2]), 0.755)
