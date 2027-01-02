"""Pure-stdlib unit tests for Party Animals: Lollipop Factory rules state machine."""

from __future__ import annotations

import unittest

from env.rules import Game, NUMBERS, RULES


class TestRules(unittest.TestCase):
    def test_numbers_and_rules_catalog_complete(self):
        for key in (
            "wrapped_candies_total",
            "giant_lollipops_total",
            "wrapped_candy_points",
            "giant_lollipop_points",
            "target_score_pts",
            "match_time_limit_s",
            "lever_open_angle_rad",
            "rival_detect_radius_m",
            "rival_tackle_radius_m",
        ):
            self.assertIn(key, NUMBERS)
            self.assertEqual(len(NUMBERS[key]), 4)
        for rule in (
            "rival_tackle_enforcement",
            "trapdoor_lever_enforcement",
            "handling_enforcement",
            "match_time_limit",
        ):
            self.assertIn(rule, RULES)

    def test_unknown_rule_raises(self):
        with self.assertRaises(ValueError):
            Game(off=("nonexistent_rule",))

    def test_winning_sequence_reaches_7_pts_and_100_benchmark(self):
        g = Game()
        g.happen("trapdoor_lever_pulled", angle_rad=0.95)
        self.assertTrue(g.trapdoor_open)
        g.happen("candy_delivered", candy="lollipop_0", kind="lollipop", points=3.0, via_open_chute=True)
        self.assertEqual(g.score, 3.0)
        self.assertFalse(g.completed)
        for i in range(4):
            g.happen("candy_delivered", candy=f"candy_{i}", kind="wrapped", points=1.0, via_open_chute=True)
        self.assertEqual(g.score, 7.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.over)
        self.assertEqual(g.trace[-1]["event"], "target_score_reached")

    def test_duplicate_candy_delivery_is_ignored(self):
        g = Game()
        g.happen("trapdoor_lever_pulled", angle_rad=0.90)
        g.happen("candy_delivered", candy="lollipop_0", kind="lollipop", points=3.0, via_open_chute=True)
        g.happen("candy_delivered", candy="lollipop_0", kind="lollipop", points=3.0, via_open_chute=True)
        self.assertEqual(g.score, 3.0)
        self.assertEqual(len(g.delivered_candies), 1)

    def test_rival_knockout_ends_trial_when_enforced(self):
        g = Game()
        g.happen("rival_alerted", distance_m=2.1)
        self.assertTrue(g.rival_alerted)
        g.happen("rival_knockout", distance_m=0.65)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.score, 0.0)
        self.assertEqual(g.trace[-1]["event"], "rival_knockout")

    def test_rival_tackle_rule_off_ignores_alert_and_knockout(self):
        g = Game(off=("rival_tackle_enforcement",))
        g.happen("rival_alerted", distance_m=1.2)
        g.happen("rival_knockout", distance_m=0.4)
        self.assertFalse(g.rival_alerted)
        self.assertFalse(g.over)
        g.happen("trapdoor_lever_pulled", angle_rad=1.0)
        g.happen("candy_delivered", candy="lollipop_0", kind="lollipop", points=3.0, via_open_chute=True)
        self.assertEqual(g.score, 3.0)

    def test_closed_trapdoor_dump_scores_zero_and_logs_prohibited_event(self):
        g = Game()
        g.happen("closed_trapdoor_dump", candy="lollipop_0", kind="lollipop")
        g.happen("candy_delivered", candy="lollipop_0", kind="lollipop", points=3.0, via_open_chute=False)
        self.assertEqual(g.score, 0.0)
        self.assertFalse(g.completed)
        self.assertEqual(g.prohibited_events, ["closed_trapdoor_dump"])
        # Duplicate closed dump for same candy is deduplicated
        g.happen("closed_trapdoor_dump", candy="lollipop_0", kind="lollipop")
        self.assertEqual(len(g.prohibited_events), 1)

    def test_trapdoor_lever_enforcement_off_allows_closed_lid_scoring(self):
        g = Game(off=("trapdoor_lever_enforcement",))
        g.happen("closed_trapdoor_dump", candy="lollipop_0", kind="lollipop")
        self.assertEqual(g.prohibited_events, [])
        g.happen("candy_delivered", candy="lollipop_0", kind="lollipop", points=3.0, via_open_chute=False)
        for i in range(4):
            g.happen("candy_delivered", candy=f"candy_{i}", kind="wrapped", points=1.0, via_open_chute=False)
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 7.0)

    def test_thrown_candy_is_disqualified_when_handling_enforced(self):
        g = Game()
        g.happen("trapdoor_lever_pulled", angle_rad=0.9)
        g.happen("candy_thrown", candy="candy_0", speed_mps=2.1)
        self.assertIn("candy_thrown", g.prohibited_events)
        g.happen("candy_delivered", candy="candy_0", kind="wrapped", points=1.0, via_open_chute=True)
        self.assertEqual(g.score, 0.0)
        self.assertEqual(g.trace[-1]["event"], "candy_throw_rejected")

    def test_shoved_candy_logs_prohibited_event_when_handling_enforced(self):
        g = Game()
        g.happen("candy_shoved_on_floor", candy="candy_1", distance_m=0.82)
        self.assertEqual(g.prohibited_events, ["candy_shoved_on_floor"])

    def test_handling_enforcement_off_ignores_throw_and_shove(self):
        g = Game(off=("handling_enforcement",))
        g.happen("trapdoor_lever_pulled", angle_rad=0.9)
        g.happen("candy_shoved_on_floor", candy="candy_0", distance_m=0.9)
        g.happen("candy_thrown", candy="candy_0", speed_mps=2.5)
        self.assertEqual(g.prohibited_events, [])
        g.happen("candy_delivered", candy="candy_0", kind="wrapped", points=1.0, via_open_chute=True)
        self.assertEqual(g.score, 1.0)

    def test_match_time_limit_expires_trial(self):
        g = Game()
        g.tick(g.match_time_limit_s - 0.5)
        self.assertFalse(g.over)
        g.tick(0.5)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertEqual(g.trace[-1]["event"], "match_time_expired")

    def test_match_time_limit_off_falls_back_to_safety_timeout(self):
        g = Game(off=("match_time_limit",))
        g.tick(g.match_time_limit_s + 5.0)
        self.assertFalse(g.over)
        g.tick(g.safety_timeout_s)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.trace[-1]["event"], "safety_timeout")

    def test_events_after_game_over_are_ignored(self):
        g = Game()
        g.happen("rival_knockout", distance_m=0.5)
        n = len(g.trace)
        g.happen("trapdoor_lever_pulled", angle_rad=1.0)
        g.happen("candy_delivered", candy="lollipop_0", kind="lollipop", points=3.0, via_open_chute=True)
        g.tick(10.0)
        self.assertEqual(len(g.trace), n)
        self.assertEqual(g.score, 0.0)

    def test_clock_str_format(self):
        g = Game()
        self.assertRegex(g.clock_str, r"^\d+:\d{2}$")
        g.tick(65.0)
        self.assertLess(g.time_remaining_s, g.match_time_limit_s)


if __name__ == "__main__":
    unittest.main()
