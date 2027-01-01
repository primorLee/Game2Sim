"""Pure-Python unit tests for Portal: Weighted Cube & Aperture Chamberlock rules (env/rules.py)."""

import unittest

from env.rules import Game, NUMBERS, RULES


class TestPortalChamberRules(unittest.TestCase):
    def test_numbers_and_rules_metadata_complete(self):
        self.assertGreaterEqual(len(NUMBERS), 12)
        for key, tup in NUMBERS.items():
            self.assertEqual(len(tup), 4, f"NUMBERS[{key!r}] must be (in_game, here, unit, origin)")
            self.assertTrue(tup[2], f"NUMBERS[{key!r}] missing unit")
            self.assertTrue(tup[3], f"NUMBERS[{key!r}] missing origin")
        self.assertIn("hazard_bar_enforcement", RULES)
        self.assertIn("dual_button_and_lever_enforcement", RULES)
        self.assertIn("handling_enforcement", RULES)
        self.assertIn("test_time_limit", RULES)

    def test_unknown_rule_in_off_raises(self):
        with self.assertRaises(ValueError):
            Game(off=("nonexistent_rule",))

    def test_winning_sequence_reaches_full_score_and_clears_chamberlock(self):
        g = Game()
        g.tick(5.0)
        g.happen("button_1_pressed", cube="cube_a")
        self.assertEqual(g.source_score, 1.0)
        self.assertEqual(g.benchmark_score, 15.0)

        g.happen("security_gate_opened")
        self.assertEqual(g.source_score, 2.0)
        self.assertEqual(g.benchmark_score, 30.0)

        g.happen("release_lever_pulled")
        self.assertEqual(g.source_score, 3.0)
        self.assertEqual(g.benchmark_score, 50.0)

        g.happen("companion_cube_dropped")
        self.assertEqual(g.source_score, 4.0)
        self.assertEqual(g.benchmark_score, 65.0)
        self.assertFalse(g.chamberlock_unlocked)

        g.happen("button_2_pressed", cube="cube_b")
        self.assertTrue(g.chamberlock_unlocked)
        self.assertEqual(g.source_score, 5.0)
        self.assertEqual(g.benchmark_score, 85.0)

        g.happen("chamberlock_cleared")
        self.assertTrue(g.completed)
        self.assertTrue(g.over)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.source_score, 6.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertEqual(g.prohibited_events, [])

    def test_releasing_button_1_closes_gate_and_blocks_chamberlock(self):
        g = Game()
        g.happen("button_1_pressed", cube="cube_a")
        g.happen("security_gate_opened")
        g.happen("release_lever_pulled")
        g.happen("companion_cube_dropped")
        g.happen("button_1_released")
        g.happen("security_gate_closed")
        g.happen("button_2_pressed", cube="cube_b")
        self.assertFalse(g.can_unlock_chamberlock())
        self.assertFalse(g.chamberlock_unlocked)
        self.assertIn("single_cube_relay_attempt", g.prohibited_events)
        g.happen("chamberlock_cleared")
        self.assertFalse(g.completed)

    def test_shortcut_single_cube_relay_blocked_on_and_allowed_when_rule_off(self):
        # Rule ON: blocked and flagged as prohibited single_cube_relay_attempt
        g_on = Game()
        g_on.happen("button_1_pressed", cube="cube_a")
        g_on.happen("security_gate_opened")
        g_on.happen("button_1_released")
        g_on.happen("security_gate_closed")
        g_on.happen("button_2_pressed", cube="cube_a")
        self.assertFalse(g_on.can_unlock_chamberlock())
        self.assertIn("single_cube_relay_attempt", g_on.prohibited_events)
        self.assertEqual(g_on.source_score, 1.0)
        self.assertEqual(g_on.benchmark_score, 20.0)

        # Rule OFF: shortcut succeeds without lever or simultaneous press
        g_off = Game(off=("dual_button_and_lever_enforcement",))
        g_off.happen("button_1_pressed", cube="cube_a")
        g_off.happen("security_gate_opened")
        g_off.happen("button_1_released")
        g_off.happen("button_2_pressed", cube="cube_a")
        self.assertTrue(g_off.can_unlock_chamberlock())
        self.assertTrue(g_off.chamberlock_unlocked)
        g_off.happen("chamberlock_cleared")
        self.assertTrue(g_off.completed)
        self.assertEqual(g_off.prohibited_events, [])

    def test_same_cube_cannot_satisfy_both_buttons_when_enforcement_on(self):
        g = Game()
        g.happen("button_1_pressed", cube="cube_a")
        g.happen("release_lever_pulled")
        g.happen("companion_cube_dropped")
        g.happen("button_2_pressed", cube="cube_a")
        self.assertFalse(g.can_unlock_chamberlock())

    def test_lever_required_even_if_both_buttons_pressed(self):
        g = Game()
        g.happen("button_1_pressed", cube="cube_a")
        g.happen("button_2_pressed", cube="cube_b")
        self.assertFalse(g.can_unlock_chamberlock())
        self.assertIn("single_cube_relay_attempt", g.prohibited_events)

    def test_hazard_bar_strike_fails_with_penalty_and_passes_when_rule_off(self):
        g_on = Game()
        g_on.happen("button_1_pressed", cube="cube_a")
        g_on.happen("security_gate_opened")
        g_on.happen("hazard_bar_strike")
        self.assertTrue(g_on.over)
        self.assertFalse(g_on.completed)
        self.assertFalse(g_on.timed_out)
        self.assertTrue(g_on.hazard_struck)
        self.assertEqual(g_on.source_score, 2.0)
        self.assertEqual(g_on.benchmark_score, 5.0)  # 30 - 25 penalty

        g_off = Game(off=("hazard_bar_enforcement",))
        g_off.happen("button_1_pressed", cube="cube_a")
        g_off.happen("security_gate_opened")
        g_off.happen("hazard_bar_strike")
        self.assertFalse(g_off.over)
        self.assertFalse(g_off.hazard_struck)
        self.assertEqual(g_off.benchmark_score, 30.0)

    def test_handling_enforcement_disqualifies_thrown_cube_and_logs_shove(self):
        g = Game()
        g.happen("cube_thrown", cube="cube_a", speed_mps=1.8)
        self.assertIn("cube_thrown", g.prohibited_events)
        g.happen("button_1_pressed", cube="cube_a")
        self.assertFalse(g.button_1_pressed)
        self.assertEqual(g.trace[-1]["event"], "cube_throw_rejected")

        g.happen("cube_shoved_on_floor", cube="cube_b", slide_m=0.80)
        self.assertIn("cube_shoved_on_floor", g.prohibited_events)

    def test_arm_button_nudge_logged_as_prohibited(self):
        g = Game()
        g.happen("arm_button_nudge_attempt", button="button_1")
        self.assertIn("arm_button_nudge_attempt", g.prohibited_events)
        self.assertFalse(g.button_1_pressed)

    def test_timer_expires_and_can_be_switched_off(self):
        g = Game()
        self.assertEqual(g.clock_str, "1:20")
        g.tick(79.5)
        self.assertFalse(g.over)
        g.tick(0.5)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertEqual(g.trace[-1]["event"], "test_time_expired")

        g_off = Game(off=("test_time_limit",))
        g_off.tick(90.0)
        self.assertFalse(g_off.over)
        g_off.tick(70.0)
        self.assertTrue(g_off.over)
        self.assertTrue(g_off.timed_out)
        self.assertEqual(g_off.trace[-1]["event"], "safety_timeout")


if __name__ == "__main__":
    unittest.main()
