"""Pure-stdlib unit tests for procedural tropical beach-clearing layout generator."""

from __future__ import annotations

import unittest

from env.layout import describe_layout, dino_patrol_pose, make_layout


class TestLayout(unittest.TestCase):
    def test_layout_is_deterministic_for_same_seed(self):
        self.assertEqual(make_layout(100), make_layout(100))

    def test_different_seeds_vary_layout(self):
        a, b = make_layout(100), make_layout(101)
        self.assertNotEqual(a["ridge"]["pos"], b["ridge"]["pos"])
        self.assertNotEqual(a["dino_patrol"], b["dino_patrol"])

    def test_bypass_side_alternates_across_seeds(self):
        sides = {make_layout(s)["bypass_side"] for s in range(100, 116)}
        self.assertEqual(sides, {-1, 1})

    def test_materials_and_slots_match_expected_counts(self):
        lay = make_layout(100)
        mats = lay["materials"]
        slots = lay["shelter"]["slots"]
        self.assertEqual(len(mats), 5)
        self.assertEqual(len(slots), 5)
        self.assertEqual(sum(1 for m in mats if m["kind"] == "wall_beam"), 4)
        self.assertEqual(sum(1 for m in mats if m["kind"] == "door_panel"), 1)
        self.assertEqual(sum(1 for s in slots if s["kind"] == "wall_beam"), 4)
        self.assertEqual(sum(1 for s in slots if s["kind"] == "door_panel"), 1)
        self.assertIn("campfire", lay)
        self.assertGreater(lay["campfire"]["travel_m"], 0.20)

    def test_dino_patrol_stays_within_declared_bounds(self):
        lay = make_layout(105)
        dp = lay["dino_patrol"]
        for k in range(100):
            x, y, _ = dino_patrol_pose(lay, 0.25 * k)
            self.assertLessEqual(abs(x - dp["x"]), dp["amp_x"] + 1e-6)
            self.assertGreaterEqual(y, dp["y_min"] - 1e-6)
            self.assertLessEqual(y, dp["y_max"] + 1e-6)

    def test_declared_and_unseen_seeds_pass_all_invariants(self):
        for s in list(range(100, 116)) + list(range(200, 216)):
            rep = describe_layout(s)
            self.assertEqual(rep["problems"], [], f"seed {s} failed: {rep['problems']}")
            self.assertGreater(rep["route_saving_m"], 25.0)
            self.assertGreater(rep["bypass_width_m"], 2.4)


if __name__ == "__main__":
    unittest.main()
