"""Pure-stdlib unit tests for Subnautica: Cyclops Engine Room rules state machine."""

from __future__ import annotations

import unittest

from env.rules import Game, NUMBERS, RULES


class TestRules(unittest.TestCase):
    def test_numbers_and_rules_catalog_complete(self):
        for key in (
            "depleted_cells_total",
            "charged_cells_total",
            "hull_patch_points",
            "depleted_discharge_points",
            "charged_seat_points",
            "breaker_engage_points",
            "premature_breaker_penalty_pts",
            "target_score_pts",
            "hull_flood_rate_pct_per_s",
            "reserve_power_deadline_s",
            "breaker_angle_rad",
            "arc_detect_radius_m",
            "arc_hit_radius_m",
        ):
            self.assertIn(key, NUMBERS)
            self.assertEqual(len(NUMBERS[key]), 4)
        for rule in (
            "hull_breach_flooding",
            "breaker_interlock_enforcement",
            "arc_hazard_enforcement",
            "handling_enforcement",
            "reserve_power_deadline",
        ):
            self.assertIn(rule, RULES)

    def test_unknown_rule_raises(self):
        with self.assertRaises(ValueError):
            Game(off=("nonexistent_rule",))

    def test_winning_sequence_reaches_8_pts_and_100_benchmark(self):
        g = Game()
        g.tick(12.0)
        g.happen("hull_breach_sealed", item="hull_patch")
        self.assertTrue(g.hull_patched)
        self.assertEqual(g.score, 1.0)
        flood_at_seal = g.flood_pct
        g.tick(20.0)
        self.assertEqual(g.flood_pct, flood_at_seal)

        g.happen("depleted_bay_cleared", bay="bay_0", cell="depleted_0")
        g.happen("depleted_cell_discharged", cell="depleted_0", origin_bay="bay_0")
        g.happen("depleted_bay_cleared", bay="bay_2", cell="depleted_1")
        g.happen("depleted_cell_discharged", cell="depleted_1", origin_bay="bay_2")
        self.assertEqual(g.score, 3.0)

        for i in range(4):
            g.happen("charged_cell_seated", bay=f"bay_{i}", cell=f"charged_{i}")
        self.assertEqual(g.score, 7.0)
        self.assertTrue(g.prerequisites_met)
        self.assertFalse(g.completed)

        g.happen("breaker_pulled", angle_rad=1.22)
        self.assertEqual(g.score, 8.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.over)
        self.assertEqual(g.trace[-1]["event"], "propulsion_restored")

    def test_duplicate_milestones_are_ignored(self):
        g = Game()
        g.happen("hull_breach_sealed", item="hull_patch")
        g.happen("hull_breach_sealed", item="hull_patch")
        g.happen("depleted_cell_discharged", cell="depleted_0", origin_bay="bay_0")
        g.happen("depleted_cell_discharged", cell="depleted_0", origin_bay="bay_0")
        g.happen("charged_cell_seated", bay="bay_0", cell="charged_0")
        g.happen("charged_cell_seated", bay="bay_0", cell="charged_0")
        self.assertEqual(g.score, 3.0)
        self.assertEqual(len(g.discharged_depleted), 1)
        self.assertEqual(len(g.charged_bays), 1)

    def test_blocked_bay_rejects_charged_cell(self):
        g = Game()
        g.happen("charged_cell_seated", bay="bay_0", cell="charged_0", bay_blocked_by_depleted=True)
        self.assertEqual(g.score, 0.0)
        self.assertEqual(len(g.charged_bays), 0)
        self.assertEqual(g.trace[-1]["event"], "bay_blocked_rejected")

    def test_premature_breaker_flip_penalizes_and_does_not_complete(self):
        g = Game()
        g.happen("charged_cell_seated", bay="bay_1", cell="charged_0")
        g.happen("charged_cell_seated", bay="bay_3", cell="charged_1")
        self.assertEqual(g.score, 2.0)
        g.happen("breaker_pulled", angle_rad=1.20)
        self.assertFalse(g.completed)
        self.assertFalse(g.over)
        self.assertFalse(g.breaker_engaged)
        self.assertEqual(g.breaker_fault_count, 1)
        self.assertEqual(g.score, 1.0)
        self.assertEqual(g.prohibited_events, ["premature_breaker_flip"])
        self.assertEqual(g.trace[-1]["event"], "premature_breaker_flip")

    def test_breaker_interlock_off_allows_early_shortcut_completion(self):
        g = Game(off=("breaker_interlock_enforcement",))
        self.assertEqual(g.target_score, 3.0)
        g.happen("charged_cell_seated", bay="bay_1", cell="charged_0")
        g.happen("charged_cell_seated", bay="bay_3", cell="charged_1")
        g.happen("breaker_pulled", angle_rad=1.20)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.score, 3.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertEqual(g.prohibited_events, [])
        self.assertEqual(g.trace[-1]["event"], "propulsion_restored_interlock_off")

    def test_hull_breach_flooding_ends_trial_at_80s(self):
        g = Game()
        g.tick(79.5)
        self.assertFalse(g.over)
        g.tick(0.6)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertAlmostEqual(g.flood_pct, 100.0, places=3)
        self.assertEqual(g.trace[-1]["event"], "hull_flood_critical")

    def test_hull_breach_flooding_off_allows_deferred_patching(self):
        g = Game(off=("hull_breach_flooding",))
        g.tick(110.0)
        self.assertFalse(g.over)
        self.assertEqual(g.flood_pct, 0.0)
        self.assertIsNone(g.flood_time_remaining_s)

    def test_arc_hazard_hit_disables_robot_when_enforced(self):
        g = Game()
        g.happen("arc_hazard_alerted", distance_m=2.1)
        self.assertTrue(g.arc_alerted)
        g.happen("arc_hazard_hit", distance_m=0.55)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.integrity_pct, 0.0)
        self.assertEqual(g.trace[-1]["event"], "arc_hazard_hit")

    def test_arc_hazard_rule_off_ignores_alert_and_hit(self):
        g = Game(off=("arc_hazard_enforcement",))
        g.happen("arc_hazard_alerted", distance_m=1.2)
        g.happen("arc_hazard_hit", distance_m=0.3)
        self.assertFalse(g.arc_alerted)
        self.assertFalse(g.over)
        self.assertEqual(g.integrity_pct, 100.0)

    def test_thrown_item_disqualified_when_handling_enforced(self):
        g = Game()
        g.happen("item_thrown", item="charged_0", speed_mps=1.9)
        self.assertIn("item_thrown", g.prohibited_events)
        g.happen("charged_cell_seated", bay="bay_0", cell="charged_0")
        self.assertEqual(g.score, 0.0)
        self.assertEqual(g.trace[-1]["event"], "charged_cell_throw_rejected")

    def test_shoved_item_logs_prohibited_event_when_handling_enforced(self):
        g = Game()
        g.happen("item_shoved_on_deck", item="hull_patch", distance_m=0.75)
        self.assertEqual(g.prohibited_events, ["item_shoved_on_deck"])

    def test_handling_enforcement_off_ignores_throw_and_shove(self):
        g = Game(off=("handling_enforcement",))
        g.happen("item_shoved_on_deck", item="charged_0", distance_m=0.9)
        g.happen("item_thrown", item="charged_0", speed_mps=2.3)
        self.assertEqual(g.prohibited_events, [])
        g.happen("charged_cell_seated", bay="bay_0", cell="charged_0")
        self.assertEqual(g.score, 1.0)

    def test_reserve_power_deadline_expires_when_hull_patched(self):
        g = Game()
        g.happen("hull_breach_sealed", item="hull_patch")
        g.tick(g.reserve_deadline_s - 0.5)
        self.assertFalse(g.over)
        g.tick(0.5)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertEqual(g.trace[-1]["event"], "reserve_power_expired")

    def test_reserve_power_deadline_off_falls_back_to_safety_timeout(self):
        g = Game(off=("hull_breach_flooding", "reserve_power_deadline"))
        g.tick(g.reserve_deadline_s + 10.0)
        self.assertFalse(g.over)
        g.tick(g.safety_timeout_s)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.trace[-1]["event"], "safety_timeout")

    def test_events_after_game_over_ignored(self):
        g = Game()
        g.happen("arc_hazard_hit", distance_m=0.4)
        n = len(g.trace)
        g.happen("hull_breach_sealed", item="hull_patch")
        g.happen("charged_cell_seated", bay="bay_0", cell="charged_0")
        g.tick(5.0)
        self.assertEqual(len(g.trace), n)
        self.assertEqual(g.score, 0.0)

    def test_clock_str_format_and_flood_eta(self):
        g = Game()
        self.assertRegex(g.clock_str, r"^\d+:\d{2}$")
        self.assertAlmostEqual(g.flood_time_remaining_s, 80.0, places=2)
        g.tick(20.0)
        self.assertAlmostEqual(g.flood_time_remaining_s, 60.0, places=2)


if __name__ == "__main__":
    unittest.main()
