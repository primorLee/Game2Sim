"""Pure-Python unit tests for Deep Rock Galactic Point Extraction rules (env/rules.py).

No simulator imports; runs cleanly under Python 3.9+ with `-S`.
"""

from __future__ import annotations

import unittest

from env.rules import NUMBERS, RULES, Game


class TestRules(unittest.TestCase):
    def test_every_rule_can_be_switched_off(self) -> None:
        for rule in RULES:
            g = Game(off=[rule])
            self.assertFalse(g.rule_on(rule))

    def test_unknown_rule_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            Game(off=["nonexistent_rule"])

    def test_unknown_event_is_refused(self) -> None:
        g = Game()
        with self.assertRaises(ValueError):
            g.happen("bogus_event")

    def test_numbers_metadata_and_25_percent_carry_penalty(self) -> None:
        for key, spec in NUMBERS.items():
            self.assertEqual(len(spec), 5, f"NUMBERS[{key!r}] must have 5 fields")
            self.assertIn(spec[3], ("source", "measured", "own choice"))
        unloaded = NUMBERS["unloaded_speed_mps"][1]
        penalty = NUMBERS["carry_speed_penalty_frac"][1]
        loaded = NUMBERS["loaded_speed_mps"][1]
        self.assertAlmostEqual(penalty, 0.25, places=6)
        self.assertAlmostEqual(loaded, unloaded * (1.0 - penalty), places=6)
        self.assertEqual(NUMBERS["aquarqs_required"][1], 5)
        self.assertEqual(NUMBERS["aquarq_xp"][1], 25.0)

    def test_extract_deposit_and_launch_wins_mission(self) -> None:
        g = Game()
        for i in range(5):
            aq = f"aquarq_{i}"
            g.happen("aquarq_extracted", aquarq=aq)
            g.happen("aquarq_deposited", aquarq=aq, chute=f"chute_{i}")
            self.assertEqual(g.score, 25.0 * (i + 1))
            self.assertAlmostEqual(g.benchmark_score, 18.0 * (i + 1), places=2)
            self.assertFalse(g.over)
        self.assertTrue(g.launch_armed)
        self.assertEqual(g.score, 125.0)
        self.assertEqual(g.benchmark_score, 90.0)

        g.happen("launch_button_pressed", depth_m=0.030)
        self.assertTrue(g.over)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.minehead_launched)
        self.assertEqual(g.score, 125.0)
        self.assertEqual(g.benchmark_score, 100.0)
        self.assertEqual(g.end_reason, "minehead_launched")

    def test_duplicate_extraction_and_deposit_do_not_double_score(self) -> None:
        g = Game()
        g.happen("aquarq_extracted", aquarq="aquarq_0")
        g.happen("aquarq_extracted", aquarq="aquarq_0")
        g.happen("aquarq_deposited", aquarq="aquarq_0", chute="chute_0")
        g.happen("aquarq_deposited", aquarq="aquarq_0", chute="chute_0")
        self.assertEqual(len(g.extracted_aquarqs), 1)
        self.assertEqual(len(g.deposited_aquarqs), 1)
        self.assertEqual(g.score, 25.0)

    def test_launch_button_locked_before_five_aquarqs(self) -> None:
        g = Game()
        for i in range(4):
            g.happen("aquarq_deposited", aquarq=f"aquarq_{i}", chute=f"chute_{i}")
        self.assertFalse(g.launch_armed)
        g.happen("launch_button_pressed", depth_m=0.030)
        self.assertFalse(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.minehead_launched)
        self.assertEqual(g.trace[-1]["event"], "launch_button_locked")

    def test_launch_button_required_off_completes_on_fifth_deposit(self) -> None:
        g = Game(off=["launch_button_required"])
        for i in range(5):
            g.happen("aquarq_deposited", aquarq=f"aquarq_{i}", chute=f"chute_{i}")
        self.assertTrue(g.over)
        self.assertTrue(g.completed)
        self.assertTrue(g.minehead_launched)
        self.assertEqual(g.score, 125.0)
        self.assertEqual(g.benchmark_score, 100.0)

    def test_glyphid_spotted_ends_mission_in_failure(self) -> None:
        g = Game()
        g.happen("aquarq_deposited", aquarq="aquarq_0", chute="chute_0")
        g.happen("glyphid_spotted", mode="vision_cone", distance_m=1.45)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertTrue(g.spotted)
        self.assertEqual(g.score, 25.0)
        self.assertEqual(g.end_reason, "glyphid_spotted")
        # Subsequent events after mission over must be ignored
        g.happen("aquarq_deposited", aquarq="aquarq_1", chute="chute_1")
        self.assertEqual(g.score, 25.0)

    def test_glyphid_patrol_off_ignores_spotted(self) -> None:
        g = Game(off=["glyphid_patrol"])
        g.happen("glyphid_spotted", mode="proximity", distance_m=0.70)
        self.assertFalse(g.over)
        self.assertFalse(g.spotted)
        for i in range(5):
            g.happen("aquarq_deposited", aquarq=f"aquarq_{i}", chute=f"chute_{i}")
        g.happen("launch_button_pressed", depth_m=0.028)
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 125.0)

    def test_aquarq_thrown_rule_blocks_deposit_and_rule_off_allows_it(self) -> None:
        g_on = Game()
        g_on.happen("aquarq_thrown", aquarq="aquarq_0", speed_mps=1.45)
        g_on.happen("aquarq_deposited", aquarq="aquarq_0", chute="chute_0")
        self.assertIn("aquarq_thrown", g_on.prohibited_hits)
        self.assertEqual(g_on.score, 0.0)
        self.assertEqual(len(g_on.deposited_aquarqs), 0)
        self.assertEqual(g_on.trace[-1]["event"], "deposit_rejected_thrown")

        g_off = Game(off=["aquarq_thrown"])
        g_off.happen("aquarq_thrown", aquarq="aquarq_0", speed_mps=1.45)
        g_off.happen("aquarq_deposited", aquarq="aquarq_0", chute="chute_0")
        self.assertEqual(g_off.prohibited_hits, [])
        self.assertEqual(g_off.score, 25.0)
        self.assertEqual(len(g_off.deposited_aquarqs), 1)

    def test_aquarq_shoved_rule_blocks_deposit_and_rule_off_allows_it(self) -> None:
        g_on = Game()
        g_on.happen("aquarq_shoved_on_floor", aquarq="aquarq_1", distance_m=0.80)
        g_on.happen("aquarq_deposited", aquarq="aquarq_1", chute="chute_1")
        self.assertIn("aquarq_shoved_on_floor", g_on.prohibited_hits)
        self.assertEqual(g_on.score, 0.0)
        self.assertEqual(g_on.trace[-1]["event"], "deposit_rejected_shoved")

        g_off = Game(off=["aquarq_shoved_on_floor"])
        g_off.happen("aquarq_shoved_on_floor", aquarq="aquarq_1", distance_m=0.80)
        g_off.happen("aquarq_deposited", aquarq="aquarq_1", chute="chute_1")
        self.assertEqual(g_off.prohibited_hits, [])
        self.assertEqual(g_off.score, 25.0)

    def test_mission_timeout_and_rule_off(self) -> None:
        g = Game()
        limit = g.mission_timeout_s
        g.tick(limit - 1.0)
        self.assertFalse(g.over)
        self.assertAlmostEqual(g.time_remaining_s, 1.0, places=6)
        g.tick(1.5)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.seconds, limit)
        self.assertEqual(g.end_reason, "mission_timeout")

        g_off = Game(off=["mission_timeout"])
        g_off.tick(limit + 50.0)
        self.assertFalse(g_off.over)
        self.assertFalse(g_off.timed_out)


if __name__ == "__main__":
    unittest.main()
