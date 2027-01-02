"""The layouts and the detectors, without a simulator."""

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
        self.assertNotEqual(L.plan(3)["parts"], L.plan(4)["parts"])

    def test_every_part_on_its_own_place(self):
        for s in range(100):
            slots = [f["slot"] for f in L.plan(s)["parts"]]
            self.assertEqual(sorted(slots), list(range(6)))

    def test_parts_fit_the_gripper_across_their_short_side(self):
        for name, spec in L.PARTS.items():
            width = 2 * spec["size"][0] if spec["shape"] == "cylinder" else 2 * spec["size"][1]
            self.assertLess(width, 0.075, name)

    def test_every_receptacle_gets_two_parts_in_the_game(self):
        goes = [p["goes_to"] for p in L.PARTS.values()]
        self.assertEqual({r: goes.count(r) for r in L.RECEPTACLES}, {"furnace": 2, "processor": 2, "barge": 2})
        self.assertEqual([n for n, p in L.PARTS.items() if p.get("volatile")], ["fuel_tank"])

    def test_well_spots_lie_inside_their_wells(self):
        for rec in L.RECEPTACLES:
            for k in range(len(L.WELL_SPOTS)):
                x, y = L.well_spot(rec, k)
                self.assertEqual(D.in_well((x, y, L.WELL_FLOOR + 0.02)), rec)

    def test_base_overlap_check_finds_the_table(self):
        self.assertEqual(L.base_hits(0.5, 2.5, 0.0), "table")
        self.assertIsNone(L.base_hits(*L.START))

    def test_route_backs_out_between_stations(self):
        a, b = L.stand_at("table", 0.45, 2.0), L.stand_at("processor", 5.55, 2.3)
        r = L.route(a, b)
        self.assertEqual(len(r), 3)
        self.assertEqual(r[-1], b)


class Detectors(unittest.TestCase):
    def test_held_needs_time(self):
        h = D.Held(start_s=0.2, end_s=0.1)
        self.assertIsNone(h.step(0.1, True))
        self.assertEqual(h.step(0.1, True), "began")
        self.assertEqual(h.step(0.1, False), "ended")

    def test_in_well_only_below_the_rim(self):
        x, y = L.well_centre("furnace")
        self.assertEqual(D.in_well((x, y, L.WELL_FLOOR + 0.02)), "furnace")
        self.assertIsNone(D.in_well((x, y, L.COUNTER_Z + 0.05)))
        self.assertIsNone(D.in_well((x + 1.0, y, L.WELL_FLOOR + 0.02)))

    def test_surface_under(self):
        x, y = L.well_centre("barge")
        self.assertEqual(D.surface_under((x, y, 1.0)), L.WELL_FLOOR)
        self.assertEqual(D.surface_under((L.TABLE_X, 2.0, 1.0)), L.COUNTER_Z)

    def test_on_table_and_floor(self):
        z = L.COUNTER_Z + L.half_height("computer")
        self.assertTrue(D.on_table((L.TABLE_X, 2.0, z), "computer"))
        self.assertFalse(D.on_table((L.TABLE_X, 2.0, z + 0.05), "computer"))
        self.assertTrue(D.on_floor((2.0, 2.0, 0.03), "computer"))


if __name__ == "__main__":
    unittest.main()
