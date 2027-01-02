"""Pure-stdlib unit tests for ARK: Survival Ascended beach shelter rules state machine."""

from __future__ import annotations

import unittest

from env.rules import Game, NUMBERS, RULES


class TestRules(unittest.TestCase):
    def test_numbers_and_rules_catalog_complete(self):
        for key in (
            "wall_beams_total",
            "door_panels_total",
            "wall_beam_seated_xp",
            "door_panel_seated_xp",
            "campfire_ignited_xp",
            "shelter_secured_bonus_xp",
            "max_source_score_xp",
            "dusk_time_limit_s",
            "latch_lock_angle_rad",
            "campfire_strike_dist_m",
            "dinosaur_aggro_radius_m",
            "dinosaur_attack_radius_m",
        ):
            self.assertIn(key, NUMBERS)
            self.assertEqual(len(NUMBERS[key]), 4)
        for rule in (
            "dinosaur_aggro_enforcement",
            "shelter_latch_enforcement",
            "handling_enforcement",
            "dusk_time_limit",
        ):
            self.assertIn(rule, RULES)

    def test_unknown_rule_raises(self):
        with self.assertRaises(ValueError):
            Game(off=("nonexistent_rule",))

    def test_winning_sequence_reaches_800_xp_and_100_benchmark(self):
        g = Game()
        for i in range(4):
            g.happen("panel_seated", slot=f"wall_slot_{i}", material=f"beam_{i}", kind="wall_beam")
        self.assertEqual(g.score, 400.0)
        self.assertFalse(g.completed)
        g.happen("campfire_ignited", slide_m=0.24)
        self.assertTrue(g.campfire_ignited)
        self.assertEqual(g.score, 500.0)
        self.assertFalse(g.completed)
        g.happen("panel_seated", slot="door_slot", material="door_panel_0", kind="door_panel")
        self.assertEqual(g.score, 650.0)
        self.assertTrue(g.all_panels_seated)
        self.assertFalse(g.completed)
        g.happen("shelter_latch_thrown", angle_rad=1.05)
        self.assertTrue(g.shelter_latched)
        self.assertEqual(g.score, 800.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.over)
        self.assertEqual(g.trace[-1]["event"], "shelter_secured")

    def test_unignited_campfire_blocks_completion_even_if_latched(self):
        g = Game()
        for i in range(4):
            g.happen("panel_seated", slot=f"wall_slot_{i}", material=f"beam_{i}", kind="wall_beam")
        g.happen("panel_seated", slot="door_slot", material="door_panel_0", kind="door_panel")
        g.happen("shelter_latch_thrown", angle_rad=1.05)
        self.assertFalse(g.completed)
        self.assertEqual(g.score, 550.0)
        g.happen("campfire_ignited", slide_m=0.23)
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 800.0)

    def test_duplicate_slot_or_material_seating_is_ignored(self):
        g = Game()
        g.happen("panel_seated", slot="wall_slot_0", material="beam_0", kind="wall_beam")
        g.happen("panel_seated", slot="wall_slot_0", material="beam_1", kind="wall_beam")
        g.happen("panel_seated", slot="wall_slot_1", material="beam_0", kind="wall_beam")
        self.assertEqual(g.score, 100.0)
        self.assertEqual(len(g.seated_slots), 1)

    def test_latch_thrown_before_final_panel_completes_when_last_panel_seats(self):
        g = Game()
        g.happen("shelter_latch_thrown", angle_rad=0.95)
        g.happen("campfire_ignited", slide_m=0.22)
        self.assertTrue(g.shelter_latched)
        self.assertTrue(g.campfire_ignited)
        self.assertFalse(g.completed)
        for i in range(4):
            g.happen("panel_seated", slot=f"wall_slot_{i}", material=f"beam_{i}", kind="wall_beam")
        g.happen("panel_seated", slot="door_slot", material="door_panel_0", kind="door_panel")
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 800.0)

    def test_dinosaur_attack_ends_trial_when_enforced(self):
        g = Game()
        g.happen("dinosaur_aggro", distance_m=2.6)
        self.assertTrue(g.dinosaur_aggroed)
        g.happen("dinosaur_attack", distance_m=0.72)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.score, 0.0)
        self.assertEqual(g.trace[-1]["event"], "dinosaur_attack")

    def test_dinosaur_aggro_rule_off_ignores_aggro_and_attack(self):
        g = Game(off=("dinosaur_aggro_enforcement",))
        g.happen("dinosaur_aggro", distance_m=1.4)
        g.happen("dinosaur_attack", distance_m=0.5)
        self.assertFalse(g.dinosaur_aggroed)
        self.assertFalse(g.over)
        g.happen("panel_seated", slot="wall_slot_0", material="beam_0", kind="wall_beam")
        self.assertEqual(g.score, 100.0)

    def test_shelter_left_unlatched_logs_prohibited_event_once(self):
        g = Game()
        for i in range(4):
            g.happen("panel_seated", slot=f"wall_slot_{i}", material=f"beam_{i}", kind="wall_beam")
        g.happen("campfire_ignited", slide_m=0.23)
        g.happen("panel_seated", slot="door_slot", material="door_panel_0", kind="door_panel")
        g.happen("shelter_left_unlatched")
        g.happen("shelter_left_unlatched")
        self.assertFalse(g.completed)
        self.assertEqual(g.score, 650.0)
        self.assertEqual(g.prohibited_events, ["shelter_left_unlatched"])

    def test_shelter_latch_enforcement_off_completes_on_fifth_panel(self):
        g = Game(off=("shelter_latch_enforcement",))
        for i in range(4):
            g.happen("panel_seated", slot=f"wall_slot_{i}", material=f"beam_{i}", kind="wall_beam")
        g.happen("campfire_ignited", slide_m=0.23)
        g.happen("panel_seated", slot="door_slot", material="door_panel_0", kind="door_panel")
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 800.0)
        self.assertEqual(g.prohibited_events, [])

    def test_thrown_material_is_disqualified_when_handling_enforced(self):
        g = Game()
        g.happen("material_thrown", material="beam_0", speed_mps=2.2)
        self.assertIn("material_thrown", g.prohibited_events)
        g.happen("panel_seated", slot="wall_slot_0", material="beam_0", kind="wall_beam")
        self.assertEqual(g.score, 0.0)
        self.assertEqual(g.trace[-1]["event"], "material_throw_rejected")

    def test_shoved_material_logs_prohibited_event_when_handling_enforced(self):
        g = Game()
        g.happen("material_shoved_on_floor", material="beam_1", distance_m=0.80)
        self.assertEqual(g.prohibited_events, ["material_shoved_on_floor"])

    def test_handling_enforcement_off_ignores_throw_and_shove(self):
        g = Game(off=("handling_enforcement",))
        g.happen("material_shoved_on_floor", material="beam_0", distance_m=0.90)
        g.happen("material_thrown", material="beam_0", speed_mps=2.5)
        self.assertEqual(g.prohibited_events, [])
        g.happen("panel_seated", slot="wall_slot_0", material="beam_0", kind="wall_beam")
        self.assertEqual(g.score, 100.0)

    def test_dusk_time_limit_expires_trial(self):
        g = Game()
        g.tick(g.dusk_time_limit_s - 0.5)
        self.assertFalse(g.over)
        g.tick(0.5)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertEqual(g.trace[-1]["event"], "nightfall_timeout")

    def test_dusk_time_limit_off_falls_back_to_safety_timeout(self):
        g = Game(off=("dusk_time_limit",))
        g.tick(g.dusk_time_limit_s + 5.0)
        self.assertFalse(g.over)
        g.tick(g.safety_timeout_s)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.trace[-1]["event"], "safety_timeout")

    def test_events_after_game_over_are_ignored(self):
        g = Game()
        g.happen("dinosaur_attack", distance_m=0.5)
        n = len(g.trace)
        g.happen("panel_seated", slot="wall_slot_0", material="beam_0", kind="wall_beam")
        g.happen("shelter_latch_thrown", angle_rad=1.0)
        g.tick(10.0)
        self.assertEqual(len(g.trace), n)
        self.assertEqual(g.score, 0.0)

    def test_clock_str_format(self):
        g = Game()
        self.assertEqual(g.clock_str, "Day 1 17:30")
        g.tick(90.0)
        self.assertEqual(g.clock_str, "Day 1 19:00")


if __name__ == "__main__":
    unittest.main()
