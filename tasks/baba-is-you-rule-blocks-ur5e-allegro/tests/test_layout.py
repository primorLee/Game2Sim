"""Pure-stdlib unit tests for procedural Baba Is You chamber layouts (`env/layout.py`)."""

from __future__ import annotations

import unittest

from env.layout import (
    SKULL_RETRACT_Y,
    describe_layout,
    make_layout,
    shortest_path_2d,
    skull_open_time_remaining,
    skull_target_y,
    static_obstacles,
)


class TestBabaChamberLayout(unittest.TestCase):
    def test_determinism_and_seed_diversity(self):
        l1 = make_layout(100)
        l2 = make_layout(100)
        l3 = make_layout(101)
        self.assertEqual(l1, l2)
        self.assertNotEqual(l1, l3)
        ys = {make_layout(s)["y_sign"] for s in range(100, 116)}
        self.assertEqual(ys, {-1, 1})

    def test_declared_and_unseen_seeds_have_zero_problems(self):
        for s in list(range(8)) + list(range(100, 116)) + list(range(200, 216)):
            info = describe_layout(s)
            self.assertEqual(info["problems"], [], f"seed {s} had problems: {info['problems']}")
            self.assertGreater(info["win_route_m"], 20.0)

    def test_closed_barrier_and_vault_block_paths(self):
        layout = make_layout(100)
        objs = {o["name"]: o for o in layout["objects"]}
        obs_barrier = static_obstacles(layout, include_closed_barrier=True, include_closed_vault=False)
        obs_vault = static_obstacles(layout, include_closed_barrier=False, include_closed_vault=True)
        obs_open = static_obstacles(layout, include_closed_barrier=False, include_closed_vault=False)

        start = tuple(layout["robot_start"]["pos"])
        open_stand = tuple(objs["block_open"]["stand"])
        win_stand = tuple(objs["block_win"]["stand"])

        self.assertIsNone(shortest_path_2d(start, open_stand, obs_barrier, clearance=0.35))
        self.assertIsNotNone(shortest_path_2d(start, open_stand, obs_open, clearance=0.35))
        self.assertIsNone(shortest_path_2d(start, win_stand, obs_vault, clearance=0.35))
        self.assertIsNotNone(shortest_path_2d(start, win_stand, obs_open, clearance=0.35))

    def test_skull_patrol_schedule_blocks_initially_and_opens_periodically(self):
        layout = make_layout(100)
        sk = layout["skull"]
        y0 = float(sk["y_center"])

        # Stationary at archway center before DOOR IS OPEN powers circuit
        self.assertAlmostEqual(skull_target_y(layout, 3.0, circuit_active=False), y0, places=5)
        self.assertEqual(skull_open_time_remaining(layout, 3.0, circuit_active=False), 0.0)

        # Actively blocks archway during init_block_s
        self.assertEqual(skull_open_time_remaining(layout, 1.0, circuit_active=True), 0.0)
        self.assertLess(abs(skull_target_y(layout, 1.0, circuit_active=True) - y0), 0.25)

        # Retracts fully clear during open window
        t_mid_open = sk["init_block_s"] + sk["ramp_s"] + 0.5 * sk["open_s"]
        y_open = skull_target_y(layout, t_mid_open, circuit_active=True)
        self.assertAlmostEqual(abs(y_open - y0), SKULL_RETRACT_Y, places=3)
        self.assertGreater(skull_open_time_remaining(layout, t_mid_open, circuit_active=True), 1.0)

    def test_word_block_masses_and_initial_stop_slot_alignment(self):
        layout = make_layout(100)
        objs = {o["name"]: o for o in layout["objects"]}
        self.assertEqual(objs["block_stop"]["mass"], 2.00)
        self.assertEqual(objs["block_open"]["mass"], 2.00)
        self.assertEqual(objs["block_win"]["mass"], 2.00)
        self.assertEqual(objs["baba_token"]["mass"], 1.20)
        sw_pos = layout["slots"]["slot_wall"]["pos"]
        self.assertEqual(objs["block_stop"]["pos"][:2], sw_pos)


if __name__ == "__main__":
    unittest.main()
