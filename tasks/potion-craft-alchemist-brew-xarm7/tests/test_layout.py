"""Layout scanner tests across 160 seeds + intentional fault injection (`references/scaling.md`)."""

import copy
import unittest

from env.layout import faults, plan_layout
from env.trial import ROBOT_KIND, describe


class LayoutScanTests(unittest.TestCase):
    def test_160_seeds_have_zero_problems_and_unique_layouts(self):
        seen_layouts = set()
        for seed in range(160):
            info = describe(seed)
            self.assertEqual(info["problems"], [], f"seed {seed} had problems: {info['problems']}")
            seen_layouts.add(str(info["layout"]))
        self.assertEqual(len(seen_layouts), 160)

    def test_scanner_catches_unreachable_station(self):
        broken = copy.deepcopy(plan_layout(0, robot_kind=ROBOT_KIND))
        broken["water_ewer_xy"] = (-1.40, -1.20)
        self.assertIn("station out of robot reach", faults(broken))

    def test_scanner_catches_overlapping_stations(self):
        broken = copy.deepcopy(plan_layout(0, robot_kind=ROBOT_KIND))
        broken["mortar_xy"] = broken["cauldron_xy"]
        self.assertIn("stations overlap on workbench", faults(broken))

    def test_scanner_catches_blocked_aisle(self):
        broken = copy.deepcopy(plan_layout(0, robot_kind=ROBOT_KIND))
        broken["aisle_width_m"] = 0.40
        self.assertIn("aisle blocked in front of workbench", faults(broken))

    def test_scanner_catches_bone_hazard_blocking_winning_route(self):
        broken = copy.deepcopy(plan_layout(0, robot_kind=ROBOT_KIND))
        broken["bone_xy"] = broken["target_xy"]
        self.assertIn("recipe unsolvable or bone hazard blocks winning route", faults(broken))


if __name__ == "__main__":
    unittest.main()
