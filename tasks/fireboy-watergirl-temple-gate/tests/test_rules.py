"""The rule table is exercised with a stream of physical measurements."""

import unittest

from env.rules import GATES, GEMS, NUMBERS, PLATES, ROBOTS, RULES, Game


def press(g, index, weight=37.5, dwell=0.3, crate=False):
    g.happen("plate", plate=PLATES[index], force=weight, dwell=dwell, crate=crate)


def lift(g, index, height=0.08, dwell=0.30, wrong=False):
    g.happen(
        "lift",
        gem=GEMS[index],
        robot=ROBOTS[(index + wrong) % 2],
        height=height,
        dwell=dwell,
    )


class Rules(unittest.TestCase):
    def test_all_numbers_have_units_and_origin(self):
        for name, row in NUMBERS.items():
            self.assertEqual(len(row), 4, name)
            self.assertTrue(row[2] and row[3] and row[1] > 0, name)

    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            self.assertEqual(Game([rule]).off, {rule})
        with self.assertRaises(ValueError):
            Game(["misspelled"])

    def test_pressure_and_both_sides_of_first_gate(self):
        g = Game()
        press(g, 0, 34.999)
        self.assertFalse(g.open["gate_a"])
        press(g, 0, 35)
        press(g, 1)
        press(g, 0, 0)
        self.assertTrue(g.open["gate_a"])
        press(g, 1, 0)
        self.assertFalse(g.open["gate_a"])
        self.assertEqual(
            [e["direction"] for e in g.events if e["event"] == "gate_command"],
            ["raise", "lower"],
        )

    def test_only_outer_press_is_latched_in_ablation(self):
        g = Game(["button_requires_hold"])
        press(g, 1)
        press(g, 1, 0)
        self.assertFalse(g.open["gate_a"])
        press(g, 0)
        press(g, 0, 0)
        self.assertTrue(g.open["gate_a"])
        self.assertEqual(g.pressed, set())

    def test_elemental_hazards_and_immunity(self):
        for i, pool in enumerate(("lava_pool", "water_pool")):
            g = Game()
            g.happen("pool", robot=ROBOTS[i], pool=pool)
            self.assertFalse(g.over)
            g.happen("pool", robot=ROBOTS[1 - i], pool=pool)
            self.assertEqual(g.loss_reason, ("overheat", "short_circuit")[i])
            g = Game(["elemental_hazards"])
            g.happen("pool", robot=ROBOTS[1 - i], pool=pool)
            self.assertFalse(g.over)

    def test_goo_kills_both_even_with_elemental_rules_off(self):
        for robot in ROBOTS:
            g = Game(["elemental_hazards"])
            g.happen("pool", robot=robot, pool="goo_pool")
            self.assertEqual(g.loss_reason, "goo_contact")
            self.assertFalse(g.timed_out)
            g = Game(["goo_fatal"])
            g.happen("pool", robot=robot, pool="goo_pool")
            self.assertFalse(g.over)

    def test_friction_lift_height_duration_and_no_double_credit(self):
        g = Game()
        lift(g, 0, 0.079)
        lift(g, 0, dwell=0.299)
        self.assertEqual(g.source_score, 0)
        lift(g, 0)
        lift(g, 0)
        self.assertEqual((g.source_score, g.benchmark_score), (1, 12.5))

    def test_prohibited_wrong_role_is_not_collection(self):
        g = Game()
        lift(g, 1, wrong=True)
        self.assertEqual(g.loss_reason, "wrong_element_gem")
        self.assertFalse(g.gems)
        g = Game(["gem_matching_role"])
        lift(g, 1, wrong=True)
        self.assertEqual(g.gems, {"blue_gem_1"})

    def test_over_centre_or_momentary_lever(self):
        for off in ([], ["lever_latches"]):
            g = Game(off)
            g.happen("hinge", angle=44.999)
            self.assertFalse(g.open["lever_gate"])
            g.happen("hinge", angle=45)
            self.assertTrue(g.open["lever_gate"])
            g.happen("hinge", angle=-45)
            self.assertEqual(g.open["lever_gate"], not off)

    def test_crate_plate_rejects_light_unsettled_or_unidentified_load(self):
        g = Game()
        press(g, 2, 0.35 * 9.81)
        press(g, 2, 38, crate=False)
        press(g, 2, 38, dwell=0.249, crate=True)
        self.assertFalse(g.open["gate_b"])
        press(g, 2, 35, dwell=0.25, crate=True)
        press(g, 2, 0)
        self.assertTrue(g.open["gate_b"])
        g = Game(["crate_holds_plate"])
        press(g, 2)
        self.assertTrue(g.open["gate_b"])

    def test_both_exits_only_after_matching_collection(self):
        g = Game()
        g.happen("both_inside", dwell=1.0)
        self.assertFalse(g.completed)
        for i in range(4):
            lift(g, i)
        g.happen("both_inside", dwell=0.499)
        self.assertFalse(g.over)
        g.happen("both_inside", dwell=0.50)
        self.assertEqual(g.source_score, 6)

    def test_rules_only_winning_and_losing_decision(self):
        for hold, off, won in [
            (True, [], True),
            (False, [], False),
            (False, ["button_requires_hold"], True),
        ]:
            g = Game(off)
            for i in (0, 1):
                lift(g, i)
            press(g, 0)
            if not hold:
                press(g, 0, 0)
            g.tick(3.0)
            if g.open[GATES[0]]:
                g.happen("passed_a", robot=ROBOTS[1])
                press(g, 1)
                press(g, 0, 0)
                g.happen("passed_a", robot=ROBOTS[0])
                g.happen("passed_a", robot=ROBOTS[0])
                g.happen("hinge", angle=46.0)
                lift(g, 2)
                lift(g, 3)
                press(g, 2, crate=True)
                g.happen("both_inside", dwell=0.50)
            g.tick(g.number["time_limit"])
            self.assertEqual(g.completed, won)
            self.assertEqual(g.timed_out, not won)
            self.assertEqual(g.source_score, 6 if won else 2)
            self.assertEqual(g.benchmark_score, 100 if won else 25)

    def test_solid_walls_and_wedges(self):
        for event, rule in [
            ("through_a_wall", "walls_solid"),
            ("gate_wedged", "gate_unwedged"),
        ]:
            g = Game()
            g.happen(event)
            self.assertEqual(g.loss_reason, event)
            self.assertTrue(g.over)
            g = Game([rule])
            g.happen(event)
            self.assertFalse(g.over)

    def test_deadline_is_an_independent_terminal_clock(self):
        g = Game()
        g.tick(g.number["time_limit"])
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        lift(g, 1)
        g.tick(5)
        self.assertEqual(g.events[-1]["clock"], "benchmark")
        self.assertEqual(g.seconds, g.number["time_limit"])
        g = Game(["deadline"])
        g.tick(g.number["time_limit"] * 2)
        self.assertFalse(g.over)
