"""Pure-stdlib unit tests for Sons of the Forest: Log Shelter rules state machine."""

from __future__ import annotations

import unittest

from env.rules import Game, NUMBERS, RULES


class TestRules(unittest.TestCase):
    def test_numbers_and_rules_catalog_complete(self):
        for key in (
            "saplings_total",
            "logs_total",
            "sapling_fell_points",
            "log_seat_points",
            "gate_latch_points",
            "target_score_pts",
            "dusk_time_limit_s",
            "sapling_fell_angle_rad",
            "gate_latch_angle_rad",
            "raider_detect_radius_m",
            "raider_ambush_radius_m",
        ):
            self.assertIn(key, NUMBERS)
            self.assertEqual(len(NUMBERS[key]), 4)
        for rule in (
            "raider_patrol_enforcement",
            "gate_latch_enforcement",
            "handling_enforcement",
            "dusk_time_limit",
        ):
            self.assertIn(rule, RULES)

    def test_unknown_rule_raises(self):
        with self.assertRaises(ValueError):
            Game(off=("unknown_rule_xyz",))

    def test_winning_sequence_reaches_8_pts_and_100_benchmark(self):
        g = Game()
        g.happen("sapling_felled", sapling="sapling_0", angle_rad=1.35)
        g.happen("sapling_felled", sapling="sapling_1", angle_rad=1.38)
        self.assertEqual(g.score, 2.0)
        self.assertFalse(g.completed)
        for i in range(5):
            req = f"sapling_{i}" if i < 2 else None
            g.happen("log_seated", bay=f"bay_{i}", log=f"log_{i}", requires_sapling=req)
        self.assertEqual(g.score, 7.0)
        self.assertFalse(g.completed)
        g.happen("gate_latched", angle_rad=1.22)
        self.assertEqual(g.score, 8.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.over)
        self.assertEqual(g.trace[-1]["event"], "shelter_completed")

    def test_duplicate_milestones_are_ignored(self):
        g = Game()
        g.happen("sapling_felled", sapling="sapling_0", angle_rad=1.30)
        g.happen("sapling_felled", sapling="sapling_0", angle_rad=1.35)
        g.happen("log_seated", bay="bay_0", log="log_0", requires_sapling="sapling_0")
        g.happen("log_seated", bay="bay_0", log="log_0", requires_sapling="sapling_0")
        g.happen("gate_latched", angle_rad=1.20)
        g.happen("gate_latched", angle_rad=1.25)
        self.assertEqual(g.score, 3.0)
        self.assertEqual(len(g.felled_saplings), 1)
        self.assertEqual(len(g.seated_logs), 1)

    def test_sapling_log_rejected_if_parent_sapling_not_felled(self):
        g = Game()
        g.happen("log_seated", bay="bay_0", log="log_0", requires_sapling="sapling_0")
        self.assertEqual(g.score, 0.0)
        self.assertEqual(len(g.seated_logs), 0)
        self.assertEqual(g.trace[-1]["event"], "unfelled_sapling_log_rejected")

    def test_raider_ambush_ends_trial_when_enforced(self):
        g = Game()
        g.happen("raider_alerted", distance_m=2.3)
        self.assertTrue(g.raider_alerted)
        g.happen("raider_ambush", distance_m=0.62)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.score, 0.0)
        self.assertEqual(g.trace[-1]["event"], "raider_ambush")

    def test_raider_patrol_rule_off_ignores_alert_and_ambush(self):
        g = Game(off=("raider_patrol_enforcement",))
        g.happen("raider_alerted", distance_m=1.4)
        g.happen("raider_ambush", distance_m=0.4)
        self.assertFalse(g.raider_alerted)
        self.assertFalse(g.over)
        g.happen("sapling_felled", sapling="sapling_0", angle_rad=1.3)
        self.assertEqual(g.score, 1.0)

    def test_gate_left_unlatched_prevents_completion_and_logs_prohibited_event(self):
        g = Game()
        g.happen("sapling_felled", sapling="sapling_0", angle_rad=1.35)
        g.happen("sapling_felled", sapling="sapling_1", angle_rad=1.35)
        for i in range(5):
            g.happen("log_seated", bay=f"bay_{i}", log=f"log_{i}", requires_sapling=f"sapling_{i}" if i < 2 else None)
        g.happen("gate_left_unlatched", gate_angle_rad=0.02)
        self.assertFalse(g.completed)
        self.assertEqual(g.score, 7.0)
        self.assertEqual(g.prohibited_events, ["gate_left_unlatched"])
        # Deduplicated on repeat
        g.happen("gate_left_unlatched", gate_angle_rad=0.02)
        self.assertEqual(len(g.prohibited_events), 1)

    def test_gate_latch_enforcement_off_completes_on_fifth_log(self):
        g = Game(off=("gate_latch_enforcement",))
        self.assertEqual(g.target_score, 7.0)
        g.happen("sapling_felled", sapling="sapling_0", angle_rad=1.35)
        g.happen("sapling_felled", sapling="sapling_1", angle_rad=1.35)
        for i in range(5):
            g.happen("log_seated", bay=f"bay_{i}", log=f"log_{i}", requires_sapling=f"sapling_{i}" if i < 2 else None)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.score, 7.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertEqual(g.prohibited_events, [])
        self.assertEqual(g.trace[-1]["event"], "shelter_completed_unlatched")

    def test_thrown_log_disqualified_when_handling_enforced(self):
        g = Game()
        g.happen("log_thrown", log="log_2", speed_mps=1.85)
        self.assertIn("log_thrown", g.prohibited_events)
        g.happen("log_seated", bay="bay_2", log="log_2")
        self.assertEqual(g.score, 0.0)
        self.assertEqual(g.trace[-1]["event"], "log_throw_rejected")

    def test_shoved_log_logs_prohibited_event_when_handling_enforced(self):
        g = Game()
        g.happen("log_shoved_on_floor", log="log_3", distance_m=0.80)
        self.assertEqual(g.prohibited_events, ["log_shoved_on_floor"])

    def test_handling_enforcement_off_ignores_throw_and_shove(self):
        g = Game(off=("handling_enforcement",))
        g.happen("log_shoved_on_floor", log="log_2", distance_m=0.90)
        g.happen("log_thrown", log="log_2", speed_mps=2.2)
        self.assertEqual(g.prohibited_events, [])
        g.happen("log_seated", bay="bay_2", log="log_2")
        self.assertEqual(g.score, 1.0)

    def test_dusk_time_limit_expires_trial(self):
        g = Game()
        g.tick(g.dusk_time_limit_s - 0.5)
        self.assertFalse(g.over)
        g.tick(0.5)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertEqual(g.trace[-1]["event"], "dusk_time_expired")

    def test_dusk_time_limit_off_falls_back_to_safety_timeout(self):
        g = Game(off=("dusk_time_limit",))
        g.tick(g.dusk_time_limit_s + 10.0)
        self.assertFalse(g.over)
        g.tick(g.safety_timeout_s)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.trace[-1]["event"], "safety_timeout")

    def test_events_after_game_over_ignored(self):
        g = Game()
        g.happen("raider_ambush", distance_m=0.5)
        n = len(g.trace)
        g.happen("sapling_felled", sapling="sapling_0", angle_rad=1.4)
        g.happen("log_seated", bay="bay_0", log="log_2")
        g.tick(5.0)
        self.assertEqual(len(g.trace), n)
        self.assertEqual(g.score, 0.0)

    def test_clock_str_format(self):
        g = Game()
        self.assertRegex(g.clock_str, r"^\d+:\d{2}$")
        g.tick(45.0)
        self.assertLess(g.time_remaining_s, g.dusk_time_limit_s)


if __name__ == "__main__":
    unittest.main()
