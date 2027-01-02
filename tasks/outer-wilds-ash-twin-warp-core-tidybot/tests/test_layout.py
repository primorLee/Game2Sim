"""Pure-stdlib unit tests for deterministic layout generation & audit in env/layout.py."""

import unittest

from env.layout import (
    PULSE_BAR_STROKE_Y,
    ROBOT_CLEARANCE_FREE,
    describe_layout,
    make_layout,
    shortest_path_2d,
    static_obstacles,
    thermal_pulse_gap_half,
    thermal_pulse_open_time_remaining,
)
from env.trial import describe


class TestAshTwinLayout(unittest.TestCase):
    def test_make_layout_deterministic_and_varied(self):
        l1 = make_layout(100)
        l2 = make_layout(100)
        l3 = make_layout(101)
        self.assertEqual(l1, l2)
        self.assertNotEqual(l1, l3)
        y_signs = {make_layout(s)["y_sign"] for s in range(100, 116)}
        self.assertEqual(y_signs, {-1, 1})

    def test_describe_layout_zero_problems_across_dev_declared_and_unseen_seeds(self):
        seeds = list(range(0, 8)) + list(range(100, 116)) + list(range(200, 216))
        for seed in seeds:
            info = describe_layout(seed)
            self.assertEqual(info["problems"], [], f"seed {seed} had problems: {info['problems']}")
            self.assertGreater(info["win_route_m"], 10.0)

    def test_thermal_pulse_waveform_parked_surge_and_open_window(self):
        layout = make_layout(100)
        hz = layout["thermal_pulse"]
        init_c = hz["init_closed_s"]
        ramp = hz["ramp_s"]
        open_s = hz["open_s"]

        # Motionless when pulse_active=False
        self.assertAlmostEqual(thermal_pulse_gap_half(layout, 20.0, pulse_active=False), 0.02, places=4)
        self.assertEqual(thermal_pulse_open_time_remaining(layout, 20.0, pulse_active=False), 0.0)

        # Closed during initial surge
        self.assertAlmostEqual(thermal_pulse_gap_half(layout, init_c * 0.5, pulse_active=True), 0.02, places=4)
        self.assertEqual(thermal_pulse_open_time_remaining(layout, init_c * 0.5, pulse_active=True), 0.0)

        # Fully open mid-window
        t_mid = init_c + ramp + 0.5 * open_s
        self.assertAlmostEqual(
            thermal_pulse_gap_half(layout, t_mid, pulse_active=True),
            0.02 + PULSE_BAR_STROKE_Y,
            places=3,
        )
        rem = thermal_pulse_open_time_remaining(layout, t_mid, pulse_active=True)
        self.assertGreater(rem, 1.0)

    def test_closed_thermal_pulse_blocks_west_to_east_path(self):
        layout = make_layout(100)
        w = tuple(layout["thermal_pulse"]["west_stage"])
        v = tuple(layout["vessel_socket"]["stand"])
        obs_closed = static_obstacles(layout, include_pulse_barrier=True)
        obs_open = static_obstacles(layout, include_pulse_barrier=False)
        self.assertIsNone(shortest_path_2d(w, v, obs_closed, clearance=ROBOT_CLEARANCE_FREE))
        path = shortest_path_2d(w, v, obs_open, clearance=ROBOT_CLEARANCE_FREE)
        self.assertIsNotNone(path)
        self.assertGreaterEqual(len(path), 2)

    def test_open_shutter_leaf_pockets_clear_of_chamber_stand(self):
        layout = make_layout(100)
        obs = static_obstacles(layout, include_pulse_barrier=False)
        stand = tuple(layout["core_chamber"]["stand"])
        pre = (layout["core_chamber"]["pos"][0] - 0.88, layout["core_chamber"]["pos"][1])
        path = shortest_path_2d(pre, stand, obs, clearance=0.34)
        self.assertIsNotNone(path)

    def test_trial_describe_is_pure_stdlib_lazy(self):
        d = describe(100)
        self.assertEqual(d["problems"], [])
        self.assertIn("win_route_m", d)
        self.assertIn("layout", d)


if __name__ == "__main__":
    unittest.main()
