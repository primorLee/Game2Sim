"""Unit tests for env/layout.py — pure Python stdlib, no simulator required."""

from __future__ import annotations

import unittest

from env.layout import (
    ROBOT_CLEARANCE_LOADED,
    describe_layout,
    infected_patrol_pose,
    make_layout,
    shortest_path_2d,
    static_obstacles,
)
from env.rules import SUPPLY_NAMES


class TestLayout(unittest.TestCase):
    def test_make_layout_deterministic_and_seed_distinct(self):
        a1 = make_layout(100)
        a2 = make_layout(100)
        b = make_layout(101)
        self.assertEqual(a1, a2)
        self.assertNotEqual(a1["robot_start"], b["robot_start"])
        self.assertNotEqual(a1["patrol"]["phase"], b["patrol"]["phase"])

    def test_every_seed_places_all_four_supplies_and_two_hinged_doors(self):
        lay = make_layout(100)
        names = {s["name"] for s in lay["supplies"]}
        self.assertEqual(names, set(SUPPLY_NAMES))
        doors = [c["door_name"] for c in lay["cottages"] if c["door_name"] is not None]
        self.assertEqual(doors, ["door_1", "door_2"])

    def test_declared_and_unseen_seeds_pass_all_layout_invariants(self):
        for seed in list(range(100, 116)) + list(range(200, 216)):
            desc = describe_layout(seed)
            self.assertEqual(desc["problems"], [], f"seed {seed} problems: {desc['problems']}")
            self.assertLess(desc["direct_route_m"], desc["stealth_route_m"])

    def test_patrol_pose_continuous_periodic_and_unit_facing(self):
        lay = make_layout(105)
        p0, f0 = infected_patrol_pose(lay, 0.0)
        p1, f1 = infected_patrol_pose(lay, 0.25)
        self.assertAlmostEqual(f0[0] ** 2 + f0[1] ** 2, 1.0, places=5)
        self.assertAlmostEqual(f1[0] ** 2 + f1[1] ** 2, 1.0, places=5)
        self.assertLess(abs(p1[0] - p0[0]) + abs(p1[1] - p0[1]), 0.35)

    def test_stealth_and_street_paths_exist_between_stash_and_cottages(self):
        lay = make_layout(102)
        start = tuple(lay["robot_start"]["pos"])
        obs_st = static_obstacles(lay, allow_street=False)
        obs_dr = static_obstacles(lay, allow_street=True)
        for sup in lay["supplies"]:
            p_st = shortest_path_2d(start, tuple(sup["stand"]), obs_st, clearance=ROBOT_CLEARANCE_LOADED)
            p_dr = shortest_path_2d(start, tuple(sup["stand"]), obs_dr, clearance=ROBOT_CLEARANCE_LOADED)
            self.assertIsNotNone(p_st)
            self.assertIsNotNone(p_dr)

    def test_supply_shelf_permutation_varies_across_declared_seeds(self):
        perms = {
            tuple(s["name"] for s in make_layout(seed)["supplies"])
            for seed in range(100, 116)
        }
        self.assertGreaterEqual(len(perms), 8)

    def test_door_stand_clears_swing_and_c2_wait_pockets_safe_across_64_seeds(self):
        import math
        from env.detect import line_of_sight_blocked
        from env.layout import DOOR_LEAF_LEN, los_occluder_boxes

        for seed in range(64):
            lay = make_layout(seed)
            occ = los_occluder_boxes(lay)
            for c in lay["cottages"]:
                if c["door_name"] is not None:
                    ds = c["door_stand"]
                    hx, hy = c["hinge_pos"]
                    self.assertGreater(math.hypot((ds[0] - 0.25) - hx, (ds[1] + 0.25) - hy), DOOR_LEAF_LEN + 0.02)
            # Check c2_wait_w and c2_wait_e are occluded from every north-street patrol point within 3.6 m
            wpts = lay["patrol"]["waypoints"]
            py_n = max(p[1] for p in wpts)
            px_h = max(abs(p[0]) for p in wpts)
            for key in ("c2_wait_w", "c2_wait_e"):
                cp = tuple(lay["cover_spots"][key])
                for k in range(17):
                    ix = -px_h + 2.0 * px_h * (k / 16.0)
                    if math.hypot(cp[0] - ix, cp[1] - py_n) <= 3.6:
                        self.assertTrue(line_of_sight_blocked((ix, py_n), cp, occ), f"seed {seed} {key} exposed at ix={ix:.2f}")


if __name__ == "__main__":
    unittest.main()
