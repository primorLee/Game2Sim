"""Pure-Python unit tests for procedural Hoxxes IV cavern layouts and A* pathing (env/layout.py)."""

from __future__ import annotations

import json
import unittest

from env.layout import (
    describe_layout,
    glyphid_pose_at_time,
    make_layout,
    path_length,
    point_danger_fraction_over_lap,
    shortest_path_2d,
    static_obstacles,
)


class TestLayout(unittest.TestCase):
    def test_layout_determinism_and_seed_distinctness(self) -> None:
        a = make_layout(100)
        b = make_layout(100)
        c = make_layout(101)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))
        self.assertNotEqual(json.dumps(a, sort_keys=True), json.dumps(c, sort_keys=True))

    def test_declared_and_unseen_seeds_have_zero_problems(self) -> None:
        seen_digests = set()
        for seed in list(range(8)) + list(range(100, 116)) + list(range(200, 216)):
            desc = describe_layout(seed)
            self.assertEqual(desc["problems"], [], f"seed {seed} had problems: {desc['problems']}")
            self.assertGreaterEqual(desc["min_chute_danger_pct"], 16.0)
            self.assertGreaterEqual(desc["min_ring_clearance_m"], 0.40)
            digest = json.dumps(desc["layout"], sort_keys=True)
            seen_digests.add(digest)
        self.assertEqual(len(seen_digests), 8 + 16 + 16)

    def test_all_five_aquarqs_and_chutes_present_with_valid_pathing(self) -> None:
        lay = make_layout(100)
        self.assertEqual(len(lay["aquarqs"]), 5)
        self.assertEqual(len(lay["minehead"]["chutes"]), 5)
        self.assertEqual(len(lay["pillars"]), 4)
        obs = static_obstacles(lay, include_pockets=True)
        rstart = tuple(lay["robot_start"]["pos"])
        for idx, aq in enumerate(lay["aquarqs"]):
            p1 = shortest_path_2d(rstart, tuple(aq["stand"]), obs, clearance=0.46)
            p2 = shortest_path_2d(tuple(aq["stand"]), tuple(lay["minehead"]["chutes"][idx]["stand"]), obs, clearance=0.46)
            self.assertIsNotNone(p1)
            self.assertIsNotNone(p2)
            self.assertGreater(path_length(p1), 1.0)
            self.assertGreater(path_length(p2), 1.0)

    def test_start_and_cover_are_safe_while_deposit_chutes_are_patrolled(self) -> None:
        lay = make_layout(105)
        self.assertEqual(point_danger_fraction_over_lap(tuple(lay["robot_start"]["pos"]), lay), 0.0)
        self.assertEqual(point_danger_fraction_over_lap(tuple(lay["minehead"]["pre_south_cover"]), lay), 0.0)
        for ch in lay["minehead"]["chutes"]:
            self.assertGreaterEqual(point_danger_fraction_over_lap(tuple(ch["stand"]), lay), 0.16)

    def test_glyphid_pose_at_time_moves_only_when_active(self) -> None:
        pat = make_layout(100)["patrol"]
        p0 = glyphid_pose_at_time(pat, 0.0, active=True)
        p_off = glyphid_pose_at_time(pat, 10.0, active=False)
        p_on = glyphid_pose_at_time(pat, 5.0, active=True)
        self.assertEqual(p0[:3], p_off[:3])
        self.assertNotEqual((round(p0[0], 3), round(p0[1], 3)), (round(p_on[0], 3), round(p_on[1], 3)))


if __name__ == "__main__":
    unittest.main()
