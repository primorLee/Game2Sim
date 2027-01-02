"""Pure-stdlib unit tests for Baba Is You: Physical Rule-Block Chamber rules (`env/rules.py`)."""

from __future__ import annotations

import unittest

from env.rules import Game, NUMBERS, RULES


class TestBabaChamberRules(unittest.TestCase):
    def test_initial_state_wall_is_stop_active(self):
        g = Game()
        self.assertTrue(g.wall_is_stop)
        self.assertFalse(g.wall_stop_ever_broken)
        self.assertEqual(g.slot_wall_block, "block_stop")
        self.assertFalse(g.barrier_wall_open)
        self.assertFalse(g.door_is_open)
        self.assertFalse(g.vault_door_open)
        self.assertFalse(g.flag_is_win)
        self.assertFalse(g.flag_victory_reached)
        self.assertEqual(g.source_score, 0.0)
        self.assertEqual(g.benchmark_score, 0.0)
        self.assertFalse(g.over)
        self.assertFalse(g.can_win_on_flag())

    def test_unknown_rule_off_raises(self):
        with self.assertRaises(ValueError):
            Game(off=("nonexistent_rule",))
        self.assertEqual(
            set(RULES),
            {
                "skull_defeat_enforcement",
                "rule_logic_enforcement",
                "handling_enforcement",
                "chamber_time_limit",
            },
        )
        self.assertGreaterEqual(len(NUMBERS), 12)

    def test_full_winning_rule_sequence_reaches_6_of_6_and_100_pts(self):
        g = Game()
        g.happen("slot_wall_released", block="block_stop")
        self.assertFalse(g.wall_is_stop)
        self.assertTrue(g.wall_stop_ever_broken)
        self.assertEqual(g.source_score, 1.0)
        self.assertEqual(g.benchmark_score, 15.0)

        g.happen("barrier_wall_opened")
        self.assertTrue(g.barrier_wall_open)
        self.assertEqual(g.source_score, 2.0)
        self.assertEqual(g.benchmark_score, 30.0)

        g.happen("slot_door_pressed", block="block_open")
        self.assertTrue(g.door_is_open)
        self.assertEqual(g.source_score, 3.0)
        self.assertEqual(g.benchmark_score, 45.0)

        g.happen("vault_door_opened")
        self.assertTrue(g.vault_door_open)
        self.assertEqual(g.source_score, 4.0)
        self.assertEqual(g.benchmark_score, 60.0)

        g.happen("slot_flag_pressed", block="block_win")
        self.assertTrue(g.flag_is_win)
        self.assertTrue(g.can_win_on_flag())
        self.assertEqual(g.source_score, 5.0)
        self.assertEqual(g.benchmark_score, 80.0)

        g.happen("baba_placed_on_flag", baba_z_m=0.05)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.over)
        self.assertEqual(g.source_score, 6.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertEqual(g.trace[-1]["event"], "flag_victory_reached")

    def test_wrong_word_blocks_rejected_by_slots(self):
        g = Game()
        # Placing STOP or WIN into DOOR IS [slot] does not activate DOOR IS OPEN
        g.happen("slot_door_pressed", block="block_stop")
        self.assertFalse(g.door_is_open)
        self.assertEqual(g.trace[-1]["event"], "slot_door_wrong_block")

        # Placing OPEN into FLAG IS [slot] does not activate FLAG IS WIN
        g.happen("slot_flag_pressed", block="block_open")
        self.assertFalse(g.flag_is_win)
        self.assertEqual(g.trace[-1]["event"], "slot_flag_wrong_block")

        # Placing OPEN into WALL IS [slot] after breaking does not restore WALL IS STOP
        g.happen("slot_wall_released", block="block_stop")
        g.happen("slot_wall_pressed", block="block_open")
        self.assertFalse(g.wall_is_stop)
        self.assertEqual(g.trace[-1]["event"], "slot_wall_wrong_block")

    def test_reversible_wall_stop_and_door_open_rules(self):
        g = Game()
        g.happen("slot_wall_released", block="block_stop")
        g.happen("barrier_wall_opened")
        self.assertEqual(g.source_score, 2.0)

        # Returning STOP onto Slot 1 restores WALL IS STOP and closes barrier
        g.happen("slot_wall_pressed", block="block_stop")
        g.happen("barrier_wall_closed")
        self.assertTrue(g.wall_is_stop)
        self.assertFalse(g.barrier_wall_open)
        self.assertEqual(g.source_score, 0.0)

        # Activating then releasing DOOR IS OPEN drops vault milestones back
        g.happen("slot_door_pressed", block="block_open")
        g.happen("vault_door_opened")
        self.assertEqual(g.source_score, 2.0)
        g.happen("slot_door_released", block="block_open")
        g.happen("vault_door_closed")
        self.assertFalse(g.door_is_open)
        self.assertFalse(g.vault_door_open)
        self.assertEqual(g.source_score, 0.0)

    def test_unpowered_flag_shortcut_blocked_when_enforced_and_allowed_when_off(self):
        g_on = Game()
        g_on.happen("baba_placed_on_flag", baba_z_m=0.05)
        self.assertFalse(g_on.completed)
        self.assertFalse(g_on.over)
        self.assertIn("unpowered_flag_delivery_attempt", g_on.prohibited_events)
        self.assertEqual(g_on.trace[-1]["event"], "unpowered_flag_delivery_attempt")

        # Even if FLAG IS WIN is set, restoring WALL IS STOP blocks victory
        g_on.happen("slot_wall_released", block="block_stop")
        g_on.happen("slot_flag_pressed", block="block_win")
        g_on.happen("slot_wall_pressed", block="block_stop")
        self.assertFalse(g_on.can_win_on_flag())

        g_off = Game(off=("rule_logic_enforcement",))
        self.assertTrue(g_off.can_win_on_flag())
        g_off.happen("baba_placed_on_flag", baba_z_m=0.05)
        self.assertTrue(g_off.completed)
        self.assertTrue(g_off.over)
        self.assertEqual(g_off.prohibited_events, [])

    def test_skull_defeat_enforcement_on_vs_off(self):
        g_on = Game()
        g_on.happen("slot_wall_released", block="block_stop")
        g_on.happen("barrier_wall_opened")
        g_on.happen("slot_door_pressed", block="block_open")
        self.assertEqual(g_on.benchmark_score, 45.0)
        g_on.happen("skull_defeat_contact", robot_xy=[1.2, 0.0])
        self.assertTrue(g_on.over)
        self.assertFalse(g_on.completed)
        self.assertFalse(g_on.timed_out)
        self.assertTrue(g_on.skull_struck)
        self.assertEqual(g_on.benchmark_score, 20.0)  # 45 - 25 penalty
        self.assertEqual(g_on.trace[-1]["event"], "skull_defeat_contact")

        g_off = Game(off=("skull_defeat_enforcement",))
        g_off.happen("skull_defeat_contact", robot_xy=[1.2, 0.0])
        self.assertFalse(g_off.over)
        self.assertFalse(g_off.skull_struck)
        self.assertEqual(g_off.skull_penalty, 0.0)

    def test_handling_enforcement_blocks_thrown_words_and_records_exploits(self):
        g = Game()
        g.happen("arm_slot_nudge_attempt", slot="slot_door")
        self.assertIn("arm_slot_nudge_attempt", g.prohibited_events)

        g.happen("block_shoved_on_floor", block="block_open", slide_m=0.80)
        self.assertIn("block_shoved_on_floor", g.prohibited_events)

        g.happen("block_thrown", block="block_win", speed_mps=1.50)
        self.assertIn("block_thrown", g.prohibited_events)
        g.happen("slot_flag_pressed", block="block_win")
        self.assertFalse(g.flag_is_win)
        self.assertEqual(g.trace[-1]["event"], "block_throw_rejected")

        # When handling_enforcement is OFF, thrown/nudge events are ignored
        g_off = Game(off=("handling_enforcement",))
        g_off.happen("block_thrown", block="block_win", speed_mps=1.80)
        g_off.happen("slot_flag_pressed", block="block_win")
        self.assertTrue(g_off.flag_is_win)
        self.assertEqual(g_off.prohibited_events, [])

    def test_chamber_time_limit_and_safety_timeout(self):
        g = Game()
        g.tick(g.chamber_time_limit_s - 0.5)
        self.assertFalse(g.over)
        g.tick(0.5)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertEqual(g.trace[-1]["event"], "chamber_time_expired")

        g_off = Game(off=("chamber_time_limit",))
        g_off.tick(g_off.chamber_time_limit_s + 5.0)
        self.assertFalse(g_off.over)
        g_off.tick(g_off.safety_timeout_s)
        self.assertTrue(g_off.over)
        self.assertTrue(g_off.timed_out)
        self.assertEqual(g_off.trace[-1]["event"], "safety_timeout")


if __name__ == "__main__":
    unittest.main()
