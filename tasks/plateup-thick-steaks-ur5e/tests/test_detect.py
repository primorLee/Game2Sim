"""The detectors on their own, fed with motions whose result is known."""

import math
import unittest

from env.detect import Dish, Flight, Held, Hob, lies_in, over, Scrub

DT = 0.01


def feed(detector, seconds, *facts):
    """Feeds the same facts for a while. Returns what was reported, without the silence."""
    told = [detector.step(DT, *facts) for _ in range(round(seconds / DT))]
    return [each for each in told if each]


class HeldTest(unittest.TestCase):
    def test_passing_through_does_not_count(self):
        held = Held(start_s=0.5)
        self.assertEqual(feed(held, 0.4, True) + feed(held, 0.1, False) + feed(held, 0.4, True), [])
        self.assertEqual(feed(held, 0.5, True), ["began"])

    def test_a_short_gap_does_not_end_it(self):
        held = Held(end_s=0.3)
        self.assertEqual(feed(held, 0.1, True), ["began"])
        self.assertEqual(feed(held, 0.2, False) + feed(held, 0.1, True) + feed(held, 0.2, False), [])
        self.assertEqual(feed(held, 0.2, False), ["ended"])


class HobTest(unittest.TestCase):
    def test_on_and_off_once_each(self):
        hob = Hob()
        self.assertEqual(feed(hob, 5, {2}), [[("on hob", 2)]])
        self.assertEqual(feed(hob, 5, set()), [[("off hob", 2)]])

    def test_a_touch_in_passing_does_not_count(self):
        hob = Hob()
        self.assertEqual(feed(hob, 0.05, {2}) + feed(hob, 1, set()), [])

    def test_a_hob_cooks_one_steak(self):
        hob = Hob()
        self.assertEqual(feed(hob, 1, {3}), [[("on hob", 3)]])
        self.assertEqual(feed(hob, 5, {1, 3}), [])
        self.assertEqual(feed(hob, 1, {1}), [[("off hob", 3)], [("on hob", 1)]])

    def test_a_hop_does_not_end_it(self):
        hob = Hob()
        feed(hob, 1, {0})
        self.assertEqual(feed(hob, 0.05, set()) + feed(hob, 1, {0}), [])


class FlightTest(unittest.TestCase):
    def test_a_throw_is_told_once_and_remembered(self):
        flight = Flight()
        self.assertEqual(feed(flight, 1, True, False), [])
        self.assertEqual(feed(flight, 0.4, False, False), [True])
        feed(flight, 5, False, True)
        self.assertTrue(flight.off)

    def test_setting_it_down_is_no_throw(self):
        flight = Flight()
        feed(flight, 1, True, False)
        self.assertEqual(feed(flight, 0.06, False, False) + feed(flight, 1, False, True), [])
        self.assertFalse(flight.off)

    def test_a_touch_does_not_forgive_a_throw_but_lifting_it_does(self):
        flight = Flight()
        feed(flight, 0.3, False, False)
        feed(flight, 2, True, True)  # pushed along the table
        self.assertTrue(flight.off)
        feed(flight, 0.2, True, False)
        self.assertTrue(flight.off)
        feed(flight, 0.2, True, False)
        self.assertFalse(flight.off)


