"""Layout generator & fault-injection tests (pure stdlib, runs on Python 3.9+ with -S)."""

from __future__ import annotations

import copy
import unittest

from env.layout import describe_layout, faults, make_layout


class TestLayoutInvariants(unittest.TestCase):
    def test_determinism_and_uniqueness_across_dev_eval_and_unseen_seeds(self):
        self.assertEqual(make_layout(100), make_layout(100))
        self.assertNotEqual(make_layout(100), make_layout(101))
        for seed in list(range(0, 16)) + list(range(100, 116)) + list(range(200, 216)):
            d = describe_layout(seed)
            self.assertEqual(d["problems"], [], f"seed {seed} had faults: {d['problems']}")
            self.assertGreater(d["win_way_m"], 25.0)

    def test_fault_injection_invalid_timber_budget(self):
        lay = copy.deepcopy(make_layout(100))
        lay["logs"] = lay["logs"][:4]
        self.assertIn("invalid_timber_budget", faults(lay))

    def test_fault_injection_invalid_slot_counts(self):
        lay = copy.deepcopy(make_layout(100))
        lay["bolsters"] = lay["bolsters"][:1]
        self.assertIn("invalid_slot_counts", faults(lay))

    def test_fault_injection_robot_out_of_bounds(self):
        lay = copy.deepcopy(make_layout(100))
        lay["robot_start"]["pos"] = [9.5, 0.0]
        self.assertIn("robot_out_of_bounds", faults(lay))

    def test_fault_injection_timber_off_support(self):
        lay = copy.deepcopy(make_layout(100))
        lay["logs"][0]["pos"][2] = 0.45
        self.assertIn("timber_off_support", faults(lay))

    def test_fault_injection_overlap_at_start(self):
        lay = copy.deepcopy(make_layout(100))
        lay["obstacles"][0]["pos"] = list(lay["crafting_bench"]["pos"])
        self.assertIn("overlap_at_start", faults(lay))

    def test_fault_injection_narrow_passage(self):
        lay = copy.deepcopy(make_layout(100))
        lay["crafting_bench"]["pos"][1] = 2.00
        self.assertIn("narrow_passage", faults(lay))

    def test_fault_injection_shelter_slot_unreachable(self):
        lay = copy.deepcopy(make_layout(100))
        lay["obstacles"].append(
            {"name": "blocker", "kind": "boulder", "pos": list(lay["wall_bays"][0]["pre_stand"]), "half": [0.40, 0.40], "yaw": 0.0}
        )
        self.assertIn("shelter_slot_unreachable", faults(lay))

    def test_fault_injection_bench_unreachable(self):
        lay = copy.deepcopy(make_layout(100))
        lay["obstacles"].append(
            {"name": "blocker", "kind": "boulder", "pos": list(lay["crafting_bench"]["lever"]["stand"]), "half": [0.40, 0.40], "yaw": 0.0}
        )
        self.assertIn("bench_unreachable", faults(lay))

    def test_fault_injection_woodpile_unreachable(self):
        lay = copy.deepcopy(make_layout(100))
        lay["obstacles"].append(
            {"name": "blocker", "kind": "boulder", "pos": list(lay["logs"][0]["stand"]), "half": [0.40, 0.40], "yaw": 0.0}
        )
        self.assertIn("woodpile_unreachable", faults(lay))


if __name__ == "__main__":
    unittest.main()
