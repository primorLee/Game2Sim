"""Rule-layer tests for Moon Sweepers; independent from MuJoCo."""
import unittest

from env.rules import NUMBERS, RULES, Game


class RulesTests(unittest.TestCase):
    def fresh(self, off=()):
        return Game(0, off=off)

    def sweep(self, g, i):
        g.happen("brush_sweep", sample=i, displacement_m=0.03)

    def accept(self, g, i, mass=60.0):
        g.happen("sample_intake", sample=i, slot=i, mass_g=mass)

    def fill(self, g, count=5):
        for i in range(count):
            self.sweep(g, i); self.accept(g, i)

    def test_sample_count_is_five(self):
        self.assertEqual(NUMBERS["sample_count"][1], 5)

    def test_initial_state_is_clean(self):
        g = self.fresh()
        self.assertFalse(g.completed or g.timed_out or g.over or g.sealed)
        self.assertEqual((g.source_score, g.benchmark_score, len(g.events)), (0.0, 0.0, 0))

    def test_unknown_rule_is_rejected(self):
        with self.assertRaises(ValueError): Game(0, ("not_a_rule",))

    def test_rules_dictionary_documents_each_switch(self):
        self.assertIn("tool_policy", RULES)
        self.assertTrue(RULES["tool_policy"])

    def test_brush_picked_is_logged_without_score(self):
        g = self.fresh(); g.happen("brush_picked", lift_m=0.02)
        self.assertEqual(g.events[-1]["event"], "brush_picked")
        self.assertEqual(g.source_score, 0.0); self.assertFalse(g.completed)

    def test_brush_sweep_marks_sample(self):
        g = self.fresh(); self.sweep(g, 3)
        self.assertEqual(g.swept, {3}); self.assertEqual(g.source_score, 0.0)

    def test_repeated_sweep_event_does_not_duplicate_score(self):
        g = self.fresh(); self.sweep(g, 1); self.sweep(g, 1)
        self.assertEqual(g.source_score, 0.0); self.assertEqual(g.benchmark_score, 0.0)

    def test_direct_handling_taints_once(self):
        g = self.fresh()
        g.happen("direct_dust_handling", sample=2, phase="grasp", contacts=1)
        g.happen("direct_dust_handling", sample=2, phase="grasp", contacts=1)
        self.assertEqual(g.tainted, {2})
        self.assertEqual(sum(e["event"] == "direct_dust_handling" for e in g.events), 1)

    def test_direct_handling_blocks_credit_when_tool_policy_on(self):
        g = self.fresh(); g.happen("direct_dust_handling", sample=0, phase="grasp")
        self.sweep(g, 0); self.accept(g, 0, 65)
        self.assertEqual(g.accepted, set()); self.assertEqual(g.rejected, {0})
        self.assertEqual(g.events[-1]["event"], "sample_rejected")
        self.assertEqual(g.events[-1]["reason"], "direct_dust_handling")

    def test_unswept_intake_is_rejected_without_policy_switch(self):
        g = self.fresh(); self.accept(g, 1, 60)
        self.assertEqual(g.rejected, {1}); self.assertEqual(g.events[-1]["reason"], "not_swept")
        self.assertEqual(g.source_score, 0.0)

    def test_rejection_is_sticky(self):
        g = self.fresh(); self.accept(g, 1, 60); self.sweep(g, 1); self.accept(g, 1, 60)
        self.assertNotIn(1, g.accepted)
        self.assertEqual(g.events[-1]["event"], "sample_intake")
        self.assertTrue(g.events[-1].get("duplicate"))

    def test_valid_swept_intake_adds_mass_and_benchmark(self):
        g = self.fresh(); self.sweep(g, 2); self.accept(g, 2, 72.5)
        self.assertEqual(g.accepted, {2}); self.assertAlmostEqual(g.source_score, 72.5)
        self.assertEqual(g.benchmark_score, NUMBERS["benchmark_sample"][1])
        self.assertEqual(g.events[-1]["event"], "sample_accepted")

    def test_duplicate_accepted_intake_does_not_double_count(self):
        g = self.fresh(); self.sweep(g, 2); self.accept(g, 2, 72.5); self.accept(g, 2, 99)
        self.assertEqual(g.source_score, 72.5)
        self.assertEqual(g.benchmark_score, NUMBERS["benchmark_sample"][1])

    def test_seal_refused_when_fewer_than_five_samples(self):
        g = self.fresh(); self.fill(g, 4); g.happen("latch_pressed", travel_m=0.015)
        self.assertFalse(g.completed); self.assertFalse(g.sealed)
        self.assertEqual(g.events[-1]["event"], "seal_refused"); self.assertEqual(g.events[-1]["accepted"], 4)

    def test_latch_attempt_is_recorded_once(self):
        g = self.fresh(); g.happen("latch_pressed", travel_m=0.015); g.happen("latch_pressed", travel_m=0.015)
        self.assertEqual(sum(e["event"] == "seal_refused" for e in g.events), 1)

    def test_full_batch_and_latch_complete_round(self):
        g = self.fresh(); self.fill(g, 5); g.happen("latch_pressed", travel_m=0.012)
        self.assertTrue(g.completed); self.assertTrue(g.sealed); self.assertTrue(g.over)
        self.assertAlmostEqual(g.benchmark_score, 100.0)
        self.assertEqual(g.events[-1]["event"], "batch_sealed")

    def test_latch_travel_is_recorded(self):
        g = self.fresh(); self.fill(g, 5); g.happen("latch_pressed", travel_m=0.0094)
        self.assertEqual(g.events[-1]["travel_m"], 0.0094)

    def test_events_carry_updated_score_snapshots(self):
        g = self.fresh(); self.sweep(g, 0); self.accept(g, 0, 55)
        self.assertEqual(g.events[-1]["score"], 55.0); self.assertEqual(g.events[-1]["benchmark"], 18.0)

    def test_administrative_timeout_is_the_only_time_stop(self):
        g = self.fresh(); g.tick(179.999); self.assertFalse(g.over)
        g.tick(0.002); self.assertTrue(g.timed_out); self.assertTrue(g.over)
        self.assertEqual(g.events[-1]["event"], "timed_out")

    def test_tick_after_terminal_state_does_nothing(self):
        g = self.fresh(); self.fill(g, 5); g.happen("latch_pressed", travel_m=0.01)
        t = g.seconds; n = len(g.events); g.tick(5.0)
        self.assertEqual(g.seconds, t); self.assertEqual(len(g.events), n)

    def test_happen_after_terminal_state_does_nothing(self):
        g = self.fresh(); self.fill(g, 5); g.happen("latch_pressed", travel_m=0.01)
        n, score = len(g.events), g.source_score
        g.happen("direct_dust_handling", sample=9); g.happen("sample_intake", sample=9, mass_g=74)
        self.assertEqual((len(g.events), g.source_score), (n, score))

    def test_tool_policy_off_accepts_unswept_sample(self):
        g = Game(0, off=("tool_policy",)); self.accept(g, 0, 58)
        self.assertEqual(g.accepted, {0}); self.assertEqual(g.source_score, 58.0)

    def test_tool_policy_off_accepts_directly_handled_sample(self):
        g = Game(0, off=("tool_policy",)); g.happen("direct_dust_handling", sample=0)
        self.accept(g, 0, 58)
        self.assertEqual(g.accepted, {0}); self.assertEqual(g.events[-1]["event"], "sample_accepted")

    def test_sample_left_cell_is_reported(self):
        g = self.fresh(); g.happen("sample_left_cell", sample=4)
        self.assertEqual(g.events[-1]["event"], "sample_left_cell"); self.assertFalse(g.completed)

    def test_unknown_event_raises(self):
        with self.assertRaises(ValueError): self.fresh().happen("teleport_success")

    def test_source_score_is_mass_sum_only(self):
        g = self.fresh(); masses = [55.0, 60.0, 65.0, 70.0, 75.0]
        for i, m in enumerate(masses): self.sweep(g, i); self.accept(g, i, m)
        self.assertAlmostEqual(g.source_score, sum(masses))

    def test_benchmark_score_reaches_one_hundred_only_with_seal(self):
        g = self.fresh(); self.fill(g, 5); self.assertEqual(g.benchmark_score, 90.0); self.assertFalse(g.completed)
        g.happen("latch_pressed", travel_m=0.015); self.assertEqual(g.benchmark_score, 100.0)

    def test_number_table_is_si_and_positive(self):
        for name, (_, here, unit, source) in NUMBERS.items():
            self.assertTrue(source); self.assertTrue(unit)
            if isinstance(here, tuple): self.assertTrue(all(v > 0 for v in here))
            else: self.assertGreater(here, 0, name)

    def test_minimum_and_maximum_sample_masses_are_bounded(self):
        lo, hi = NUMBERS["sample_mass_g"][1]
        self.assertLess(lo, hi); self.assertTrue(55 <= lo <= 75 and 55 <= hi <= 75)

    def test_completion_requires_both_acceptance_and_seal(self):
        g = self.fresh(); self.fill(g, 5); self.assertFalse(g.completed)
        g.happen("latch_pressed", travel_m=0.01); self.assertTrue(g.completed)

    def test_terminal_flags_are_mutually_exclusive_in_normal_flow(self):
        g = self.fresh(); self.fill(g, 5); g.happen("latch_pressed", travel_m=0.01)
        self.assertFalse(g.timed_out); g.tick(200); self.assertFalse(g.timed_out)

    def test_fresh_games_do_not_share_mutable_state(self):
        a, b = self.fresh(), self.fresh(); self.sweep(a, 0); a.happen("direct_dust_handling", sample=1)
        self.assertEqual((b.swept, b.tainted, b.events), (set(), set(), []))


if __name__ == "__main__": unittest.main()
