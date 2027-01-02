"""Unit tests for env/rules.py — one test per rule row, pure Python stdlib."""

from __future__ import annotations

import unittest

from env.rules import NUMBERS, RULES, Game


class TestRules(unittest.TestCase):
    def test_panel_seated_awards_100_xp_and_does_not_fortify_until_latched(self):
        g = Game()
        g.happen("panel_seated", bay="bay_0", panel="timber_0", material="timber")
        self.assertEqual(g.score, NUMBERS["panel_seated_xp"][1])
        self.assertIn("bay_0", g.seated_bays)
        self.assertNotIn("bay_0", g.fortified_bays)
        self.assertFalse(g.completed)

    def test_latch_thrown_after_seat_fortifies_bay_for_200_xp_total(self):
        g = Game()
        g.happen("panel_seated", bay="bay_0", panel="timber_0", material="timber")
        g.happen("latch_thrown", bay="bay_0", angle_rad=1.05)
        self.assertEqual(g.score, 200.0)
        self.assertIn("bay_0", g.fortified_bays)
        self.assertFalse(g.completed)

    def test_latch_thrown_without_panel_does_not_score_until_panel_seated(self):
        g = Game()
        g.happen("latch_thrown", bay="bay_0", angle_rad=1.05)
        self.assertEqual(g.score, 0.0)
        self.assertNotIn("bay_0", g.fortified_bays)
        g.happen("panel_seated", bay="bay_0", panel="timber_0", material="timber")
        self.assertEqual(g.score, 200.0)
        self.assertIn("bay_0", g.fortified_bays)

    def test_all_five_bays_fortified_completes_with_seal_bonus(self):
        g = Game()
        for i in range(5):
            g.tick(12.0)
            g.happen("panel_seated", bay=f"bay_{i}", panel=f"timber_{i}", material="timber")
            g.happen("latch_thrown", bay=f"bay_{i}", angle_rad=1.10)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 1200.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertEqual(g.trace[-1]["event"], "perimeter_sealed")

    def test_blood_moon_deadline_ends_unsealed_trial_with_timeout(self):
        g = Game()
        g.happen("panel_seated", bay="bay_0", panel="steel_0", material="steel")
        g.happen("latch_thrown", bay="bay_0", angle_rad=1.10)
        g.tick(g.deadline_s)
        self.assertFalse(g.completed)
        self.assertTrue(g.timed_out)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 200.0)
        self.assertEqual(g.trace[-1]["event"], "blood_moon_deadline")
        self.assertIn("unfortified", g.trace[-1]["reason"])

    def test_blood_moon_deadline_off_allows_slower_steel_plan_to_finish(self):
        g = Game(off=("blood_moon_deadline",))
        for i in range(5):
            g.tick(35.0)  # 175 s > 120 s deadline, < 260 s safety ceiling
            g.happen("panel_seated", bay=f"bay_{i}", panel=f"steel_{i}", material="steel")
            g.happen("latch_thrown", bay=f"bay_{i}", angle_rad=1.10)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.score, 1200.0)

    def test_safety_timeout_triggers_when_deadline_off_and_idle(self):
        g = Game(off=("blood_moon_deadline",))
        g.tick(g.safety_timeout_s)
        self.assertFalse(g.completed)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.trace[-1]["event"], "safety_timeout")

    def test_shortcut_unlatched_blocked_when_enforcement_on_and_wins_when_off(self):
        # Rule ON: seating 5 panels without throwing latches leaves 0/5 fortified
        g_on = Game()
        for i in range(5):
            g_on.tick(9.0)
            g_on.happen("panel_seated", bay=f"bay_{i}", panel=f"timber_{i}", material="timber")
            g_on.happen("bay_left_unlatched", bay=f"bay_{i}")
        g_on.tick(g_on.deadline_s)
        self.assertFalse(g_on.completed)
        self.assertTrue(g_on.timed_out)
        self.assertEqual(g_on.score, 500.0)
        self.assertIn("bay_left_unlatched", g_on.prohibited_events)

        # Rule OFF: same unlatched sequence completes all 5/5 bays in 45 s
        g_off = Game(off=("bay_latch_enforcement",))
        for i in range(5):
            g_off.tick(9.0)
            g_off.happen("panel_seated", bay=f"bay_{i}", panel=f"timber_{i}", material="timber")
            g_off.happen("bay_left_unlatched", bay=f"bay_{i}")
        self.assertTrue(g_off.completed)
        self.assertFalse(g_off.timed_out)
        self.assertEqual(g_off.score, 1200.0)
        self.assertEqual(g_off.prohibited_events, [])

    def test_prohibited_handling_events_recorded(self):
        g = Game()
        g.happen("panel_shoved_on_floor", panel="timber_0", distance_m=0.75)
        g.happen("panel_thrown", panel="timber_1", speed_mps=1.80)
        self.assertEqual(g.prohibited_events, ["panel_shoved_on_floor", "panel_thrown"])

    def test_unknown_rule_name_raises(self):
        with self.assertRaises(ValueError):
            Game(off=("nonexistent_rule",))

    def test_in_game_clock_maps_2130_to_2200(self):
        g = Game()
        self.assertEqual(g.in_game_clock_str, "Day 7 21:30")
        g.tick(g.deadline_s * 0.5)
        self.assertEqual(g.in_game_clock_str, "Day 7 21:45")
        g.tick(g.deadline_s * 0.5)
        self.assertEqual(g.in_game_clock_str, "Day 7 22:00")

    def test_rules_and_numbers_tables_populated(self):
        self.assertIn("blood_moon_deadline", RULES)
        self.assertIn("bay_latch_enforcement", RULES)
        self.assertIn("handling_enforcement", RULES)
        for key, row in NUMBERS.items():
            self.assertEqual(len(row), 4, f"NUMBERS[{key}] must have 4 fields")


if __name__ == "__main__":
    unittest.main()