class DishTest(unittest.TestCase):
    def served(self, **other):
        facts = {"table": 1, "still": True, "robot": False, "steaks": [2], "thrown": False, **other}
        return feed(Dish(), 3, *facts.values())

    def test_a_dish_that_is_put_down_is_served_once(self):
        self.assertEqual(self.served(), [(1, 2)])

    def test_what_is_not_served(self):
        for other in ({"table": None}, {"still": False}, {"robot": True}, {"steaks": []}, {"steaks": [0, 2]}, {"thrown": True}):
            with self.subTest(other):
                self.assertEqual(self.served(**other), [])

    def test_a_nudge_does_not_serve_it_again(self):
        dish = Dish()
        self.assertEqual(feed(dish, 1, 0, True, False, [1], False), [(0, 1)])
        self.assertEqual(feed(dish, 0.2, 0, False, False, [1], False) + feed(dish, 1, 0, True, False, [1], False), [])

    def test_a_refused_dish_has_to_be_lifted(self):
        dish = Dish()
        self.assertEqual(feed(dish, 1, 0, True, False, [1], False), [(0, 1)])
        self.assertEqual(feed(dish, 1, 0, True, True, [1], False) + feed(dish, 1, 0, True, False, [1], False), [])  # touched
        self.assertEqual(feed(dish, 0.05, None, True, False, [1], False) + feed(dish, 1, 0, True, False, [1], False), [])  # hopped
        feed(dish, 0.3, None, True, True, [1], False)
        self.assertEqual(feed(dish, 1, 0, True, False, [1], False), [(0, 1)])

    def test_the_other_table_counts_anew(self):
        dish = Dish()
        feed(dish, 1, 0, True, False, [1], False)
        feed(dish, 3, None, False, True, [1], False)
        self.assertEqual(feed(dish, 1, 1, True, False, [1], False), [(1, 1)])


class Places(unittest.TestCase):
    UP = (0.0, 0.0, 1.0)

    def test_lies_in(self):
        for steak, inside in (((0, 0, 0.025), True), ((0.06, 0, 0.025), True), ((0.1, 0, 0.025), False), ((0, 0, 0.07), False), ((0, 0, -0.02), False)):
            with self.subTest(steak):
                self.assertEqual(lies_in(steak, (0, 0, 0), self.UP, 0.09, 0.045), inside)

    def test_lies_in_a_leaning_dish(self):
        self.assertTrue(lies_in((0.025, 0, 0.0), (0, 0, 0), (1.0, 0.0, 0.0), 0.09, 0.045))

    def test_over(self):
        self.assertTrue(over((1.0, 0.1), (1.05, 0.1), (0.07, 0.05)))
        self.assertFalse(over((1.0, 0.16), (1.05, 0.1), (0.07, 0.05)))


class Scrubbing(unittest.TestCase):
    def told(self, seconds, dish=2, speed=0.1, scrub=None, still_every=None):
        scrub, told = scrub or Scrub(), []
        for k in range(round(seconds / 0.01)):
            told += scrub.step(0.01, dish, (speed * 0.01 * k, 0.0))
        return told

    def test_a_brush_that_moves_over_a_dish_scrubs_it(self):
        self.assertEqual(self.told(0.3), [("scrubbing", 2)])

    def test_a_brush_that_rests_does_not(self):
        self.assertEqual(self.told(2, speed=0.0) + self.told(2, speed=0.02), [])

    def test_a_brush_that_trembles_or_hops_now_and_then_does_not(self):
        for places in ([0.0003 * (k % 2) for k in range(300)], [0.0005 * (k // 19) for k in range(300)]):
            scrub = Scrub()
            self.assertEqual([event for at in places for event in scrub.step(0.01, 2, (at, 0.0))], [])

    def test_a_brush_that_goes_to_and_fro_scrubs_without_a_break(self):
        scrub = Scrub()
        self.assertEqual([event for k in range(300) for event in scrub.step(0.01, 2, (0.03 * math.sin(k * 0.05), 0.0))], [("scrubbing", 2)])

    def test_a_short_touch_does_not(self):
        self.assertEqual(self.told(0.08), [])

    def test_it_ends_when_the_brush_leaves(self):
        scrub = Scrub()
        self.told(1, scrub=scrub)
        self.assertEqual(self.told(0.15, dish=None, scrub=scrub), [])
        self.assertEqual(self.told(0.1, dish=None, scrub=scrub), [("scrubbing stopped", 2)])

    def test_from_one_dish_to_the_other(self):
        scrub = Scrub()
        self.assertEqual(self.told(1, scrub=scrub) + self.told(1, dish=3, scrub=scrub), [("scrubbing", 2), ("scrubbing stopped", 2), ("scrubbing", 3)])


if __name__ == "__main__":
    unittest.main()
