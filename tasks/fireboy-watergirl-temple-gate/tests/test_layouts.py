import json
import unittest
from math import dist

from env.fixtures import floor_pieces
from env.layout import HALF, PLATE, RADIUS, WALL, build, button_distances, faults
from env.rules import GEMS, value


class Layouts(unittest.TestCase):
    def test_seed_is_repeatable_and_geometry_is_unique(self):
        maps = [build(i) for i in range(160)]
        self.assertEqual(build(42), maps[42])
        self.assertEqual(len({json.dumps(m, sort_keys=True) for m in maps}), 160)
        self.assertEqual(
            {(m["side"], m["holder"]) for m in maps},
            {(s, h) for s in [-1, 1] for h in [0, 1]},
        )
        for i in range(160):
            self.assertFalse(faults(maps[i]))

    def test_eight_wells_cut_out_of_masonry(self):
        # Plan area of all non-overlapping floor colliders plus eight openings.
        from env.layout import LENGTH

        for seed in range(160):
            layout = build(seed)
            floor = list(floor_pieces(layout))

            def area(rectangles):
                return sum((b - a) * (d - c) for a, b, c, d in rectangles)

            holes = area(layout["pools"].values()) + 3 * (2 * PLATE + 0.004) ** 2
            self.assertAlmostEqual(area(floor) + holes, LENGTH * 2 * HALF)
            for a, b, c, d in floor:
                self.assertLess(a, b)
                self.assertLess(c, d)
                for x, y in [
                    layout["stations"][k]
                    for k in ("hold_button_a", "hold_button_b", "plate_c")
                ]:
                    self.assertFalse(a < x < b and c < y < d)

    def test_no_solo_race_even_with_overlap_and_a_head_start(self):
        # Lower bound from the last possible plate contact to the nearest doorway point.
        for i in range(160):
            m = build(i)
            x, y, width = m["doors"]["gate_a"]
            self.assertGreaterEqual(min(button_distances(m)), value("button_distance"))
            for name in ("hold_button_a", "hold_button_b"):
                a, b = m["stations"][name]
                distance = dist((a, b), (x, min(y + width / 2, max(y - width / 2, b))))
                free = distance - WALL - PLATE * 2**0.5 - 2 * RADIUS
                self.assertGreater(
                    free / value("max_speed"), value("gate_close_s") + 0.10
                )

    def test_door_too_narrow(self):
        m = build(0)
        m["doors"]["gate_a"][2] = 0.49
        self.assertIn("door_too_narrow", faults(m))

    def test_object_out_of_bounds(self):
        m = build(1)
        m["stations"][GEMS[2]][1] = HALF + 0.1
        self.assertIn("object_out_of_bounds", faults(m))

    def test_objects_overlap(self):
        m = build(2)
        m["stations"][GEMS[1]] = m["stations"][GEMS[0]]
        self.assertIn("objects_overlap", faults(m))

    def test_button_too_close_to_gate(self):
        m = build(3)
        m["stations"]["hold_button_b"] = m["doors"]["gate_a"][:2]
        self.assertIn("button_too_close_to_gate", faults(m))

    def test_pool_blocks_partner_path(self):
        m = build(4)
        m["pools"]["water_pool"][2:] = [-HALF, HALF]
        self.assertIn("pool_blocks_partner_path", faults(m))

    def test_crate_unpushable_corner(self):
        m = build(5)
        m["stations"]["stone_crate"][1] = HALF - 0.23
        self.assertIn("crate_unpushable_corner", faults(m))

    def test_goo_moat_gap(self):
        m = build(6)
        m["pools"]["goo_pool"][2] += 0.87
        self.assertIn("goo_moat_gap", faults(m))

    def test_unreachable_objective_behind_locked_gate(self):
        m = build(7)
        m["stations"]["temple_lever"][0] = 13.8
        self.assertIn("unreachable_objective", faults(m))
