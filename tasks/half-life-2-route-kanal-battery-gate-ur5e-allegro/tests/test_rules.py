"""Pure-stdlib unit tests for `env/rules.py` (Half-Life 2: Route Kanal)."""

from __future__ import annotations

import unittest

from env.rules import Game, NUMBERS, RULES


class TestRules(unittest.TestCase):
    def test_full_six_milestone_progression(self) -> None:
        g = Game()
        self.assertEqual(g.source_score, 0.0)
        self.assertEqual(g.benchmark_score, 0.0)
        self.assertFalse(g.can_deactivate_forcefield())
        self.assertFalse(g.can_open_sluice_gate())
        self.assertFalse(g.can_extract_crate())

        g.happen("seesaw_tipped", blocks=3, angle_deg=0.0)
        self.assertEqual(g.source_score, 1.0)
        self.assertEqual(g.benchmark_score, 20.0)
        self.assertFalse(g.can_deactivate_forcefield())

        g.happen("battery_1_seated", battery="battery_1", socket="socket_1")
        self.assertEqual(g.source_score, 2.0)
        self.assertEqual(g.benchmark_score, 35.0)
        self.assertFalse(g.can_deactivate_forcefield())

        g.happen("battery_2_seated", battery="battery_2", socket="socket_2")
        self.assertEqual(g.source_score, 3.0)
        self.assertEqual(g.benchmark_score, 50.0)
        self.assertTrue(g.can_deactivate_forcefield())

        g.happen("forcefield_deactivated", slide_m=0.84)
        self.assertEqual(g.source_score, 4.0)
        self.assertEqual(g.benchmark_score, 65.0)
        self.assertFalse(g.can_open_sluice_gate())

        g.happen("sluice_lever_pulled", angle_deg=56.0)
        self.assertTrue(g.can_open_sluice_gate())
        g.happen("sluice_gate_opened", slide_m=0.84)
        self.assertEqual(g.source_score, 5.0)
        self.assertEqual(g.benchmark_score, 80.0)
        self.assertTrue(g.can_extract_crate())

        g.happen("supply_crate_extracted", object="supply_crate")
        self.assertTrue(g.completed)
        self.assertTrue(g.over)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.source_score, 6.0)
        self.assertEqual(g.benchmark_score, 100.0)

    def test_duplicate_battery_name_does_not_energize_both(self) -> None:
        g = Game()
        g.happen("seesaw_tipped", blocks=3)
        g.happen("battery_1_seated", battery="battery_1")
        g.happen("battery_2_seated", battery="battery_1")
        self.assertFalse(g.both_batteries_seated)
        self.assertFalse(g.can_deactivate_forcefield())
        self.assertEqual(g.batteries_seated_count, 1)

    def test_battery_removal_revokes_forcefield_permission(self) -> None:
        g = Game()
        g.happen("seesaw_tipped", blocks=3)
        g.happen("battery_1_seated", battery="battery_1")
        g.happen("battery_2_seated", battery="battery_2")
        g.happen("forcefield_deactivated", slide_m=0.82)
        self.assertEqual(g.source_score, 4.0)

        g.happen("battery_2_removed", battery="battery_2")
        self.assertFalse(g.can_deactivate_forcefield())
        g.happen("forcefield_reactivated", slide_m=0.10)
        self.assertFalse(g.forcefield_deactivated)
        self.assertEqual(g.source_score, 2.0)

    def test_premature_lever_or_extraction_logs_prohibited_bypass(self) -> None:
        g = Game()
        g.happen("sluice_lever_pulled", angle_deg=60.0)
        self.assertFalse(g.sluice_lever_latched)
        self.assertIn("forcefield_bypass_attempt", g.prohibited_events)

        g2 = Game()
        g2.happen("supply_crate_extracted", object="supply_crate")
        self.assertFalse(g2.completed)
        self.assertIn("forcefield_bypass_attempt", g2.prohibited_events)

    def test_combine_interlock_rule_off_allows_fast_extraction(self) -> None:
        g = Game(off=("combine_interlock_enforcement",))
        self.assertTrue(g.can_deactivate_forcefield())
        self.assertTrue(g.can_open_sluice_gate())
        self.assertTrue(g.can_extract_crate())
        g.happen("forcefield_bypass_attempt")
        self.assertEqual(g.prohibited_events, [])
        g.happen("supply_crate_extracted", object="supply_crate")
        self.assertTrue(g.completed)
        self.assertTrue(g.over)

    def test_manhack_strike_enforced_vs_off(self) -> None:
        g = Game()
        g.happen("seesaw_tipped", blocks=3)
        g.happen("battery_1_seated", battery="battery_1")
        g.happen("battery_2_seated", battery="battery_2")
        g.happen("forcefield_deactivated", slide_m=0.84)
        self.assertEqual(g.benchmark_score, 65.0)
        g.happen("manhack_blade_strike", robot_xy=[0.5, 0.0], manhack_y=0.0)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertTrue(g.manhack_struck)
        self.assertEqual(g.benchmark_score, 40.0)

        g_off = Game(off=("manhack_hazard_enforcement",))
        g_off.happen("manhack_blade_strike", robot_xy=[0.5, 0.0], manhack_y=0.0)
        self.assertFalse(g_off.over)
        self.assertFalse(g_off.manhack_struck)
        self.assertEqual(g_off.manhack_penalty, 0.0)

    def test_thrown_object_disqualified_when_handling_enforced(self) -> None:
        g = Game()
        g.happen("seesaw_tipped", blocks=3)
        g.happen("object_thrown", object="battery_1", speed_mps=1.8)
        self.assertIn("object_thrown", g.prohibited_events)
        g.happen("battery_1_seated", battery="battery_1")
        self.assertIsNone(g.socket_1_battery)

        g_off = Game(off=("handling_enforcement",))
        g_off.happen("seesaw_tipped", blocks=3)
        g_off.happen("object_thrown", object="battery_1", speed_mps=1.8)
        g_off.happen("battery_1_seated", battery="battery_1")
        self.assertEqual(g_off.socket_1_battery, "battery_1")

    def test_arm_nudge_and_floor_shove_logging(self) -> None:
        g = Game()
        g.happen("arm_seesaw_nudge_attempt", blocks=1, angle_deg=-2.0)
        g.happen("object_shoved_on_floor", object="block_1", distance_m=0.80)
        self.assertIn("arm_seesaw_nudge_attempt", g.prohibited_events)
        self.assertIn("object_shoved_on_floor", g.prohibited_events)

    def test_lockdown_timer_and_safety_ceiling(self) -> None:
        g = Game()
        limit = g.lockdown_time_limit_s
        g.tick(limit - 1.0)
        self.assertFalse(g.over)
        self.assertEqual(g.clock_str, "0:01")
        g.tick(1.0)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)

        g_off = Game(off=("lockdown_time_limit",))
        g_off.tick(limit + 10.0)
        self.assertFalse(g_off.over)
        g_off.tick(g_off.safety_timeout_s)
        self.assertTrue(g_off.over)
        self.assertTrue(g_off.timed_out)

    def test_unknown_rule_raises_and_numbers_schema(self) -> None:
        with self.assertRaises(ValueError):
            Game(off=("nonexistent_rule",))
        self.assertGreaterEqual(len(RULES), 4)
        for key, entry in NUMBERS.items():
            self.assertEqual(len(entry), 4, f"NUMBERS[{key}] must be 4-tuple")
            self.assertIsInstance(entry[3], str)
            self.assertTrue(entry[3].strip())


if __name__ == "__main__":
    unittest.main()
