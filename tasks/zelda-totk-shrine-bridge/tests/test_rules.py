"""Unit tests for env/rules.py — one test per rule, plus rule-only plan simulations."""

import unittest

from env.rules import NUMBERS, RULES, Game


class Rules(unittest.TestCase):
    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game(off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["a rule that does not exist"])

    def test_numbers_have_four_fields(self):
        for name, entry in NUMBERS.items():
            self.assertEqual(len(entry), 4, name)
            self.assertTrue(entry[2], name)
            self.assertTrue(entry[3], name)

    def test_counterweights_placed_and_removed(self):
        g = Game()
        g.happen("counterweight_placed", block="cw_0")
        self.assertEqual(g.score, 1.0)
        self.assertEqual(g.benchmark_score, 10.0)
        # Duplicate event does not double-score
        g.happen("counterweight_placed", block="cw_0")
        self.assertEqual(g.score, 1.0)
        g.happen("counterweight_placed", block="cw_1")
        self.assertEqual(g.score, 2.0)
        self.assertEqual(g.benchmark_score, 20.0)
        g.happen("counterweight_removed", block="cw_0")
        self.assertEqual(g.score, 1.0)
        self.assertEqual(g.benchmark_score, 10.0)

    def test_bridge_locked_and_unlocked(self):
        g = Game()
        g.happen("bridge_locked", travel_m=0.16)
        self.assertEqual(g.score, 1.0)
        self.assertEqual(g.benchmark_score, 15.0)
        g.happen("bridge_unlocked")
        self.assertEqual(g.score, 0.0)
        self.assertEqual(g.benchmark_score, 0.0)

    def test_orbs_socketed_and_pedestal_switch_requires_all_three(self):
        g = Game()
        g.happen("orb_socketed", orb="orb_0", socket="socket_0")
        g.happen("orb_socketed", orb="orb_1", socket="socket_1")
        # Pressing switch with only 2 orbs does NOT activate shrine gate
        g.happen("pedestal_switch_pressed", travel_m=0.045)
        self.assertFalse(g.completed)
        self.assertFalse(g.over)
        # Unsocketing decrements score
        g.happen("orb_unsocketed", orb="orb_1")
        self.assertEqual(g.score, 1.0)
        # Resocketing all 3 then pressing switch completes the level
        g.happen("orb_socketed", orb="orb_1", socket="socket_1")
        g.happen("orb_socketed", orb="orb_2", socket="socket_2")
        g.happen("pedestal_switch_pressed", travel_m=0.045)
        self.assertTrue(g.completed)
        self.assertTrue(g.over)
        self.assertEqual(g.events[-1]["event"], "shrine_gate_activated")

    def test_full_winning_sequence_scores_7_and_100(self):
        g = Game()
        g.happen("counterweight_placed", block="cw_0")
        g.happen("counterweight_placed", block="cw_1")
        g.happen("bridge_locked", travel_m=0.16)
        g.happen("orb_socketed", orb="orb_0", socket="socket_0")
        g.happen("orb_socketed", orb="orb_1", socket="socket_1")
        g.happen("orb_socketed", orb="orb_2", socket="socket_2")
        g.happen("pedestal_switch_pressed", travel_m=0.045)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.score, 7.0)
        self.assertEqual(g.benchmark_score, 100.0)

    def test_bridge_tipping_ends_trial_unless_switched_off(self):
        g = Game()
        g.happen("bridge_tipped", angle_deg=21.5)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertEqual(g.events[-1]["event"], "bridge_tipped")

        g_off = Game(off=["bridge_tipping"])
        g_off.happen("bridge_tipped", angle_deg=21.5)
        self.assertFalse(g_off.over)
        # Losing plan with bridge_tipping off completes after 3 orbs + switch
        for idx in range(3):
            g_off.happen("orb_socketed", orb=f"orb_{idx}", socket=f"socket_{idx}")
        g_off.happen("pedestal_switch_pressed", travel_m=0.045)
        self.assertTrue(g_off.completed)

    def test_orb_fell_in_chasm_ends_trial_unless_switched_off(self):
        g = Game()
        g.happen("orb_fell_in_chasm", orb="orb_0", z=-0.6)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertEqual(g.events[-1]["event"], "orb_fell_in_chasm")

        g_off = Game(off=["chasm_orb_loss"])
        g_off.happen("orb_fell_in_chasm", orb="orb_0", z=-0.6)
        self.assertFalse(g_off.over)

    def test_orb_thrown_prohibited_unless_enforcement_off(self):
        g = Game()
        g.happen("orb_thrown", orb="orb_0", speed_mps=2.4)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertEqual(g.events[-1]["event"], "orb_thrown")

        g_off = Game(off=["throw_and_parapet_enforcement"])
        g_off.happen("orb_thrown", orb="orb_0", speed_mps=2.4)
        self.assertFalse(g_off.over)
        self.assertEqual(g_off.events[-1]["event"], "orb_throw_unrestricted")

    def test_deadline_times_out_unless_switched_off(self):
        g = Game()
        limit = g.number["time_limit_s"]
        g.tick(limit - 1.0)
        self.assertFalse(g.over)
        g.tick(1.5)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertEqual(g.events[-1]["event"], "time_limit_expired")

        g_off = Game(off=["deadline"])
        g_off.tick(limit + 50.0)
        self.assertFalse(g_off.over)
        self.assertFalse(g_off.timed_out)


if __name__ == "__main__":
    unittest.main()
