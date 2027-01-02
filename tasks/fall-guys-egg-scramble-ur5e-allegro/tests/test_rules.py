"""Unit tests for the pure-Python Fall Guys: Egg Scramble rules (`env/rules.py`)."""

import unittest

from env.rules import NUMBERS, RULES, Game


class TestRules(unittest.TestCase):
    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            g = Game(off=[rule])
            self.assertIn(rule, g.off)

    def test_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["nonexistent_rule"])

    def test_numbers_and_schema(self):
        for key, entry in NUMBERS.items():
            self.assertEqual(len(entry), 4, f"NUMBERS[{key!r}] must have 4 fields")
            self.assertIsInstance(entry[2], str)
            self.assertIsInstance(entry[3], str)
        self.assertEqual(NUMBERS["white_egg_points"][1], 1.0)
        self.assertEqual(NUMBERS["golden_egg_points"][1], 5.0)
        self.assertEqual(NUMBERS["match_duration_s"][1], 120.0)
        self.assertEqual(NUMBERS["max_source_score"][1], 17.0)

    def test_egg_scoring_white_and_gold(self):
        g = Game()
        g.happen("egg_scored_blue", egg="white_0", kind="white", points=1.0)
        self.assertEqual(g.blue_score, 1.0)
        self.assertEqual(g.score, 1.0)
        g.happen("egg_scored_blue", egg="gold_0", kind="gold", points=5.0)
        self.assertEqual(g.blue_score, 6.0)
        self.assertAlmostEqual(g.benchmark_score, round(100.0 * 6.0 / 17.0, 2))
        # Duplicate settlement of same egg is ignored
        g.happen("egg_scored_blue", egg="gold_0", kind="gold", points=5.0)
        self.assertEqual(g.blue_score, 6.0)
        g.happen("egg_scored_red", egg="gold_0", kind="gold", points=5.0)
        self.assertEqual(g.red_score, 0.0)

    def test_early_round_qualified_requires_all_eggs_and_buzzer(self):
        g = Game()
        # Blue takes 2 Gold + 4 White = 14 pts; Red takes 3 White = 3 pts
        for e in ("gold_0", "gold_1"):
            g.happen("egg_scored_blue", egg=e, kind="gold")
        for i in range(4):
            g.happen("egg_scored_blue", egg=f"white_{i}", kind="white")
        for i in range(4, 7):
            g.happen("egg_scored_red", egg=f"white_{i}", kind="white")
        self.assertEqual(g.eggs_remaining, 0)
        self.assertFalse(g.over, "round waits for Blue Nest buzzer press")
        g.happen("nest_buzzer_pressed", depth_m=0.036)
        self.assertTrue(g.over)
        self.assertTrue(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.score, 14.0)
        self.assertEqual(g.red_score, 3.0)
        self.assertEqual(g.trace[-1]["event"], "round_qualified")

    def test_early_eliminated_outscored_when_rival_takes_golden_eggs(self):
        g = Game()
        # Losing plan sweeps all 7 White Eggs (7 pts) while Rival takes both Golden Eggs (10 pts)
        for i in range(7):
            g.happen("egg_scored_blue", egg=f"white_{i}", kind="white")
        for e in ("gold_0", "gold_1"):
            g.happen("egg_scored_red", egg=e, kind="gold")
        g.happen("nest_buzzer_pressed", depth_m=0.034)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertFalse(g.timed_out)
        self.assertEqual(g.blue_score, 7.0)
        self.assertEqual(g.red_score, 10.0)
        self.assertEqual(g.trace[-1]["event"], "eliminated_outscored")

    def test_rival_raider_rule_off_disables_red_scoring_and_bump_drops(self):
        g = Game(off=["rival_raider"])
        g.happen("egg_scored_red", egg="gold_0", kind="gold")
        g.happen("rival_bump_drop", egg="white_0")
        self.assertEqual(g.red_score, 0.0)
        self.assertEqual(g.bump_drops, 0)
        # Same white-first sweep now collects all 9 eggs unopposed and qualifies
        for i in range(7):
            g.happen("egg_scored_blue", egg=f"white_{i}", kind="white")
        for e in ("gold_0", "gold_1"):
            g.happen("egg_scored_blue", egg=e, kind="gold")
        g.happen("nest_buzzer_pressed", depth_m=0.035)
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 17.0)
        self.assertEqual(g.benchmark_score, 100.0)

    def test_egg_thrown_rule_on_disqualifies_and_off_allows_scoring(self):
        g_on = Game()
        g_on.happen("egg_thrown", egg="gold_0", speed_mps=2.1, release_x=-2.15)
        self.assertIn("egg_thrown", g_on.prohibited_events)
        g_on.happen("egg_scored_blue", egg="gold_0", kind="gold")
        self.assertEqual(g_on.blue_score, 0.0)
        self.assertIn("gold_0", g_on.rejected_blue_eggs)
        self.assertEqual(g_on.trace[-1]["event"], "egg_throw_rejected")

        g_off = Game(off=["egg_thrown"])
        g_off.happen("egg_thrown", egg="gold_0", speed_mps=2.1, release_x=-2.15)
        self.assertEqual(g_off.prohibited_events, [])
        g_off.happen("egg_scored_blue", egg="gold_0", kind="gold")
        self.assertEqual(g_off.blue_score, 5.0)

    def test_egg_shoved_on_floor_rule_on_vs_off(self):
        g_on = Game()
        g_on.happen("egg_shoved_on_floor", egg="white_0", distance_m=0.72)
        self.assertIn("egg_shoved_on_floor", g_on.prohibited_events)

        g_off = Game(off=["egg_shoved_on_floor"])
        g_off.happen("egg_shoved_on_floor", egg="white_0", distance_m=0.72)
        self.assertEqual(g_off.prohibited_events, [])

    def test_rival_bump_drop_records_when_rival_on(self):
        g = Game()
        g.happen("rival_bump_drop", egg="gold_1")
        self.assertEqual(g.bump_drops, 1)
        self.assertEqual(g.trace[-1]["event"], "rival_bump_drop")

    def test_match_time_limit_120s_timeout_and_tie_is_elimination(self):
        g = Game()
        g.tick(119.5)
        self.assertFalse(g.over)
        g.tick(0.5)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertFalse(g.completed)
        self.assertEqual(g.trace[-1]["event"], "match_time_expired")

        # Ahead at 120 s timeout still qualifies (completed=True, timed_out=True)
        g_ahead = Game()
        g_ahead.happen("egg_scored_blue", egg="gold_0", kind="gold")
        g_ahead.tick(120.0)
        self.assertTrue(g_ahead.over)
        self.assertTrue(g_ahead.timed_out)
        self.assertTrue(g_ahead.completed)

    def test_match_time_limit_off_uses_safety_timeout(self):
        g = Game(off=["match_time_limit"])
        g.tick(130.0)
        self.assertFalse(g.over)
        g.tick(50.0)
        self.assertTrue(g.over)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.trace[-1]["event"], "safety_timeout")


if __name__ == "__main__":
    unittest.main()
