"""Unit tests for env/rules.py — one test per rule row, pure Python stdlib."""

from __future__ import annotations

import unittest

from env.rules import NUMBERS, RULES, Game


class TestRules(unittest.TestCase):
    def test_jig_logs_and_craft_lever_craft_wooden_door(self):
        g = Game()
        g.happen("jig_log_seated", slot="jig_0", item="log_0")
        self.assertEqual(g.score, 50.0)
        # Pulling lever with only 1 log does NOT craft the door
        g.happen("craft_lever_pulled", angle_rad=1.05)
        self.assertFalse(g.door_crafted)
        self.assertEqual(g.score, 50.0)
        # Seating second log and pulling lever crafts the Wooden Door
        g.happen("jig_log_seated", slot="jig_1", item="log_1")
        self.assertEqual(g.score, 100.0)
        g.happen("craft_lever_pulled", angle_rad=1.05)
        self.assertTrue(g.door_crafted)
        self.assertEqual(g.score, 200.0)
        self.assertEqual(g.trace[-1]["event"], "door_crafted")

    def test_door_hang_and_close_require_crafted_door(self):
        g = Game()
        # Cannot hang or close before door is crafted
        g.happen("door_hung", item="wooden_door")
        self.assertFalse(g.door_hung)
        g.happen("door_closed", angle_rad=1.45)
        self.assertFalse(g.door_closed)
        # Craft -> hang -> close works sequentially
        g.happen("jig_log_seated", slot="jig_0", item="log_0")
        g.happen("jig_log_seated", slot="jig_1", item="log_1")
        g.happen("craft_lever_pulled", angle_rad=1.05)
        g.happen("door_hung", item="wooden_door")
        self.assertTrue(g.door_hung)
        self.assertEqual(g.score, 300.0)
        g.happen("door_closed", angle_rad=1.45)
        self.assertTrue(g.door_closed)
        self.assertEqual(g.score, 450.0)

    def test_winning_plan_by_rules_alone_completes_for_1000_pts(self):
        g = Game()
        g.tick(25.0)
        g.happen("jig_log_seated", slot="jig_0", item="log_0")
        g.happen("jig_log_seated", slot="jig_1", item="log_1")
        g.happen("craft_lever_pulled", angle_rad=1.05)
        g.happen("door_hung", item="wooden_door")
        g.happen("door_closed", angle_rad=1.45)
        for i in range(4):
            g.tick(14.0)
            g.happen("wall_bay_sealed", bay=f"wall_{i}", item=f"log_{i+2}")
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 1000.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertEqual(g.trace[-1]["event"], "shelter_sealed")

    def test_losing_plan_exhausts_finite_timber_budget_on_bolsters(self):
        g = Game()
        for i in range(4):
            g.tick(14.0)
            g.happen("wall_bay_sealed", bay=f"wall_{i}", item=f"log_{i}")
        g.happen("bolster_placed", slot="bolster_0", item="log_4")
        self.assertFalse(g.over)
        self.assertEqual(g.score, 425.0)
        g.happen("bolster_placed", slot="bolster_1", item="log_5")
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.score, 450.0)
        self.assertEqual(g.benchmark_score, 45.0)
        self.assertEqual(g.trace[-1]["event"], "timber_budget_exhausted")

    def test_finite_timber_budget_off_allows_losing_plan_to_complete_with_reserve_logs(self):
        g = Game(off=("finite_timber_budget",))
        for i in range(4):
            g.tick(14.0)
            g.happen("wall_bay_sealed", bay=f"wall_{i}", item=f"log_{i}")
        g.happen("bolster_placed", slot="bolster_0", item="log_4")
        g.happen("bolster_placed", slot="bolster_1", item="log_5")
        self.assertFalse(g.over)
        g.happen("reserve_timber_replenished", count=2)
        self.assertEqual(g.logs_remaining_budget, 2)
        g.happen("jig_log_seated", slot="jig_0", item="reserve_0")
        g.happen("jig_log_seated", slot="jig_1", item="reserve_1")
        g.happen("craft_lever_pulled", angle_rad=1.05)
        g.happen("door_hung", item="wooden_door")
        g.happen("door_closed", angle_rad=1.45)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.score, 1050.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertEqual(g.trace[-1]["event"], "shelter_sealed")

    def test_shortcut_raw_log_doorway_plug_blocked_when_on_and_wins_when_off(self):
        # Rule ON: plugging doorway with raw log logs prohibited event and never closes doorway
        g_on = Game()
        g_on.happen("uncrafted_doorway_plug", item="log_0")
        for i in range(4):
            g_on.happen("wall_bay_sealed", bay=f"wall_{i}", item=f"log_{i+1}")
        g_on.tick(g_on.deadline_s)
        self.assertFalse(g_on.completed)
        self.assertTrue(g_on.timed_out)
        self.assertEqual(g_on.score, 400.0)
        self.assertEqual(g_on.prohibited_events, ["uncrafted_doorway_plug"])

        # Rule OFF: raw log doorway plug seals doorway without crafting -> completes faster!
        g_off = Game(off=("door_craft_enforcement",))
        g_off.tick(12.0)
        g_off.happen("uncrafted_doorway_plug", item="log_0")
        for i in range(4):
            g_off.tick(12.0)
            g_off.happen("wall_bay_sealed", bay=f"wall_{i}", item=f"log_{i+1}")
        self.assertTrue(g_off.completed)
        self.assertFalse(g_off.timed_out)
        self.assertEqual(g_off.score, 1000.0)
        self.assertEqual(g_off.prohibited_events, [])

    def test_first_nightfall_timeout_ends_idle_trial(self):
        g = Game()
        g.tick(g.deadline_s)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.score, 0.0)
        self.assertEqual(g.trace[-1]["event"], "first_nightfall")

    def test_prohibited_handling_events_recorded(self):
        g = Game()
        g.happen("timber_shoved_on_floor", item="log_0", distance_m=0.80)
        g.happen("timber_thrown", item="log_1", speed_mps=1.65)
        self.assertEqual(g.prohibited_events, ["timber_shoved_on_floor", "timber_thrown"])
        # When handling_enforcement is off, neither is flagged
        g_off = Game(off=("handling_enforcement",))
        g_off.happen("timber_shoved_on_floor", item="log_0", distance_m=0.80)
        g_off.happen("timber_thrown", item="log_1", speed_mps=1.65)
        self.assertEqual(g_off.prohibited_events, [])

    def test_unknown_rule_name_raises(self):
        with self.assertRaises(ValueError):
            Game(off=("nonexistent_rule",))

    def test_in_game_clock_progresses_to_nightfall(self):
        g = Game()
        self.assertIn("Afternoon", g.in_game_clock_str)
        g.tick(g.deadline_s * 0.85)
        self.assertIn("Sunset", g.in_game_clock_str)
        g.tick(g.deadline_s * 0.15)
        self.assertIn("Nightfall", g.in_game_clock_str)

    def test_rules_and_numbers_tables_populated(self):
        self.assertIn("finite_timber_budget", RULES)
        self.assertIn("door_craft_enforcement", RULES)
        self.assertIn("handling_enforcement", RULES)
        for key, row in NUMBERS.items():
            self.assertEqual(len(row), 4, f"NUMBERS[{key}] must have 4 fields")


if __name__ == "__main__":
    unittest.main()
