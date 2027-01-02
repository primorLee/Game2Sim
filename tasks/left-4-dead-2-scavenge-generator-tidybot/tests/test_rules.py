"""Unit tests for env/rules.py — pure Python, no simulator required."""

import unittest

from env.rules import NUMBERS, RULES, Game


class TestRules(unittest.TestCase):
    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            g = Game(off=[rule])
            self.assertIn(rule, g.off)

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["nonexistent_rule"])

    def test_time_scaling_and_numbers(self):
        self.assertAlmostEqual(NUMBERS["time_scale"][1], 1.75)
        self.assertAlmostEqual(NUMBERS["initial_clock_s"][1], 90.0 * 1.75)
        self.assertAlmostEqual(NUMBERS["bonus_per_can_s"][1], 20.0 * 1.75)
        self.assertAlmostEqual(NUMBERS["pour_duration_s"][1], 2.0 * 1.75)
        self.assertEqual(NUMBERS["can_quota"][1], 5)

    def test_can_poured_scores_adds_capped_bonus_and_deduplicates(self):
        g = Game()
        g.tick(50.0)
        self.assertAlmostEqual(g.clock_s, 107.5)
        g.happen("can_poured", can="can_0")
        self.assertEqual(g.cans_poured, 1)
        self.assertEqual(g.score, 1.0)
        self.assertAlmostEqual(g.clock_s, 142.5)
        self.assertAlmostEqual(g.benchmark_score, 16.0)
        # Pouring the same can twice does not double-count
        g.happen("can_poured", can="can_0")
        self.assertEqual(g.cans_poured, 1)
        self.assertEqual(g.score, 1.0)
        # Bonus time is capped at initial_clock_s
        g.happen("can_poured", can="can_1")
        self.assertAlmostEqual(g.clock_s, g.number["initial_clock_s"])

    def test_premature_lever_pull_blocked_until_quota_met(self):
        g = Game()
        for i in range(4):
            g.happen("can_poured", can=f"can_{i}")
        g.happen("lever_pulled", angle_rad=0.85)
        self.assertFalse(g.completed)
        self.assertFalse(g.over)
        self.assertEqual(g.score, 4.0)
        self.assertIn("premature_ignition", [e["event"] for e in g.events])

        # Pour 5th can and pull again -> completes!
        g.happen("can_poured", can="can_4")
        g.happen("lever_pulled", angle_rad=0.90)
        self.assertTrue(g.completed)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 6.0)
        self.assertAlmostEqual(g.benchmark_score, 100.0)
        self.assertIn("generator_started", [e["event"] for e in g.events])

    def test_pour_and_lock_enforcement_off_allows_shortcut_completion(self):
        g = Game(off=["pour_and_lock_enforcement"])
        g.happen("can_apron_delivered", can="can_0")
        self.assertEqual(g.cans_poured, 1)
        g.happen("lever_pulled", angle_rad=0.85)
        self.assertTrue(g.completed)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 2.0)

    def test_can_apron_delivered_ignored_when_enforced(self):
        g = Game()
        g.happen("can_apron_delivered", can="can_0")
        self.assertEqual(g.cans_poured, 0)
        self.assertEqual(g.score, 0.0)

    def test_infected_alert_warning_chase_and_four_strikes_incapacitate(self):
        g = Game()
        g.happen("infected_alert", reason="sight")
        self.assertEqual(g.infected_state, "alert")
        g.tick(0.50)
        self.assertEqual(g.infected_state, "alert")
        g.tick(0.40)
        self.assertEqual(g.infected_state, "chase")
        self.assertIn("infected_chase_started", [e["event"] for e in g.events])

        for i in range(1, 4):
            g.happen("infected_strike", can_dropped="can_0")
            self.assertEqual(g.health, 100 - 25 * i)
            self.assertFalse(g.over)
        g.happen("infected_strike", can_dropped="")
        self.assertEqual(g.health, 0)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertIn("incapacitated", [e["event"] for e in g.events])

    def test_infected_patrol_resumes_after_chase_forget(self):
        g = Game()
        g.happen("infected_alert", reason="hearing")
        g.tick(1.0)
        self.assertEqual(g.infected_state, "chase")
        g.happen("infected_patrol_resumed")
        self.assertEqual(g.infected_state, "patrol")

    def test_infected_awareness_off_ignores_alerts_and_strikes(self):
        g = Game(off=["infected_awareness"])
        g.happen("infected_alert", reason="sight")
        g.tick(2.0)
        g.happen("infected_strike", can_dropped="can_0")
        self.assertEqual(g.infected_state, "patrol")
        self.assertEqual(g.health, 100)
        self.assertEqual(g.strikes, 0)
        self.assertFalse(g.over)

    def test_scavenge_clock_expiry_ends_level_as_timeout(self):
        g = Game()
        g.tick(g.number["initial_clock_s"])
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.score, 0.0)
        self.assertIn("scavenge_clock_expired", [e["event"] for e in g.events])

    def test_scavenge_clock_off_uses_safety_limit(self):
        g = Game(off=["scavenge_clock"])
        g.tick(200.0)
        self.assertFalse(g.over)
        g.tick(200.0)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertIn("safety_timeout", [e["event"] for e in g.events])

    def test_prohibited_events_and_action_kinds_recorded(self):
        g = Game()
        g.happen("drive_arrived", destination="can_0_bay")
        g.happen("can_picked_up", can="can_0")
        g.happen("pour_started", can="can_0")
        g.happen("can_thrown", can="can_1", speed_mps=1.8)
        g.happen("patrol_barricaded", prop="crate_0")
        names = [e["event"] for e in g.events]
        for expected in ("drive_arrived", "can_picked_up", "pour_started", "can_thrown", "patrol_barricaded"):
            self.assertIn(expected, names)
        # Benchmark score decreases with strikes and clamps cleanly at 0
        g.happen("can_poured", can="can_0")
        g.happen("infected_strike", can_dropped="")
        self.assertAlmostEqual(g.benchmark_score, 14.0)


if __name__ == "__main__":
    unittest.main()
