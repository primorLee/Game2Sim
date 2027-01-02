"""Unit tests for env/rules.py — one test per rule row, pure Python stdlib."""

from __future__ import annotations

import unittest

from env.rules import DOOR_NAMES, NUMBERS, RULES, SUPPLY_NAMES, Game


class TestRules(unittest.TestCase):
    def test_supply_packed_awards_25_points_and_tracks_count(self):
        g = Game()
        g.happen("supply_packed", supply="food_1", category="food")
        self.assertEqual(g.score, 25.0)
        self.assertEqual(g.packed_supplies, {"food_1"})
        self.assertFalse(g.completed)

    def test_duplicate_supply_packed_ignored(self):
        g = Game()
        g.happen("supply_packed", supply="food_1", category="food")
        g.happen("supply_packed", supply="food_1", category="food")
        self.assertEqual(g.score, 25.0)

    def test_cottage_door_opened_tracked_once_per_door(self):
        g = Game()
        g.happen("cottage_door_opened", door="door_1", angle_rad=1.20)
        g.happen("cottage_door_opened", door="door_1", angle_rad=1.35)
        self.assertEqual(g.opened_doors, {"door_1"})
        ev_names = [e["event"] for e in g.trace]
        self.assertEqual(ev_names.count("cottage_door_opened"), 1)

    def test_all_four_supplies_packed_completes_with_stealth_bonus(self):
        g = Game()
        for d in DOOR_NAMES:
            g.happen("cottage_door_opened", door=d, angle_rad=1.30)
        for s in SUPPLY_NAMES:
            g.tick(18.0)
            g.happen("supply_packed", supply=s)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 120.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertEqual(g.trace[-1]["event"], "extraction_complete")

    def test_infected_detection_escalates_and_overruns_after_two_strikes(self):
        g = Game()
        g.happen("infected_spotted", trigger="vision")
        self.assertEqual(g.infected_state, "alert")
        self.assertEqual(g.detections, 1)
        g.tick(float(g.number["alert_warning_s"]))
        self.assertEqual(g.infected_state, "chase")
        g.happen("infected_strike", dist_m=0.80)
        self.assertEqual(g.health, 50)
        self.assertFalse(g.over)
        g.happen("infected_strike", dist_m=0.75)
        self.assertEqual(g.health, 0)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.trace[-1]["event"], "survivor_overrun")

    def test_infected_detection_rule_off_ignores_spotting_and_strikes(self):
        g = Game(off=("infected_detection_rule",))
        g.happen("infected_spotted", trigger="vision")
        g.tick(1.0)
        g.happen("infected_strike", dist_m=0.50)
        g.happen("infected_strike", dist_m=0.50)
        self.assertEqual(g.infected_state, "patrol")
        self.assertEqual(g.health, 100)
        self.assertFalse(g.over)
        for s in SUPPLY_NAMES:
            g.happen("supply_packed", supply=s)
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 120.0)

    def test_unpacked_stash_drop_blocked_when_enforced_and_completes_when_off(self):
        g_on = Game()
        for s in SUPPLY_NAMES:
            g_on.tick(15.0)
            g_on.happen("unpacked_stash_drop", supply=s, dist_to_crate_m=1.40)
        self.assertFalse(g_on.completed)
        self.assertEqual(g_on.score, 0.0)
        self.assertEqual(g_on.prohibited_events.count("unpacked_stash_drop"), 4)

        g_off = Game(off=("stash_packing_enforcement",))
        for s in SUPPLY_NAMES:
            g_off.tick(15.0)
            g_off.happen("unpacked_stash_drop", supply=s, dist_to_crate_m=1.40)
        self.assertTrue(g_off.completed)
        self.assertEqual(g_off.score, 120.0)
        self.assertEqual(g_off.prohibited_events, [])

    def test_handling_enforcement_records_throw_and_floor_shove(self):
        g = Game()
        g.happen("supply_thrown", supply="food_1", speed_mps=1.70)
        g.happen("supply_shoved_on_floor", supply="tool_1", distance_m=0.82)
        self.assertEqual(g.prohibited_events, ["supply_thrown", "supply_shoved_on_floor"])

    def test_extraction_window_clock_expires_with_timeout(self):
        g = Game()
        g.happen("supply_packed", supply="food_1")
        g.tick(g.extraction_window_s)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.trace[-1]["event"], "extraction_window_expired")

    def test_safety_timeout_fires_when_extraction_clock_off(self):
        g = Game(off=("extraction_window_clock",))
        g.tick(g.safety_timeout_s)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.trace[-1]["event"], "safety_timeout")

    def test_dusk_clock_maps_1940_to_2000(self):
        g = Game()
        self.assertEqual(g.in_game_clock_str, "Dusk 19:40")
        g.tick(g.extraction_window_s * 0.5)
        self.assertEqual(g.in_game_clock_str, "Dusk 19:50")
        g.tick(g.extraction_window_s * 0.5)
        self.assertEqual(g.in_game_clock_str, "Dusk 20:00")

    def test_unknown_rule_raises_and_tables_complete(self):
        with self.assertRaises(ValueError):
            Game(off=("does_not_exist",))
        for k in ("infected_detection_rule", "stash_packing_enforcement", "handling_enforcement", "extraction_window_clock"):
            self.assertIn(k, RULES)
        for k, row in NUMBERS.items():
            self.assertEqual(len(row), 4, f"NUMBERS[{k}] must have 4 fields")

    def test_infected_chase_resumes_patrol_when_lost(self):
        g = Game()
        g.happen("infected_spotted", trigger="proximity")
        g.tick(float(g.number["alert_warning_s"]))
        self.assertEqual(g.infected_state, "chase")
        g.happen("infected_patrol_resumed")
        self.assertEqual(g.infected_state, "patrol")
        self.assertEqual(g.alert_elapsed, 0.0)

    def test_handling_enforcement_off_suppresses_throw_and_shove_flags(self):
        g = Game(off=("handling_enforcement",))
        g.happen("supply_thrown", supply="food_1", speed_mps=1.9)
        g.happen("supply_shoved_on_floor", supply="tool_1", distance_m=0.9)
        self.assertEqual(g.prohibited_events, [])
        self.assertEqual(g.trace, [])

    def test_post_game_over_events_and_ticks_are_ignored(self):
        g = Game()
        for s in SUPPLY_NAMES:
            g.happen("supply_packed", supply=s)
        self.assertTrue(g.over)
        n_trace = len(g.trace)
        t_end = g.seconds
        g.tick(25.0)
        g.happen("infected_spotted", trigger="vision")
        g.happen("infected_strike", dist_m=0.5)
        self.assertEqual(g.seconds, t_end)
        self.assertEqual(len(g.trace), n_trace)
        self.assertEqual(g.health, 100)
        self.assertTrue(g.completed)


if __name__ == "__main__":
    unittest.main()
