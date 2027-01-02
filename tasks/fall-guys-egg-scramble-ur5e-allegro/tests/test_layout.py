"""Unit tests for the procedural Fall Guys arena layout generator & A* planner (`env/layout.py`)."""

import copy
import unittest

from env.layout import (
    describe_layout,
    faults,
    make_layout,
    shortest_path_2d,
    static_obstacles,
)


class TestLayout(unittest.TestCase):
    def test_same_seed_is_deterministic_and_different_seeds_differ(self):
        a1 = make_layout(100)
        a2 = make_layout(100)
        b = make_layout(101)
        self.assertEqual(a1, a2)
        self.assertNotEqual(a1["eggs"], b["eggs"])
        self.assertNotEqual(a1["robot_start"], b["robot_start"])

    def test_zero_faults_across_dev_declared_and_unseen_samples(self):
        for seed in list(range(8)) + list(range(100, 116)) + list(range(200, 208)):
            desc = describe_layout(seed)
            self.assertEqual(desc["problems"], [], f"seed {seed} had faults: {desc['problems']}")
            self.assertGreaterEqual(desc["min_egg_gap_m"], 0.58)
            self.assertGreaterEqual(desc["gold_sep_m"], 2.20)

    def test_fault_auditor_catches_injected_defects(self):
        base = make_layout(100)
        self.assertEqual(faults(base), [])

        bad_count = copy.deepcopy(base)
        bad_count["eggs"].pop()
        self.assertIn("wrong_egg_count", faults(bad_count))

        bad_overlap = copy.deepcopy(base)
        bad_overlap["eggs"][2]["pos"] = list(bad_overlap["eggs"][3]["pos"])
        self.assertIn("egg_overlap", faults(bad_overlap))

        bad_z = copy.deepcopy(base)
        bad_z["eggs"][0]["pos"][2] = 0.25
        self.assertIn("egg_off_floor", faults(bad_z))

        bad_gold = copy.deepcopy(base)
        bad_gold["eggs"][1]["pos"] = [bad_gold["eggs"][0]["pos"][0] + 0.65, bad_gold["eggs"][0]["pos"][1], 0.0]
        self.assertIn("gold_eggs_too_close", faults(bad_gold))

        bad_start = copy.deepcopy(base)
        bad_start["robot_start"]["pos"] = [-3.6, 0.0]
        self.assertIn("robot_start_blocked", faults(bad_start))

    def test_shortest_path_avoids_static_nests_and_dynamic_rival_circle(self):
        layout = make_layout(100)
        obs = static_obstacles(layout)
        path = shortest_path_2d((-2.0, 0.0), (1.0, 0.0), obs, avoid_circles=[(-0.5, 0.0, 0.72)])
        self.assertIsNotNone(path)
        self.assertGreater(len(path), 2, "path must detour around Rival circle at (-0.5, 0.0)")


if __name__ == "__main__":
    unittest.main()
