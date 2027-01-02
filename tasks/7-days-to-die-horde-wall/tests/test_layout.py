"""Layout generator & fault-injection tests (pure stdlib, runs on Python 3.9+ with -S)."""

from __future__ import annotations

import copy
import unittest

from env.layout import describe_layout, faults, make_layout


class TestLayoutInvariants(unittest.TestCase):
    def test_determinism_and_uniqueness_across_seeds(self):
        self.assertEqual(make_layout(100), make_layout(100))
        self.assertNotEqual(make_layout(100), make_layout(101))
        for seed in list(range(0, 16)) + list(range(100, 116)) + list(range(200, 216)):
            d = describe_layout(seed)
            self.assertEqual(d["problems"], [], f"seed {seed} had faults: {d['problems']}")
            self.assertGreaterEqual(d["way_ratio"], 2.0, f"seed {seed} ratio too low: {d['way_ratio']}")

    def test_fault_injection_insufficient_materials(self):
        lay = copy.deepcopy(make_layout(100))
        lay["timber_panels"] = lay["timber_panels"][:3]
        self.assertIn("insufficient_materials", faults(lay))

    def test_fault_injection_robot_out_of_bounds(self):
        lay = copy.deepcopy(make_layout(100))
        lay["robot_start"]["pos"] = [9.5, 0.0]
        self.assertIn("robot_out_of_bounds", faults(lay))

    def test_fault_injection_narrow_passage(self):
        lay = copy.deepcopy(make_layout(100))
        lay["forge_shed"]["door_top_y"] = -3.20  # 0.60 m door < 1.05 m limit
        self.assertIn("narrow_passage", faults(lay))

    def test_fault_injection_panel_off_support(self):
        lay = copy.deepcopy(make_layout(100))
        lay["timber_panels"][0]["pos"][2] = 0.45  # floating in mid-air
        self.assertIn("panel_off_support", faults(lay))

    def test_fault_injection_overlap_at_start(self):
        lay = copy.deepcopy(make_layout(100))
        lay["crates"][0]["pos"] = list(lay["timber_rack"]["pos"])
        self.assertIn("overlap_at_start", faults(lay))

    def test_fault_injection_bay_unreachable(self):
        lay = copy.deepcopy(make_layout(100))
        # Drop a huge crate squarely on top of bay_0's stand pose
        lay["crates"].append({"name": "blocker", "pos": list(lay["bays"][0]["stand"]), "half": [0.40, 0.40], "yaw": 0.0})
        self.assertIn("bay_unreachable", faults(lay))

    def test_fault_injection_pre_stand_loaded_clearance(self):
        lay = copy.deepcopy(make_layout(1))
        # Reproduces dev seed 1 regression: crate too close to bay_0 pre_stand for loaded carry clearance
        lay["crates"][1]["pos"] = [lay["bays"][0]["pre_stand"][0], lay["bays"][0]["pre_stand"][1] - 0.50]
        self.assertIn("bay_unreachable", faults(lay))

    def test_fault_injection_panel_unreachable(self):
        lay = copy.deepcopy(make_layout(100))
        # Seal the Forge Shed doorway completely so steel panels are unreachable
        lay["forge_shed"]["door_top_y"] = -3.79
        self.assertIn("panel_unreachable", faults(lay))

    def test_fault_injection_time_margin_violation(self):
        lay = copy.deepcopy(make_layout(100))
        # Move steel panels right onto timber rack positions so lose_way == win_way
        for sp, tp in zip(lay["steel_panels"], lay["timber_panels"]):
            sp["pos"] = list(tp["pos"])
            sp["stand"] = list(tp["stand"])
        self.assertIn("time_margin_violation", faults(lay))


if __name__ == "__main__":
    unittest.main()
