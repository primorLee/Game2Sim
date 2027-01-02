"""Pure-stdlib unit tests for procedural Cyclops engine-room layout generation and invariants."""

from __future__ import annotations

import unittest

from env.layout import arc_patrol_pose, describe_layout, make_layout


class TestLayout(unittest.TestCase):
    def test_same_seed_is_deterministic_and_different_seeds_vary(self):
        a1 = make_layout(100)
        a2 = make_layout(100)
        b = make_layout(101)
        self.assertEqual(a1, a2)
        self.assertNotEqual(a1["robot_start"], b["robot_start"])

    def test_declared_and_unseen_seeds_pass_all_invariants(self):
        for seed in list(range(0, 16)) + list(range(100, 116)) + list(range(200, 216)):
            info = describe_layout(seed)
            self.assertEqual(info["problems"], [], f"seed {seed} problems: {info['problems']}")
            self.assertGreater(info["bypass_width_m"], 2.4)
            self.assertGreater(info["route_saving_m"], 20.0)

    def test_both_bypass_sides_and_blocked_bay_combinations_occur(self):
        sides = {make_layout(s)["bypass_side"] for s in range(100, 116)}
        self.assertEqual(sides, {-1, 1})
        blocked_pairs = {
            tuple(sorted(c["origin_bay"] for c in make_layout(s)["depleted_cells"]))
            for s in range(100, 116)
        }
        self.assertGreaterEqual(len(blocked_pairs), 3)

    def test_arc_patrol_pose_stays_inside_central_catwalk(self):
        layout = make_layout(100)
        for t in (0.0, 1.5, 4.0, 12.5, 37.0):
            x, y, yaw = arc_patrol_pose(layout, t)
            self.assertGreaterEqual(abs(y), 0.0)
            self.assertLessEqual(abs(y), 1.10)
            self.assertLessEqual(abs(x), 4.0)
            self.assertLessEqual(abs(yaw), 3.15)


if __name__ == "__main__":
    unittest.main()
