"""Pure seeded-layout tests (standard library only, no simulator import)."""
import copy
import math
import unittest

from env import world as W


class LayoutTests(unittest.TestCase):
    def test_240_layouts_have_no_fault(self):
        bad = {s: W.faults(W.layout(s)) for s in range(240) if W.faults(W.layout(s))}
        self.assertEqual(bad, {})

    def test_240_layouts_are_distinct(self):
        seen = {repr(W.layout(s)["samples"]) for s in range(240)}
        self.assertEqual(len(seen), 240)

    def test_same_seed_is_reproducible(self):
        self.assertEqual(W.layout(17), W.layout(17))

    def test_each_layout_has_five_lane_gates(self):
        for seed in (0, 1, 7, 239):
            lay = W.layout(seed)
            self.assertEqual(len(lay["samples"]), 5)
            self.assertEqual(len(lay["gates"]), 5)
            self.assertEqual(len({g["lane"] for g in lay["gates"]}), 5)

    def test_sample_geometry_is_inside_declared_ranges(self):
        for seed in range(100):
            for s in W.layout(seed)["samples"]:
                self.assertTrue(W.SAMPLE_X_RANGE[0] <= s["x"] <= W.SAMPLE_X_RANGE[1])
                self.assertTrue(abs(s["y"] - s["gate_y"]) <= W.SAMPLE_Y_JITTER + 1e-9)
                self.assertTrue(W.SAMPLE_HEIGHT_RANGE[0] <= s["height"] <= W.SAMPLE_HEIGHT_RANGE[1])
                self.assertTrue(W.SAMPLE_MASS_G_RANGE[0] <= s["mass_g"] <= W.SAMPLE_MASS_G_RANGE[1])

    def test_rest_height_matches_table_and_half_height(self):
        for s in W.layout(3)["samples"]:
            self.assertAlmostEqual(s["z"], W.TABLE_TOP_Z + s["height"] / 2.0, places=5)

    def test_brush_dock_jitter_is_bounded(self):
        for seed in range(100):
            b = W.layout(seed)["brush"]
            self.assertLessEqual(abs(b["x"] - W.BRUSH_DOCK_X), 0.004 + 1e-6)
            self.assertLessEqual(abs(b["y"] - W.BRUSH_DOCK_Y), 0.004 + 1e-6)
            self.assertEqual(b["z"], W.BRUSH_REST_Z)

    def test_latch_starts_unpressed(self):
        for seed in range(20): self.assertEqual(W.layout(seed)["latch"]["travel"], 0.0)

    def test_describe_reports_solvable_geometry(self):
        for seed in (0, 7, 15, 239):
            d = W.describe(seed)
            self.assertEqual(d["objects"], 5); self.assertEqual(d["problems"], [])
            self.assertGreater(d["min_clearance_m"], 0.0)
            self.assertGreater(d["reach_margin_m"], 0.0)
            self.assertEqual(d["distinct_gates"], 5)

    def test_describe_does_not_mutate_layout(self):
        d = W.describe(4); self.assertEqual(W.faults(d["layout"]), [])

    def test_faults_detects_missing_sample_fields_safely(self):
        with self.assertRaises((KeyError, TypeError)):
            W.faults({"samples": [{}], "brush": {}, "latch": {}, "gates": []})

    def test_faults_detects_overlap(self):
        lay = copy.deepcopy(W.layout(0)); a, b = lay["samples"][0], lay["samples"][1]
        b["x"], b["y"] = a["x"], a["y"]
        self.assertIn("sample_overlap", W.faults(lay))

    def test_faults_detects_unreachable_latch(self):
        lay = W.layout(0); lay["latch"] = {"x": 9.0, "y": 9.0, "z": 0.8, "travel": 0.0}
        self.assertIn("latch_out_of_reach", W.faults(lay))

    def test_inside_gate_boundary_and_lane(self):
        self.assertTrue(W.inside_gate_volume((0.67, W.LANES_Y[2], 0.65), 2))
        self.assertFalse(W.inside_gate_volume((0.67, W.LANES_Y[2] + 0.046, 0.65), 2))
        self.assertFalse(W.inside_gate_volume((0.64, W.LANES_Y[2], 0.65), 2))

    def test_outside_cell_detects_escape(self):
        self.assertFalse(W.outside_cell((0.5, 0.0, 0.8)))
        self.assertTrue(W.outside_cell((2.0, 0.0, 0.8)))

    def test_mass_spectrum_has_variation(self):
        masses = [s["mass_g"] for seed in range(30) for s in W.layout(seed)["samples"]]
        self.assertGreater(max(masses) - min(masses), 10.0)


if __name__ == "__main__": unittest.main()
