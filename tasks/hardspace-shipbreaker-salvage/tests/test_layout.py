"""The layouts, without a simulator."""

import unittest

from env import detect as D
from env import layout as L
from env.trial import describe


class Layouts(unittest.TestCase):
    def test_sixteen_seeds_have_no_problem(self):
        for seed in range(16):
            self.assertEqual(describe(seed)["problems"], [], seed)

    def test_same_seed_same_layout(self):
        self.assertEqual(L.plan(3), L.plan(3))
        self.assertNotEqual(L.plan(3)["food"], L.plan(4)["food"])

    def test_orders_cover_all_pairs(self):
        pairs = {tuple(L.plan(s)["order"][2:]) for s in range(16)}
        self.assertEqual(len(pairs), 6)

    def test_every_order_is_bun_patty_two_toppings(self):
        for s in range(100):
            o = L.plan(s)["order"]
            self.assertEqual(o[:2], ["bun", "patty"])
            self.assertTrue(set(o[2:]) <= set(L.TOPPINGS) and len(set(o[2:])) == 2)

    def test_food_fits_the_gripper(self):
        for name, spec in L.FOOD.items():
            width = 2 * spec["size"][0]
            self.assertLess(width, 0.075, name)

    def test_base_overlap_check_finds_a_counter(self):
        self.assertEqual(L.base_hits(0.5, 2.5, 0.0), "pantry")
        self.assertIsNone(L.base_hits(*L.START))

    def test_route_backs_out_between_stations(self):
        a, b = L.stand_at("pantry", 0.45, 2.0), L.stand_at("pass", 5.55, 2.2)
        r = L.route(a, b)
        self.assertEqual(len(r), 3)
        self.assertEqual(r[-1], b)


class Detectors(unittest.TestCase):
    def test_held_needs_time(self):
        h = D.Held(start_s=0.2, end_s=0.1)
        self.assertIsNone(h.step(0.1, True))
        self.assertEqual(h.step(0.1, True), "began")
        self.assertEqual(h.step(0.1, False), "ended")

    def test_on_tray_and_griddle(self):
        z = L.COUNTER_Z + L.TRAY[4] + L.half_height("bun")
        self.assertTrue(D.on_tray((L.TRAY[0], L.TRAY_SPOTS[0], z), "bun"))
        self.assertFalse(D.on_tray((L.TRAY[0], L.TRAY_SPOTS[0], z + 0.05), "bun"))
        self.assertFalse(D.on_tray((L.TRAY[0] + 0.3, L.TRAY_SPOTS[0], z), "bun"))
        zg = L.COUNTER_Z + L.GRIDDLE_T + L.half_height("patty")
        self.assertTrue(D.on_griddle((L.GRIDDLE[0], L.GRIDDLE[1], zg), "patty"))
        self.assertFalse(D.on_griddle((L.GRIDDLE[0] + 0.2, L.GRIDDLE[1], zg), "patty"))

    def test_pressed(self):
        self.assertFalse(D.pressed(0.3 * L.BUTTON[2]))
        self.assertTrue(D.pressed(0.8 * L.BUTTON[2]))


if __name__ == "__main__":
    unittest.main()
