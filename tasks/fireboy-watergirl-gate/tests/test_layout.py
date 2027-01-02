"""The layouts. Each test breaks a good layout on purpose and expects the fault by name. Needs no simulator."""

import copy
import math
import unittest

from env import layout as lay


class Layouts(unittest.TestCase):
    def setUp(self):
        self.plan = copy.deepcopy(lay.layout_of(0))

    def expect(self, words, **more):
        self.assertTrue(any(words in fault for fault in lay.faults(self.plan, **more)), lay.faults(self.plan, **more))

    def test_good_layouts_have_no_fault_and_repeat(self):
        seen = set()
        for seed in range(12):
            plan = lay.layout_of(seed)
            self.assertEqual(lay.faults(plan), [])
            self.assertEqual(plan, lay.layout_of(seed))
            seen.add(str(plan))
        self.assertEqual(len(seen), 12)

    def test_a_narrow_gate(self):
        self.expect("the gate is too narrow", gate_wide=0.75)

    def test_a_gate_beyond_the_wall(self):
        self.plan["gate_y"] = 1.7
        self.expect("does not fit into the wall")

    def test_things_that_overlap(self):
        self.plan["buttons"]["far"] = self.plan["gems"][f"{self.plan['crosser']}_far"]
        self.expect("stands too close to another thing")

    def test_a_gem_in_the_wrong_room(self):
        x, y, heading = self.plan["gems"]["red_far"]
        self.plan["gems"]["red_far"] = (-x, y, heading)
        self.expect("red_far is in the wrong room")

    def test_a_button_next_to_the_gate(self):
        self.plan["buttons"]["near"] = (-1.0, self.plan["side"] * 2.2, self.plan["side"] * math.pi / 2)
        self.expect("one robot could do both")

    def test_a_start_inside_a_pedestal(self):
        self.plan["starts"]["red"] = (*self.plan["gems"]["red_near"][:2], 0.0)
        self.expect("the red robot starts inside something")

    def test_robots_that_start_in_each_others_way(self):
        x, y, _ = self.plan["starts"]["red"]
        self.plan["starts"]["blue"] = (x + 0.3, y, 0.0)
        self.expect("start in each other's way")

    def test_a_gem_in_a_corner_that_nobody_reaches(self):
        self.plan["gems"]["blue_far"] = (3.7, 2.3, math.pi)
        self.expect("the blue robot cannot get to its far gem")

    def test_exits_side_by_side(self):
        x, y = self.plan["exits"]["red"]
        self.plan["exits"]["blue"] = (x, y + 0.5)
        self.expect("the exits are so close")

    def test_no_way_leads_through_the_wall(self):
        self.assertIsNone(lay.way(self.plan, (-1, 0), (1, 0)))

    def test_a_way_goes_around_another_robot(self):
        corners = lay.way(self.plan, (-2.6, 0.0), (-0.8, 0.0), others=((-1.7, 0.0),))
        self.assertGreater(len(corners), 1)
        self.assertGreater(lay.length((-2.6, 0.0), corners), 1.9)


if __name__ == "__main__":
    unittest.main()
