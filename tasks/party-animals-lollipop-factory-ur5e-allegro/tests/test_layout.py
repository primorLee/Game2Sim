"""Pure-stdlib unit tests for procedural Lollipop Factory layout & A* pathing."""

from __future__ import annotations

import unittest

from env.layout import (
    describe_layout,
    make_layout,
    occluder_boxes,
    path_length,
    rival_patrol_pose,
    shortest_path_2d,
    static_obstacles,
)
from env.detect import line_of_sight_blocked


class TestLayout(unittest.TestCase):
    def test_make_layout_deterministic_and_varied(self):
        a = make_layout(100)
        b = make_layout(100)
        c = make_layout(101)
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertEqual(len(a["candies"]), 5)
        kinds = [x["kind"] for x in a["candies"]]
        self.assertEqual(kinds.count("lollipop"), 1)
        self.assertEqual(kinds.count("wrapped"), 4)
        self.assertAlmostEqual(sum(x["points"] for x in a["candies"]), 7.0)

    def test_both_bypass_sides_occur_across_declared_seeds(self):
        sides = {make_layout(s)["bypass_side"] for s in range(100, 116)}
        self.assertEqual(sides, {-1, 1})

    def test_declared_and_unseen_seeds_have_zero_layout_problems(self):
        for seed in list(range(100, 116)) + list(range(200, 216)):
            desc = describe_layout(seed)
            self.assertEqual(desc["problems"], [], f"seed {seed} had problems: {desc['problems']}")
            self.assertGreater(desc["route_saving_m"], 25.0)
            self.assertGreater(desc["rival_passive_clearance_m"], 0.89)

    def test_safe_and_direct_paths_exist_and_differ(self):
        layout = make_layout(100)
        obs_direct = static_obstacles(layout, include_racks=True, include_rival_turf=False)
        obs_safe = static_obstacles(layout, include_racks=True, include_rival_turf=True)
        cstand = tuple(layout["candies"][0]["stand"])
        dpre = tuple(layout["chute"]["drop_slots"][2]["pre_stand"])
        p_direct = shortest_path_2d(cstand, dpre, obs_direct)
        p_safe = shortest_path_2d(cstand, dpre, obs_safe)
        self.assertIsNotNone(p_direct)
        self.assertIsNotNone(p_safe)
        self.assertLess(path_length(p_direct), path_length(p_safe))

    def test_divider_blocks_rival_sight_to_bypass_corridor(self):
        for seed in range(100, 108):
            layout = make_layout(seed)
            rp = layout["rival_patrol"]
            side = layout["bypass_side"]
            bypass_x = side * 3.1
            self.assertTrue(line_of_sight_blocked((rp["x"], 0.0), (bypass_x, 0.0), occluder_boxes(layout)))

    def test_rival_patrol_pose_periodic_and_bounded(self):
        layout = make_layout(100)
        rp = layout["rival_patrol"]
        for t in (0.0, 1.5, 4.0, 9.2, 20.0):
            x, y, yaw = rival_patrol_pose(layout, t)
            self.assertLessEqual(abs(x - rp["x"]), rp["amp_x"] + 1e-6)
            self.assertGreaterEqual(y, rp["y_min"] - 1e-6)
            self.assertLessEqual(y, rp["y_max"] + 1e-6)
            self.assertGreaterEqual(yaw, -3.15)
            self.assertLessEqual(yaw, 3.15)


if __name__ == "__main__":
    unittest.main()
