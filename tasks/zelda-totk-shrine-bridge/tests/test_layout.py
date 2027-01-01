"""Unit tests for the layout generator and every fault check in env/layout.py."""

import copy
import unittest

from env.layout import describe_layout, faults, generate_layout


class LayoutFaultChecks(unittest.TestCase):
    def test_generated_seeds_are_clean_and_unique(self):
        seen = set()
        for seed in range(0, 40):
            info = describe_layout(seed)
            self.assertEqual(info["problems"], [], f"seed {seed} had problems: {info['problems']}")
            key = str(info["layout"])
            self.assertNotIn(key, seen)
            seen.add(key)

    def test_catches_corridor_too_narrow(self):
        bad = copy.deepcopy(generate_layout(100))
        bad["bridge_lane_width_m"] = 0.55
        self.assertIn("corridor_too_narrow", faults(bad))

    def test_catches_bridge_out_of_bounds(self):
        bad = copy.deepcopy(generate_layout(100))
        bad["bridge_y"] = 1.60
        self.assertIn("bridge_out_of_bounds", faults(bad))

    def test_catches_robot_out_of_bounds(self):
        bad = copy.deepcopy(generate_layout(100))
        bad["robot_start"][0] = -3.40
        self.assertIn("robot_out_of_bounds", faults(bad))

    def test_catches_insufficient_counterweights_and_orbs(self):
        bad = copy.deepcopy(generate_layout(100))
        del bad["counterweights"]["cw_1"]
        del bad["orbs"]["orb_2"]
        found = faults(bad)
        self.assertIn("insufficient_counterweights", found)
        self.assertIn("insufficient_orbs", found)

    def test_catches_object_overlap(self):
        bad = copy.deepcopy(generate_layout(100))
        bad["orbs"]["orb_0"]["pos"] = list(bad["counterweights"]["cw_0"]["pos"])
        found = faults(bad)
        self.assertTrue(any(p.startswith("object_overlap:") for p in found), found)

    def test_catches_out_of_bounds_near_object_and_floating(self):
        bad = copy.deepcopy(generate_layout(100))
        bad["counterweights"]["cw_0"]["pos"][2] = 0.40
        self.assertIn("out_of_bounds:cw_0", faults(bad))

    def test_catches_unreachable_tray_and_bolt(self):
        bad = copy.deepcopy(generate_layout(100))
        bad["tray_slots"][0][0] = -0.10
        bad["bolt_housing"][0] = -0.20
        found = faults(bad)
        self.assertIn("unreachable_tray_slot:0", found)
        self.assertIn("unreachable_lock_bolt", found)

    def test_catches_unreachable_far_target(self):
        bad = copy.deepcopy(generate_layout(100))
        bad["sockets"]["socket_0"] = [3.40, 2.05, 0.0]
        found = faults(bad)
        self.assertTrue(any(p.startswith("out_of_bounds:socket_0") or p.startswith("unreachable_far_target:socket_0") for p in found), found)

    def test_catches_time_budget_insufficient(self):
        bad = copy.deepcopy(generate_layout(100))
        self.assertIn("time_budget_insufficient", faults(bad, time_limit_s=20.0))

    def test_catches_object_blocking_bolt_or_tray_work_zone(self):
        bad = copy.deepcopy(generate_layout(100))
        by = bad["bridge_y"]
        bs = bad["bolt_side"]
        bad["orbs"]["orb_0"]["pos"] = [-1.60, round(by + 1.10 * bs, 3), 0.0]
        self.assertTrue(any(f.startswith("blocks_bolt_approach:") for f in faults(bad)))


if __name__ == "__main__":
    unittest.main()
