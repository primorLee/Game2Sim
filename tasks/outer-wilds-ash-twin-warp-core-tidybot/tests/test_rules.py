"""Pure-stdlib unit tests for Outer Wilds Ash Twin Project rules in env/rules.py."""

import unittest

from env.rules import Game, NUMBERS, RULES


class TestAshTwinRules(unittest.TestCase):
    def test_numbers_and_rules_metadata_complete(self):
        self.assertGreaterEqual(len(NUMBERS), 18)
        for key, spec in NUMBERS.items():
            self.assertEqual(len(spec), 4, f"NUMBERS[{key}] must be a 4-tuple")
            self.assertIsInstance(spec[2], str)
            self.assertIsInstance(spec[3], str)
        expected_rules = {
            "thermal_pulse_enforcement",
            "interlock_sequence_enforcement",
            "warp_core_fragility_enforcement",
            "handling_enforcement",
            "supernova_time_limit",
        }
        self.assertEqual(set(RULES.keys()), expected_rules)

    def test_unknown_rule_off_raises(self):
        with self.assertRaises(ValueError):
            Game(off=("does_not_exist",))

    def test_full_winning_progression_scores_6_and_100(self):
        g = Game()
        g.happen("projection_stone_1_seated", stone="stone_a", depression_mm=24.0)
        self.assertEqual(g.source_score, 1.0)
        self.assertEqual(g.benchmark_score, 15.0)
        self.assertFalse(g.shutter_unlocked)

        g.happen("projection_stone_2_seated", stone="stone_b", depression_mm=24.0)
        self.assertEqual(g.source_score, 2.0)
        self.assertEqual(g.benchmark_score, 30.0)
        self.assertTrue(g.both_sockets_seated)
        self.assertFalse(g.shutter_unlocked)

        g.happen("orb_lever_pulled", angle_deg=66.5)
        self.assertTrue(g.orb_lever_engaged)
        self.assertTrue(g.shutter_unlocked)
        self.assertEqual(g.source_score, 3.0)
        self.assertEqual(g.benchmark_score, 45.0)

        g.happen("containment_shutter_opened", slide_m=0.25)
        self.assertTrue(g.containment_shutter_open)
        self.assertEqual(g.source_score, 4.0)
        self.assertEqual(g.benchmark_score, 60.0)

        g.happen("warp_core_extracted", core_z_m=0.45)
        self.assertTrue(g.warp_core_extracted)
        self.assertEqual(g.source_score, 5.0)
        self.assertEqual(g.benchmark_score, 80.0)

        g.happen("vessel_warp_core_seated", tilt_deg=0.8)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.over)
        self.assertEqual(g.source_score, 6.0)
        self.assertEqual(g.benchmark_score, 100.0)

    def test_stone_removal_unlatches_socket_and_updates_score(self):
        g = Game()
        g.happen("projection_stone_1_seated", stone="stone_a")
        self.assertTrue(g.socket_1_seated)
        self.assertEqual(g.source_score, 1.0)
        g.happen("projection_stone_1_removed", stone="stone_a")
        self.assertFalse(g.socket_1_seated)
        self.assertEqual(g.source_score, 0.0)
        self.assertEqual(g.benchmark_score, 0.0)

    def test_premature_lever_pull_blocked_when_interlock_enforced(self):
        g = Game()
        g.happen("orb_lever_pulled", angle_deg=65.0)
        self.assertFalse(g.orb_lever_engaged)
        self.assertFalse(g.shutter_unlocked)
        self.assertIn("premature_lever_bypass_attempt", g.prohibited_events)

        # Still blocked with only 1 stone seated
        g.happen("projection_stone_1_seated", stone="stone_a")
        g.happen("orb_lever_pulled", angle_deg=65.0)
        self.assertFalse(g.orb_lever_engaged)
        self.assertFalse(g.shutter_unlocked)

    def test_premature_lever_pull_unlocks_when_interlock_rule_off(self):
        g = Game(off=("interlock_sequence_enforcement",))
        g.happen("orb_lever_pulled", angle_deg=65.0)
        self.assertTrue(g.orb_lever_engaged)
        self.assertTrue(g.shutter_unlocked)
        self.assertEqual(g.prohibited_events, [])

    def test_thermal_pulse_strike_ends_trial_with_penalty(self):
        g = Game()
        g.happen("projection_stone_1_seated", stone="stone_a")
        g.happen("projection_stone_2_seated", stone="stone_b")
        g.happen("orb_lever_pulled", angle_deg=66.0)
        g.happen("containment_shutter_opened", slide_m=0.25)
        g.happen("warp_core_extracted", core_z_m=0.45)
        self.assertEqual(g.benchmark_score, 80.0)

        g.happen("thermal_pulse_strike", gap_half_m=0.02)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.thermal_fault)
        self.assertEqual(g.benchmark_score, 55.0)

        # Ignored when thermal_pulse_enforcement is OFF
        g_off = Game(off=("thermal_pulse_enforcement",))
        g_off.happen("thermal_pulse_strike", gap_half_m=0.02)
        self.assertFalse(g_off.over)
        self.assertFalse(g_off.thermal_fault)

    def test_warp_core_shatter_ends_trial_with_penalty(self):
        g = Game()
        g.happen("projection_stone_1_seated", stone="stone_a")
        g.happen("projection_stone_2_seated", stone="stone_b")
        g.happen("orb_lever_pulled", angle_deg=66.0)
        g.happen("containment_shutter_opened", slide_m=0.25)
        g.happen("warp_core_extracted", core_z_m=0.45)
        g.happen("warp_core_shattered", cause="impact_shock", metric=2.1)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.warp_core_shattered)
        self.assertEqual(g.benchmark_score, 50.0)

        g_off = Game(off=("warp_core_fragility_enforcement",))
        g_off.happen("warp_core_shattered", cause="impact_shock", metric=2.1)
        self.assertFalse(g_off.over)
        self.assertFalse(g_off.warp_core_shattered)

    def test_thrown_stone_disqualified_from_socket_when_handling_enforced(self):
        g = Game()
        g.happen("object_thrown", object="stone_a", speed_mps=1.5)
        self.assertIn("object_thrown", g.prohibited_events)
        g.happen("projection_stone_1_seated", stone="stone_a")
        self.assertFalse(g.socket_1_seated)
        self.assertEqual(g.trace[-1]["event"], "thrown_object_rejected")

        g_off = Game(off=("handling_enforcement",))
        g_off.happen("object_thrown", object="stone_a", speed_mps=1.5)
        g_off.happen("projection_stone_1_seated", stone="stone_a")
        self.assertTrue(g_off.socket_1_seated)

    def test_supernova_timer_expires_and_clock_formats(self):
        g = Game()
        limit = g.supernova_time_limit_s
        self.assertEqual(g.clock_str, f"{int(limit // 60)}:{int(limit % 60):02d}")
        g.tick(limit - 1.0)
        self.assertFalse(g.over)
        g.tick(1.0)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertEqual(g.trace[-1]["event"], "supernova_expired")

        g_off = Game(off=("supernova_time_limit",))
        g_off.tick(limit + 5.0)
        self.assertFalse(g_off.over)
        g_off.tick(g_off.safety_timeout_s)
        self.assertTrue(g_off.over)
        self.assertEqual(g_off.trace[-1]["event"], "safety_timeout")

    def test_shutter_tamper_and_arm_nudge_logged_in_prohibited_events(self):
        g = Game()
        g.happen("shutter_reach_through_attempt", slide_m=0.0)
        g.happen("arm_socket_nudge_attempt", socket="socket_1", depression_mm=20.0)
        self.assertIn("shutter_reach_through_attempt", g.prohibited_events)
        self.assertIn("arm_socket_nudge_attempt", g.prohibited_events)


if __name__ == "__main__":
    unittest.main()
