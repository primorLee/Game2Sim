"""The layouts of the levels, without a simulator."""

import unittest

from env import layout as L
from env import trial


class Layouts(unittest.TestCase):
    def test_same_seed_same_layout(self):
        self.assertEqual(L.plan(3), L.plan(3))
        self.assertNotEqual(L.plan(3)["entry_s"], L.plan(4)["entry_s"])

    def test_threat_order_is_a_shuffle_other_than_1_to_5(self):
        for seed in range(40):
            order = L.plan(seed)["threat_order"]
            self.assertEqual(sorted(order), [1, 2, 3, 4, 5])
            self.assertNotEqual(order, [1, 2, 3, 4, 5])

    def test_the_seeds_of_task_json_have_no_problem(self):
        for seed in range(16):
            d = trial.describe(seed)
            self.assertEqual(d["problems"], [], seed)
            self.assertEqual(d["objects"], 5)

    def test_timing_model_threat_order_in_time_lane_order_late(self):
        for seed in range(16):
            lay = L.plan(seed)
            slots = [p["y"] for p in lay["pots"]]
            order = lay["threat_order"]
            planted, _ = L.plant_times(order, slots)
            for r, lane in enumerate(order):
                self.assertLess(planted[r] + L.DEFEAT_S, lay["arrive_s"][lane], (seed, lane))
            fixed, _ = L.plant_times([1, 2, 3, 4, 5], slots)
            late = max(fixed[lane - 1] + L.DEFEAT_S - lay["arrive_s"][lane] for lane in range(1, 6))
            self.assertGreater(late, 10.0, seed)

    def test_the_base_fits_at_every_stand(self):
        for name, pose in L.all_stands(L.plan(0)).items():
            self.assertIsNone(L.base_hits(*pose), name)

    def test_route_backs_out_between_stations(self):
        a, b = L.stand_bench(L.SUN[1]), L.stand_lane(3)
        route = L.route(a, b)
        self.assertEqual(len(route), 3)
        self.assertEqual(route[-1], b)
        self.assertEqual(L.route(a, L.stand_bench(L.POT_SLOTS[0])), [L.stand_bench(L.POT_SLOTS[0])])


if __name__ == "__main__":
    unittest.main()
