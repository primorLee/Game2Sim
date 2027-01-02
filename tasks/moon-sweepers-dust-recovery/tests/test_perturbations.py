"""Fault-injection and boundary perturbations for Moon Sweepers (pure, deterministic)."""
import copy
import unittest

from env import world as W
from env.detect import BrushGrip, BrushSweep, DirectContact, IntakeGate, LatchPress
from env.rules import Game


class PerturbationTests(unittest.TestCase):
    def test_P01_missing_brush_lift(self):
        g = BrushGrip(start_s=0.04, end_s=0.05)
        for _ in range(20): self.assertIsNone(g.step(0.01, True, False))
        self.assertFalse(g.picked)

    def test_P02_brush_contact_flicker(self):
        d = BrushSweep(dwell_s=0.08, min_disp_m=0.02)
        for k in range(20):
            fired = d.step(0.01, k % 2 == 0, False, 0.05)
            self.assertFalse(fired)
        self.assertFalse(d.fired)

    def test_P03_direct_touch_during_sweep(self):
        d = BrushSweep(dwell_s=0.04, min_disp_m=0.02)
        for _ in range(3): self.assertFalse(d.step(0.01, True, False, 0.03))
        self.assertFalse(d.step(0.01, True, True, 0.03))
        self.assertFalse(d.fired)

    def test_P04_duplicate_sample_intake(self):
        g = Game(0); g.happen("brush_sweep", sample=0); g.happen("sample_intake", sample=0, mass_g=55)
        g.happen("sample_intake", sample=0, mass_g=55)
        self.assertEqual((len(g.accepted), g.source_score, g.benchmark_score), (1, 55.0, 18.0))

    def test_P05_duplicate_brush_sweep(self):
        g = Game(0)
        for _ in range(10): g.happen("brush_sweep", sample=2)
        self.assertEqual(g.swept, {2}); self.assertEqual(g.benchmark_score, 0.0)

    def test_P06_direct_shortcut_without_policy(self):
        g = Game(0, off=("tool_policy",))
        for i in range(5): g.happen("direct_dust_handling", sample=i); g.happen("sample_intake", sample=i, mass_g=60)
        values = [round(g.source_score + g.benchmark_score, 6)]
        self.assertEqual(values, [390.0]); g.happen("latch_pressed", travel_m=0.015); self.assertTrue(g.completed)

    def test_P07_direct_taint_after_sweep(self):
        g = Game(0); g.happen("brush_sweep", sample=3); g.happen("direct_dust_handling", sample=3)
        g.happen("sample_intake", sample=3, mass_g=65)
        self.assertEqual(g.accepted, set()); self.assertIn(3, g.rejected)

    def test_P08_premature_latch(self):
        g = Game(0)
        for i in range(4): g.happen("brush_sweep", sample=i); g.happen("sample_intake", sample=i, mass_g=60)
        g.happen("latch_pressed", travel_m=0.015)
        self.assertFalse(g.completed); self.assertFalse(g.sealed); self.assertEqual(g.events[-1]["event"], "seal_refused")

    def test_P09_second_latch_after_refusal(self):
        g = Game(0); g.happen("latch_pressed", travel_m=0.015); g.happen("latch_pressed", travel_m=0.015)
        self.assertEqual(sum(e["event"] == "seal_refused" for e in g.events), 1)

    def test_P10_speed_spike_at_gate(self):
        d = IntakeGate(dwell_s=0.03, max_speed=0.5)
        for _ in range(2): self.assertFalse(d.step(0.01, True, 0, 0.2))
        self.assertFalse(d.step(0.01, True, 0, 3.0))
        for _ in range(2): self.assertFalse(d.step(0.01, True, 0, 0.2))
        self.assertFalse(d.fired)
        self.assertTrue(d.step(0.01, True, 0, 0.2))

    def test_P11_contact_while_at_gate(self):
        d = IntakeGate(dwell_s=0.02)
        for _ in range(10): self.assertFalse(d.step(0.01, True, 1, 0.0))
        self.assertFalse(d.fired)

    def test_P12_latch_short_stroke(self):
        d = LatchPress(travel_m=0.015, frac=0.6, dwell_s=0.05)
        for _ in range(20): self.assertFalse(d.step(0.01, 0.0085))
        self.assertFalse(d.fired)

    def test_P13_latch_intermittent_press(self):
        d = LatchPress(travel_m=0.015, frac=0.6, dwell_s=0.08)
        for i in range(30): self.assertFalse(d.step(0.01, 0.011 if i % 2 else 0.004))
        self.assertFalse(d.fired)

    def test_P14_tick_past_timeout_does_not_revive(self):
        g = Game(0); g.tick(181); n = len(g.events); g.tick(100); g.happen("brush_picked")
        self.assertTrue(g.timed_out); self.assertEqual(len(g.events), n)

    def test_P15_negative_dwell_clock_is_rejected_by_behavior(self):
        d = IntakeGate(dwell_s=0.02)
        for _ in range(10): self.assertFalse(d.step(-0.01, True, 0, 0.0))
        self.assertFalse(d.fired)

    def test_P16_corrupted_layout_is_detected(self):
        lay = copy.deepcopy(W.layout(0)); lay["samples"][0]["x"] = 9.0
        lay["latch"]["x"] = 9.0
        p = set(W.faults(lay))
        self.assertIn("sample_outside_tray", p); self.assertIn("latch_out_of_reach", p)


if __name__ == "__main__": unittest.main()
