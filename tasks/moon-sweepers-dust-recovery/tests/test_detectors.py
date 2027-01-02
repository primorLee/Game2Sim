"""Pure detector tests for the lunar regolith recovery cell (no simulator needed)."""
import unittest

from env.detect import BrushGrip, BrushSweep, DirectContact, Held, Hits, IntakeGate, LatchPress, LeftCell, inside_box


class DetectorTests(unittest.TestCase):
    def test_inside_box_is_closed(self):
        self.assertTrue(inside_box((1, 2, 3), (0, 0, 0), (1, 2, 3)))
        self.assertFalse(inside_box((1.001, 2, 3), (0, 0, 0), (1, 2, 3)))

    def test_held_requires_start_debounce(self):
        h = Held(start_s=0.05, end_s=0.02)
        self.assertEqual([h.step(0.01, True) for _ in range(4)], [None] * 4)
        self.assertEqual(h.step(0.01, True), "began")

    def test_held_false_drop_resets_debounce(self):
        h = Held(start_s=0.03)
        for truth in (True, True, False, True, True): self.assertIsNone(h.step(0.01, truth))
        self.assertEqual(h.step(0.01, True), "began")
        self.assertEqual(h.step(0.01, False), "ended")

    def test_held_switches_only_after_end_delay(self):
        h = Held(start_s=0, end_s=0.03)
        self.assertEqual(h.step(0.01, True), "began")
        self.assertIsNone(h.step(0.01, False)); self.assertIsNone(h.step(0.01, False))
        self.assertEqual(h.step(0.01, False), "ended")

    def test_brush_grip_requires_contact_and_lift(self):
        g = BrushGrip(0.03, 0.02)
        self.assertIsNone(g.step(0.01, True, False)); self.assertIsNone(g.step(0.01, True, False))
        self.assertIsNone(g.step(0.01, True, True)); self.assertIsNone(g.step(0.01, True, True))
        self.assertEqual(g.step(0.01, True, True), "picked")

    def test_brush_release_has_its_own_delay(self):
        g = BrushGrip(0.01, 0.035)
        g.step(0.01, True, True)
        for _ in range(3): self.assertIsNone(g.step(0.01, False, True))
        self.assertEqual(g.step(0.01, False, True), "released")
        self.assertFalse(g.picked)

    def test_brush_sweep_needs_contact_displacement_and_dwell(self):
        d = BrushSweep(dwell_s=0.03, min_disp_m=0.02)
        self.assertFalse(d.step(0.01, False, False, 0.05))
        self.assertFalse(d.step(0.01, True, True, 0.05))
        self.assertFalse(d.step(0.01, True, False, 0.019))
        for _ in range(2): self.assertFalse(d.step(0.01, True, False, 0.03))
        self.assertTrue(d.step(0.01, True, False, 0.03)); self.assertFalse(d.step(0.01, True, False, 0.03))

    def test_brush_sweep_direct_touch_resets_streak(self):
        d = BrushSweep(dwell_s=0.03, min_disp_m=0.01)
        self.assertFalse(d.step(0.01, True, False, 0.03)); self.assertFalse(d.step(0.01, True, False, 0.03))
        self.assertFalse(d.step(0.01, True, True, 0.03))
        self.assertFalse(d.step(0.01, True, False, 0.03)); self.assertFalse(d.step(0.01, True, False, 0.03))
        self.assertTrue(d.step(0.01, True, False, 0.03))

    def test_direct_contact_fires_after_debounce(self):
        d = DirectContact(dwell_s=0.04)
        for _ in range(3): self.assertFalse(d.step(0.01, 1, False, False))
        self.assertTrue(d.step(0.01, 1, False, False)); self.assertTrue(d.fired)

    def test_direct_contact_lift_fires_immediately(self):
        self.assertTrue(DirectContact(dwell_s=0.5).step(0.01, 1, True, False))

    def test_direct_contact_displacement_fires_immediately(self):
        self.assertTrue(DirectContact(dwell_s=0.5).step(0.01, 1, False, True))

    def test_direct_contact_floating_gap_resets(self):
        d = DirectContact(dwell_s=0.03)
        d.step(0.01, 1, False, False); d.step(0.01, 1, False, False); d.step(0.01, 0, False, False)
        self.assertFalse(d.step(0.01, 1, False, False))

    def test_intake_needs_rest_and_no_contact(self):
        g = IntakeGate(dwell_s=0.02, max_speed=0.5)
        self.assertFalse(g.step(0.01, True, 1, 0.0)); self.assertFalse(g.step(0.01, True, 0, 0.6))
        self.assertFalse(g.step(0.01, True, 0, 0.1)); self.assertTrue(g.step(0.01, True, 0, 0.1))

    def test_intake_fires_once(self):
        g = IntakeGate(dwell_s=0.01)
        self.assertTrue(g.step(0.01, True, 0, 0.0)); self.assertFalse(g.step(0.01, True, 0, 0.0))

    def test_latch_needs_fraction_of_stroke(self):
        d = LatchPress(travel_m=0.015, frac=0.6, dwell_s=0.02)
        self.assertFalse(d.step(0.01, 0.008999)); self.assertFalse(d.step(0.01, 0.009))
        self.assertTrue(d.step(0.01, 0.0099)); self.assertFalse(d.step(0.01, 0.015))

    def test_latch_drop_resets_dwell(self):
        d = LatchPress(travel_m=0.015, frac=0.6, dwell_s=0.02)
        self.assertFalse(d.step(0.01, 0.01)); self.assertFalse(d.step(0.01, 0.005))
        self.assertFalse(d.step(0.01, 0.01)); self.assertTrue(d.step(0.01, 0.01))

    def test_left_cell_debounces(self):
        d = LeftCell(dwell_s=0.02)
        self.assertFalse(d.step(0.01, True)); self.assertFalse(d.step(0.01, False))
        self.assertFalse(d.step(0.01, True)); self.assertTrue(d.step(0.01, True))

    def test_hits_ignores_static_contact(self):
        h = Hits(step_s=0.002, least=0.3, window_s=0.01)
        for _ in range(20): self.assertEqual(h.step((0, 0, 0), True), 0.0)

    def test_hits_records_a_sharp_speed_change(self):
        h = Hits(step_s=0.002, least=0.1, window_s=0.01)
        h.step((0, 0, -0.1), True); h.step((0, 0, -0.2), True)
        peaks = [h.step((0, 0, -1.0), True) for _ in range(20)]
        self.assertGreater(max(peaks), 0.0)

    def test_hits_forget_resets_history(self):
        h = Hits(step_s=0.002, least=0.1, window_s=0.01)
        h.step((0, 0, -1), True); h.forget()
        self.assertEqual(h.step((0, 0, 1), True), 0.0)


if __name__ == "__main__": unittest.main()
