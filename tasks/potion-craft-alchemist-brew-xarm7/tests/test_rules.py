"""Simulator-free unit tests for every rule in RULES.md and ideal plan playthroughs."""

import math
import unittest

from env.layout import plan_layout
from env.rules import NUMBERS, RULES, Game


class RulesTests(unittest.TestCase):
    def test_unknown_rule_raises(self):
        with self.assertRaises(ValueError):
            Game(off=("nonexistent_rule",))

    def test_numbers_and_rules_catalog_present(self):
        self.assertIn("bone_hazard_damage", RULES)
        self.assertIn("strict_tier3_order", RULES)
        for key in (
            "starting_health",
            "bone_damage_per_unit",
            "lethal_bone_distance",
            "unground_herb_scale",
            "full_grind_herb_scale",
            "tier1_gold_mult",
            "tier2_gold_mult",
            "tier3_gold_mult",
            "time_limit",
        ):
            self.assertIn(key, NUMBERS)

    def test_mortar_grinding_doubles_herb_reach(self):
        g = Game(recipe=plan_layout(0))
        h1 = g.primary_herb
        self.assertAlmostEqual(g.herb_scale(h1), 1.0)
        g.happen("placed_in_mortar", herb=h1)
        g.happen("pestle_stroke")
        self.assertAlmostEqual(g.herb_scale(h1), 1.5)
        g.happen("pestle_stroke")
        self.assertAlmostEqual(g.herb_scale(h1), 2.0)
        self.assertIn("herb_ground", g.subgoals)

    def test_bone_hazard_drains_health_and_switch_off_disables_damage(self):
        lay = plan_layout(0)
        h1, h2 = lay["primary_herb"], lay["secondary_herb"]

        # With bone_hazard_damage ON, reversing the order crosses > 2.5 units in bones and ruins the brew
        g_on = Game(recipe=lay)
        g_on.happen("herb_added_to_cauldron", herb=h2)
        g_on.happen("stir_increment", d_rad=0.80)
        g_on.happen("placed_in_mortar", herb=h1)
        g_on.happen("pestle_stroke")
        g_on.happen("pestle_stroke")
        g_on.happen("herb_added_to_cauldron", herb=h1)
        g_on.happen("stir_increment", d_rad=0.80)
        self.assertTrue(g_on.over)
        self.assertTrue(g_on.ruined)
        self.assertFalse(g_on.completed)
        self.assertEqual(g_on.health, 0.0)
        self.assertEqual(g_on.events[-1]["event"], "potion_ruined_by_bones")

        # With bone_hazard_damage OFF, identical actions survive with full health and reach Tier III
        g_off = Game(off=("bone_hazard_damage",), recipe=lay)
        g_off.happen("herb_added_to_cauldron", herb=h2)
        g_off.happen("stir_increment", d_rad=0.80)
        g_off.happen("placed_in_mortar", herb=h1)
        g_off.happen("pestle_stroke")
        g_off.happen("pestle_stroke")
        g_off.happen("herb_added_to_cauldron", herb=h1)
        g_off.happen("stir_increment", d_rad=0.80)
        self.assertFalse(g_off.over)
        self.assertAlmostEqual(g_off.health, 1.0)
        pull = math.hypot(*g_off.potion_xy) - math.hypot(*lay["target_xy"])
        g_off.happen("water_pour_increment", dt=pull / g_off.number["pour_rate_per_s"])
        g_off.happen("bellows_stroke")
        g_off.happen("bellows_stroke")
        self.assertTrue(g_off.completed)
        self.assertEqual(g_off.infused_tier, 3)
        self.assertAlmostEqual(g_off.score, lay["base_gold"] * 2.5)
        self.assertAlmostEqual(g_off.benchmark_score, 100.0)

    def test_water_ladle_pulls_radially_toward_origin_and_infuses_tier3(self):
        lay = plan_layout(2)
        h1, h2 = lay["primary_herb"], lay["secondary_herb"]
        g = Game(recipe=lay)
        g.happen("placed_in_mortar", herb=h1)
        g.happen("pestle_stroke")
        g.happen("pestle_stroke")
        g.happen("herb_added_to_cauldron", herb=h1)
        g.happen("stir_increment", d_rad=0.80)
        g.happen("herb_added_to_cauldron", herb=h2)
        g.happen("stir_increment", d_rad=0.80)
        angle_before = math.atan2(g.potion_xy[1], g.potion_xy[0])
        pull = math.hypot(*g.potion_xy) - math.hypot(*lay["target_xy"])
        g.happen("water_pour_increment", dt=pull / g.number["pour_rate_per_s"])
        angle_after = math.atan2(g.potion_xy[1], g.potion_xy[0])
        self.assertAlmostEqual(angle_before, angle_after, places=5)
        self.assertEqual(g.current_tier(), 3)
        g.happen("bellows_stroke")
        g.happen("bellows_stroke")
        self.assertTrue(g.completed)
        self.assertEqual(len(g.subgoals), 7)
        self.assertAlmostEqual(g.benchmark_score, 100.0)

    def test_unground_shortcut_gets_tier1_and_succeeds_only_when_strict_tier3_off(self):
        lay = plan_layout(3)
        h1, h2 = lay["primary_herb"], lay["secondary_herb"]
        v1, v2 = lay["herb_vectors"][h1], lay["herb_vectors"][h2]
        tx, ty = lay["target_xy"]
        best_f = max(0.0, min(1.0, ((tx - v1[0]) * v2[0] + (ty - v1[1]) * v2[1]) / (v2[0] ** 2 + v2[1] ** 2)))

        for strict_off in (False, True):
            g = Game(off=("strict_tier3_order",) if strict_off else (), recipe=lay)
            g.happen("herb_added_to_cauldron", herb=h1)
            g.happen("stir_increment", d_rad=0.80)
            g.happen("herb_added_to_cauldron", herb=h2)
            g.happen("stir_increment", d_rad=best_f * g.number["stir_rad_per_leg"])
            g.happen("bellows_stroke")
            g.happen("bellows_stroke")
            self.assertEqual(g.infused_tier, 1)
            self.assertAlmostEqual(g.score, lay["base_gold"] * 1.0)
            self.assertEqual(g.completed, strict_off)

    def test_prohibited_events_and_timeout(self):
        g_empty = Game(recipe=plan_layout(0))
        g_empty.happen("bellows_stroke")
        self.assertTrue(g_empty.over)
        self.assertFalse(g_empty.completed)
        self.assertEqual(g_empty.events[-1]["event"], "bellows_pumped_empty")

        g_tool = Game(recipe=plan_layout(0))
        g_tool.happen("tool_in_cauldron", tool="water_ewer")
        self.assertTrue(g_tool.over)
        self.assertFalse(g_tool.completed)
        self.assertEqual(g_tool.events[-1]["event"], "tool_in_cauldron")

        g_clock = Game(recipe=plan_layout(0))
        g_clock.tick(g_clock.number["time_limit"] + 0.1)
        self.assertTrue(g_clock.over)
        self.assertTrue(g_clock.timed_out)
        self.assertEqual(g_clock.events[-1]["event"], "time is up")


if __name__ == "__main__":
    unittest.main()
