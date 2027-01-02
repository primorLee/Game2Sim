"""The detectors on their own, fed with motions whose result is known."""

import math
import unittest

from env.detect import Coverage, Held, Hits, Strikes, inside, lies_in, seen, to_water

G = 9.81


class Detectors(unittest.TestCase):
    def test_passing_through_is_not_placed(self):
        placed = Held(start_s=0.5)
        self.assertEqual([placed.step(0.1, True) for _ in range(4)], [None] * 4)
        self.assertIsNone(placed.step(0.1, False))
        self.assertEqual([placed.step(0.1, True) for _ in range(6)], [None] * 4 + ["began", None])

    def test_a_short_gap_does_not_end_it(self):
        held = Held(end_s=0.3)
        self.assertEqual(held.step(0.1, True), "began")
        self.assertEqual([held.step(0.1, on) for on in (False, False, True, False, False, False)], [None] * 5 + ["ended"])

    def drop(self, height, step_s, **more):
        """Lets an object fall and stop on the floor. Returns the hits."""
        hits, speed, found = Hits(step_s, least=0.5, **more), 0.0, []
        while speed**2 / (2 * G) < height:
            found.append(hits.step((0, 0, -speed), False))
            speed += G * step_s
        for _ in range(round(0.2 / step_s)):
            found.append(hits.step((0, 0, 0), True))
        return [hit for hit in found if hit]

    def test_a_fall_is_one_hit_of_the_right_size(self):
        for step_s in (0.002, 0.005, 0.01):
            hits = self.drop(0.5, step_s)
            self.assertEqual(len(hits), 1)
            self.assertAlmostEqual(hits[0], (2 * G * 0.5) ** 0.5, delta=2 * G * step_s)

    def test_falling_and_lying_still_are_no_hits(self):
        hits = Hits(0.005, least=0.05)
        self.assertFalse(any(hits.step((0, 0, -G * 0.005 * i), False) for i in range(100)))
        hits = Hits(0.005, least=0.05)
        self.assertFalse(any(hits.step((0, 0, 0), True) for _ in range(100)))

    def test_a_bounce_counts_only_with_turns(self):
        path = [((1, 0, 0), False)] * 5 + [((-1, 0, 0), True)] + [((-1, 0, 0), False)] * 10
        still = dict(gravity=(0, 0, 0))
        plain, turning = Hits(0.005, 0.5, **still), Hits(0.005, 0.5, turns=True, **still)
        self.assertEqual(sum(plain.step(*p) > 0 for p in path), 0)
        self.assertEqual([round(x, 6) for x in (turning.step(*p) for p in path) if x], [2.0])

    def test_moving_an_object_by_hand_is_no_hit_after_forget(self):
        hits = Hits(0.005, least=0.5)
        hits.step((3, 0, 0), True)
        hits.forget()
        self.assertFalse(any(hits.step((0, 0, 0), True) for _ in range(10)))

    def test_a_tool_has_to_come_off_between_blows(self):
        tool = Strikes(least_speed=1.0)
        self.assertFalse(tool.step(0.01, False, 2.0))
        self.assertTrue(tool.step(0.01, True, 0.1), "the contact has slowed it already")
        self.assertFalse(any(tool.step(0.01, True, 2.0) for _ in range(50)), "resting on it is one blow")
        for _ in range(20):
            tool.step(0.01, False, 0.5)
        self.assertFalse(tool.step(0.01, True, 0.5), "too slow")

    def test_a_cell_is_done_after_enough_time(self):
        wall = Coverage(["a", "b", "c", "d"], need_s=0.2)
        self.assertEqual(wall.step(0.1, ["a", "b"]), [])
        self.assertEqual(wall.step(0.1, ["a", "not a cell"]), ["a"])
        self.assertEqual(wall.step(0.1, ["a"]), [], "no cell counts twice")
        self.assertEqual(wall.step(0.1, ["c", "c"]), [], "two rays do not clean twice as fast")
        self.assertEqual(wall.share(), 0.25)

    def test_sight_ends_with_distance_angle_and_walls(self):
        look = dict(eye=(0, 0), facing=(1, 0), reach=5, half_angle_deg=45)
        self.assertTrue(seen(target=(3, 1), **look))
        self.assertFalse(seen(target=(6, 0), **look))
        self.assertFalse(seen(target=(1, 3), **look))
        self.assertFalse(seen(target=(-1, 0), **look))
        self.assertFalse(seen(target=(3, 1), blocked=True, **look))

    def test_inside(self):
        self.assertTrue(inside((1, 1), (0, 0), (2, 2)))
        self.assertFalse(inside((1, 3), (0, 0), (2, 2)))

    def test_a_plate_lies_in_its_slot_either_way_round(self):
        slot, far, turn = (0.5, 1.48, math.pi / 2), 0.07, math.radians(12)
        for heading in (math.pi / 2, -math.pi / 2, math.pi / 2 + 0.2, 5 * math.pi / 2):
            self.assertTrue(lies_in((0.45, 1.5, heading), slot, far, turn), heading)
        self.assertFalse(lies_in((0.5, 1.48, math.pi / 2 + 0.25), slot, far, turn))
        self.assertFalse(lies_in((0.5, 1.48, 0.0), slot, far, turn))
        self.assertFalse(lies_in((0.42, 1.48, math.pi / 2), slot, far, turn))

    def test_open_water_is_around_the_deck_and_where_a_part_is_gone(self):
        self.assertAlmostEqual(to_water((0, 0), 1.6), 1.6)
        self.assertAlmostEqual(to_water((1.5, 0), 1.6), 0.1)
        self.assertLess(to_water((1.7, 0), 1.6), 0)
        gone = [((0, 0), (1.6, 1.6))]
        self.assertAlmostEqual(to_water((-0.3, 0.5), 1.6, gone), 0.3)
        self.assertEqual(to_water((0.5, 0.5), 1.6, gone), 0)


if __name__ == "__main__":
    unittest.main()
