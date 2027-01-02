"""Layout generator and deliberate fault-injection tests — pure Python, no simulator required."""

import copy
import unittest

from env.layout import faults, make_layout
from env.trial import describe


class TestLayout(unittest.TestCase):
    def test_describe_is_deterministic_and_varied_across_seeds(self):
        d0a = describe(100)
        d0b = describe(100)
        self.assertEqual(d0a, d0b)
        self.assertEqual(d0a["problems"], [])

        starts = set()
        for seed in range(100, 116):
            info = describe(seed)
            self.assertEqual(info["problems"], [], f"seed {seed} had faults: {info['problems']}")
            self.assertEqual(info["cans"], 5)
            starts.add((info["start_x_m"], info["gen_x_m"], info["way_m"]))
        self.assertEqual(len(starts), 16)

    def test_fault_insufficient_cans(self):
        lay = copy.deepcopy(make_layout(100))
        lay["cans"].pop()
        self.assertIn("insufficient_cans", faults(lay))

    def test_fault_obstacle_overlap(self):
        lay = copy.deepcopy(make_layout(100))
        lay["crates"][0]["pos"] = list(lay["pillars"][0]["pos"])
        self.assertIn("obstacle_overlap", faults(lay))

    def test_fault_narrow_passage(self):
        lay = copy.deepcopy(make_layout(100))
        lay["pillars"][0]["pos"][0] = -5.6
        self.assertIn("narrow_passage", faults(lay))

    def test_fault_robot_start_blocked(self):
        lay = copy.deepcopy(make_layout(100))
        lay["robot_start"]["pos"] = list(lay["pillars"][2]["pos"])
        self.assertIn("robot_start_blocked", faults(lay))

    def test_fault_spawn_exposed_to_patrol(self):
        lay = copy.deepcopy(make_layout(100))
        lay["robot_start"]["pos"] = [0.0, 0.0]
        self.assertIn("spawn_exposed_to_patrol", faults(lay))

    def test_fault_patrol_blocked(self):
        lay = copy.deepcopy(make_layout(100))
        lay["crates"][0]["pos"] = list(lay["patrol"]["waypoints"][0])
        self.assertIn("patrol_blocked", faults(lay))

    def test_fault_generator_pour_and_lever_blocked(self):
        lay = copy.deepcopy(make_layout(100))
        lay["crates"][0]["pos"] = list(lay["generator"]["pour_stand"])
        self.assertIn("generator_pour_blocked", faults(lay))

        lay2 = copy.deepcopy(make_layout(100))
        lay2["crates"][0]["pos"] = list(lay2["generator"]["lever_stand"])
        self.assertIn("generator_lever_blocked", faults(lay2))

    def test_fault_generator_unreachable(self):
        lay = copy.deepcopy(make_layout(100))
        # Place a wall-to-wall barrier across the entire arena south of the generator
        lay["pillars"][0]["pos"] = [0.0, 2.4]
        lay["pillars"][0]["half"] = [6.3, 0.4]
        self.assertIn("generator_unreachable", faults(lay))

    def test_fault_can_overlap(self):
        lay = copy.deepcopy(make_layout(100))
        lay["cans"][1]["pos"] = list(lay["cans"][0]["pos"])
        self.assertIn("can_overlap", faults(lay))

    def test_fault_can_unreachable(self):
        lay = copy.deepcopy(make_layout(100))
        # Box can_0 cleanly behind a solid barrier without overlapping can_0 itself
        lay["cans"][0]["pos"] = [5.85, 4.95]
        lay["crates"] = [
            {"name": "c_block1", "pos": [5.15, 4.95], "half": [0.35, 0.45], "yaw": 0.0},
            {"name": "c_block2", "pos": [5.85, 4.25], "half": [0.45, 0.35], "yaw": 0.0},
        ]
        self.assertIn("can_unreachable", faults(lay))

    def test_fault_impossible_in_time(self):
        lay = copy.deepcopy(make_layout(100))
        # Add 35 extra cans so total required work exceeds the round safety budget
        extra = []
        for k in range(35):
            c = copy.deepcopy(lay["cans"][k % 5])
            c["name"] = f"extra_{k}"
            extra.append(c)
        lay["cans"].extend(extra)
        self.assertIn("impossible_in_time", faults(lay))


if __name__ == "__main__":
    unittest.main()
