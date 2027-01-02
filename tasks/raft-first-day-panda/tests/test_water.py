"""The water, with a cup that is moved by hand. No simulator."""

import math
import unittest

from env.rules import Game
from env.scene import CUP_H, CUP_R, SEA, layout
from env.water import Water, places

DT = 0.02


class Cups(unittest.TestCase):
    def setUp(self):
        self.water = Water(places(layout(0)), Game().number)
        self.told = []

    def hold(self, x, y, z, tilt=0.0, seconds=1.0, lost=()):
        """Keeps the middle of the bottom of the cup at a place, leaning to +x by `tilt` in degrees."""
        t = math.radians(tilt)
        mouth = (x + CUP_H * math.sin(t), y, z + CUP_H * math.cos(t))
        for _ in range(round(seconds / DT)):
            self.told += [event for event, _ in self.water.step(DT, (x, y, z), mouth, lost)]

    def scoop(self):
        self.hold(3, 0, SEA - 0.2, seconds=0.5)
        self.hold(3, 0, 0.5, seconds=0.1)

    def over(self, target, tilt=130.0, seconds=1.0, **more):
        """Empties the cup with its lower lip over the middle of a target."""
        x, y = self.water.places[target][:2]
        t = math.radians(tilt)
        self.hold(x - CUP_H * math.sin(t) - CUP_R * math.cos(t), y, 0.9, tilt, seconds, **more)

    def stand(self, seconds):
        self.hold(*self.water.places["stand"], seconds=seconds)

    def test_it_fills_under_the_sea_in_a_third_of_a_second(self):
        self.hold(3, 0, SEA - 0.2, seconds=0.16)
        self.assertTrue(0.4 < self.water.cup < 0.65)
        self.hold(3, 0, SEA - 0.2, seconds=0.3)
        self.assertEqual((self.water.cup, self.water.kind), (1.0, "salt"))

    def test_it_stays_empty_over_the_sea_and_upside_down_in_it(self):
        self.hold(3, 0, SEA + 0.01)
        self.hold(3, 0, SEA - 0.1, tilt=180)
        self.assertEqual(self.water.cup, 0.0)

    def test_a_tilted_cup_holds_less(self):
        for tilt in (10, 30, 50):
            self.setUp()
            self.scoop()
            self.hold(3, 0, 0.5, tilt)
            self.assertAlmostEqual(self.water.cup, 1 - CUP_R * math.tan(math.radians(tilt)) / CUP_H)
        self.hold(3, 0, 0.5, 90)
        self.assertEqual(self.water.cup, 0.0)
        self.assertGreater(self.water.spilled, 0.5)

    def test_the_purifier_cleans_a_cup_and_gives_it_back(self):
        self.scoop()
        self.over("basin")
        self.assertEqual((round(self.water.basin, 6), self.water.cup), (1.0, 0.0))
        self.stand(17.0)
        self.assertEqual(self.water.cup, 0.0)
        self.assertTrue(0.9 < self.water.cleaned < 1)
        self.stand(4.0)
        self.assertEqual((round(self.water.cup, 6), self.water.kind, self.water.tank), (1.0, "fresh", 0.0))
        self.assertEqual(self.told, ["cup filled", "purifier starts", "water is clean", "cup of fresh water"])

    def test_the_clean_water_waits_for_the_cup(self):
        self.scoop()
        self.over("basin")
        self.hold(3, 0, 0.5, seconds=30)
        self.assertEqual((round(self.water.tank, 6), self.water.cup), (1.0, 0.0))
        self.stand(3.0)
        self.assertEqual(round(self.water.cup, 6), 1.0)

    def test_too_little_does_not_start_it_and_a_second_pour_does(self):
        self.scoop()
        self.hold(3, 0, 0.5, 50)
        self.over("basin")
        self.assertLess(self.water.basin, 0.7)
        self.assertNotIn("purifier starts", self.told)
        self.scoop()
        self.over("basin")
        self.assertIn("purifier starts", self.told)
        self.assertLessEqual(self.water.basin, 1.0)

    def drinks(self, lost=()):
        x, y = self.water.places["funnel"][:2]
        return [facts for _ in range(200) for event, facts in self.water.step(DT, (x, y, 2.0), (x, y, 2.0 + CUP_H), lost) if event == "drink"]

    def test_the_castaway_drinks_what_runs_into_the_canteen(self):
        self.water.cup = 1.0
        self.over("funnel", seconds=0.1)
        self.assertEqual(self.water.stream[0], "fresh")
        self.assertEqual(self.drinks(), [{"water": "fresh", "amount": 1.0}])

    def test_sea_water_in_the_canteen_is_salt(self):
        self.scoop()
        self.over("funnel", seconds=0.1)
        self.assertEqual(self.drinks(), [{"water": "salt", "amount": 1.0}])

    def test_fresh_water_that_meets_the_sea_is_salt(self):
        self.water.cup = 0.5
        self.scoop()
        self.assertEqual(self.water.kind, "salt")

    def test_beside_the_target_it_is_lost(self):
        self.water.cup = 1.0
        x, y, *_ = self.water.places["funnel"]
        self.hold(x, y + 0.3, 0.9, 130)
        self.assertEqual((self.water.canteen, self.water.spilled), (0.0, 1.0))

    def test_what_is_lost_takes_no_water(self):
        self.water.cup = 1.0
        self.over("funnel", lost={"grill"})
        self.assertEqual(self.water.canteen, 0.0)
        self.scoop()
        self.over("basin", lost={"purifier"})
        self.assertEqual(self.water.basin, 0.0)


if __name__ == "__main__":
    unittest.main()
