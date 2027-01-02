"""Pure-Python unit tests for procedural Aperture layout generator & hazard waveforms."""

import unittest

from env.layout import (
    describe_layout,
    hazard_gap_half,
    hazard_open_time_remaining,
    make_layout,
    shortest_path_2d,
    static_obstacles,
)


class TestLayoutGenerator(unittest.TestCase):
    def test_same_seed_is_strictly_deterministic(self):
        self.assertEqual(make_layout(100), make_layout(100))
        self.assertEqual(describe_layout(100), describe_layout(100))

    def test_different_seeds_vary_chamber_geometry_and_timing(self):
        layouts = [make_layout(s) for s in range(100, 116)]
        button1_positions = {tuple(l["button_1"]["pos"]) for l in layouts}
        y_signs = {l["y_sign"] for l in layouts}
        periods = {l["hazard"]["period_s"] for l in layouts}
        self.assertEqual(len(button1_positions), 16)
        self.assertEqual(y_signs, {-1, 1})
        self.assertGreater(len(periods), 10)

    def test_all_declared_and_unseen_seeds_pass_layout_invariants(self):
        for seed in list(range(0, 16)) + list(range(100, 116)) + list(range(200, 216)):
            info = describe_layout(seed)
            self.assertEqual(info["problems"], [], f"seed {seed} had problems: {info['problems']}")
            self.assertGreater(info["win_route_m"], 10.0)
            self.assertGreaterEqual(info["btn1_to_btn2_m"], 1.8)
            self.assertGreaterEqual(info["lever_to_dropper_m"], 1.8)

    def test_closed_glass_gate_blocks_east_vault_and_open_gate_allows_path(self):
        layout = make_layout(105)
        start = tuple(layout["hazard"]["west_stage"])
        goal = tuple(layout["lever"]["stand"])
        obs_closed = static_obstacles(layout, include_closed_gate=True)
        obs_open = static_obstacles(layout, include_closed_gate=False)
        self.assertIsNone(shortest_path_2d(start, goal, obs_closed, clearance=0.35))
        path = shortest_path_2d(start, goal, obs_open, clearance=0.34)
        self.assertIsNotNone(path)
        self.assertGreaterEqual(len(path), 2)

    def test_hazard_bar_waveform_parked_idle_and_periodic_open_windows(self):
        layout = make_layout(100)
        # Before circuit powered by Button 1, bars remain closed (0.02 m half-gap)
        self.assertAlmostEqual(hazard_gap_half(layout, 25.0, circuit_active=False), 0.02, places=4)
        self.assertEqual(hazard_open_time_remaining(layout, 25.0, circuit_active=False), 0.0)

        # Immediately after activation, bars stay closed during init_closed_s
        init_c = layout["hazard"]["init_closed_s"]
        self.assertAlmostEqual(hazard_gap_half(layout, init_c * 0.5, circuit_active=True), 0.02, places=4)
        self.assertEqual(hazard_open_time_remaining(layout, init_c * 0.5, circuit_active=True), 0.0)

        # During open window, gap opens wide (>= 1.15 m half-gap) with >= 2.0 s remaining
        t_open = init_c + layout["hazard"]["ramp_s"] + 0.1
        self.assertGreater(hazard_gap_half(layout, t_open, circuit_active=True), 1.15)
        self.assertGreater(hazard_open_time_remaining(layout, t_open, circuit_active=True), 2.0)


if __name__ == "__main__":
    unittest.main()
