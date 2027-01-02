"""Pure-stdlib unit tests for procedural forest-clearing layouts and path invariants."""

from __future__ import annotations

import unittest

from env.layout import describe_layout, make_layout, raider_patrol_pose


class TestLayout(unittest.TestCase):
    def test_same_seed_is_deterministic_and_distinct_seeds_differ(self):
        a = make_layout(100)
        b = make_layout(100)
        c = make_layout(101)
        self.assertEqual(a, b)
        self.assertNotEqual(a["ridge"], c["ridge"])
        self.assertNotEqual(a["robot_start"], c["robot_start"])

    def test_all_declared_and_unseen_seeds_pass_layout_invariants(self):
        for seed in (*range(0, 8), *range(100, 116), *range(200, 216)):
            info = describe_layout(seed)
            self.assertEqual(info["problems"], [], f"seed {seed} had problems: {info['problems']}")
            self.assertGreater(info["route_saving_m"], 20.0)
            self.assertGreater(info["raider_passive_clearance_m"], 1.0)

    def test_both_stealth_sides_appear_across_declared_seeds(self):
        sides = {make_layout(s)["stealth_side"] for s in range(100, 116)}
        self.assertEqual(sides, {-1, 1})

    def test_saplings_and_logs_structure(self):
        lay = make_layout(100)
        self.assertEqual(len(lay["saplings"]), 2)
        self.assertEqual(len(lay["logs"]), 5)
        self.assertEqual(len(lay["shelter"]["bays"]), 5)
        paired = [lg for lg in lay["logs"] if lg["requires_sapling"] is not None]
        self.assertEqual(len(paired), 2)

    def test_raider_patrol_pose_moves_smoothly_within_bounds(self):
        lay = make_layout(100)
        rp = lay["raider_patrol"]
        pts = [raider_patrol_pose(lay, t * 0.5) for t in range(20)]
        ys = [p[1] for p in pts]
        self.assertGreaterEqual(min(ys), rp["y_min"] - 1e-6)
        self.assertLessEqual(max(ys), rp["y_max"] + 1e-6)
        self.assertGreater(max(ys) - min(ys), 0.8)


if __name__ == "__main__":
    unittest.main()
