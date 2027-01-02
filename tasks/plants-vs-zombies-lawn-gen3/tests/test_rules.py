"""The rules without a simulator: sun, the cost of a plant, the shooters, the breach of the house, and the end."""

import unittest

from env.rules import Game

ENTRY = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.0, 5: 0.0}


def run(g, seconds, dt=0.01):
    for _ in range(int(round(seconds / dt))):
        g.tick(dt)


def names(g):
    return [e["event"] for e in g.events]


class Sun(unittest.TestCase):
    def test_sun_falls_every_ten_seconds_and_a_press_banks_it(self):
        g = Game(ENTRY)
        self.assertEqual(g.sun, 50)
        run(g, 9.9)
        self.assertEqual(g.waiting, 0)
        run(g, 0.2)
        self.assertEqual(g.waiting, 25)
        run(g, 10.0)
        self.assertEqual(g.waiting, 50)
        g.happen("pressed", button="sun")
        self.assertEqual((g.sun, g.waiting), (100, 0))
        self.assertEqual(names(g), ["pressed", "sun_collected"])


class Planting(unittest.TestCase):
    def test_a_plant_costs_100_sun_and_scores(self):
        g = Game(ENTRY)
        g.sun = 125
        g.happen("set_in_cell", pot="pot0", lane=3)
        self.assertEqual(g.sun, 25)
        self.assertEqual(g.score, 1)
        self.assertIn(3, g.shooter)
        self.assertEqual(names(g), ["planted"])

    def test_a_lifted_plant_stops_and_scores_once_when_set_again(self):
        g = Game(ENTRY)
        g.sun = 300
        g.happen("set_in_cell", pot="pot0", lane=3)
        g.happen("picked_up", pot="pot0")
        self.assertNotIn(3, g.shooter)
        self.assertIn("plant_lifted", names(g))
        g.happen("set_in_cell", pot="pot0", lane=3)
        self.assertIn(3, g.shooter)
        self.assertEqual(g.score, 1)

    def test_without_sun_the_plant_does_not_count(self):
        g = Game(ENTRY)
        g.happen("set_in_cell", pot="pot0", lane=2)
        self.assertEqual(names(g), ["planted_without_sun"])
        self.assertEqual(g.score, 0)
        self.assertNotIn(2, g.shooter)
        self.assertEqual(g.sun, 50)

    def test_sun_cost_off_lets_the_unpaid_plant_work(self):
        g = Game(ENTRY, off=("sun_cost",))
        g.happen("set_in_cell", pot="pot0", lane=2)
        self.assertEqual(names(g), ["planted_without_sun", "planted"])
        self.assertEqual(g.events[0]["rule_off"], "sun_cost")
        self.assertIn(2, g.shooter)
        self.assertEqual(g.score, 1)

    def test_one_plant_per_cell(self):
        g = Game(ENTRY)
        g.sun = 300
        g.happen("set_in_cell", pot="pot0", lane=1)
        g.happen("set_in_cell", pot="pot1", lane=1)
        self.assertEqual(names(g), ["planted", "placed_on_occupied"])
        self.assertEqual((g.sun, g.score), (200, 1))


class Attackers(unittest.TestCase):
    def test_ten_peas_defeat_an_attacker_in_28_5_s(self):
        g = Game({1: 0.0, 2: 1000.0, 3: 1000.0, 4: 1000.0, 5: 1000.0})
        g.sun = 100
        g.happen("set_in_cell", pot="pot0", lane=1)
        run(g, 28.4)
        self.assertNotIn(1, g.defeated)
        run(g, 0.2)
        self.assertIn(1, g.defeated)
        self.assertEqual(g.score, 2)

    def test_a_shooter_fires_only_once_its_attacker_is_on_the_lawn(self):
        g = Game({1: 20.0, 2: 1000.0, 3: 1000.0, 4: 1000.0, 5: 1000.0})
        g.sun = 100
        g.happen("set_in_cell", pot="pot0", lane=1)
        run(g, 20.0 + 28.4)
        self.assertNotIn(1, g.defeated)
        run(g, 0.3)
        self.assertIn(1, g.defeated)

    def test_reaching_the_house_ends_the_level_as_lost(self):
        g = Game({1: 0.0, 2: 1000.0, 3: 1000.0, 4: 1000.0, 5: 1000.0})
        run(g, g.walk_s - 0.1)
        self.assertFalse(g.over)
        run(g, 0.2)
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertEqual(names(g)[-2:], ["reached_house", "house_breached"])
        run(g, 5.0)                      # nothing happens after the end
        self.assertEqual(names(g)[-1], "house_breached")

    def test_house_breach_off_the_attacker_waits_and_can_still_be_defeated(self):
        g = Game({1: 0.0, 2: 1000.0, 3: 1000.0, 4: 1000.0, 5: 1000.0}, off=("house_breach",))
        run(g, g.walk_s + 1.0)
        self.assertFalse(g.over)
        self.assertIn("breach_ignored", names(g))
        g.sun = 100
        g.happen("set_in_cell", pot="pot0", lane=1)
        run(g, 28.6)
        self.assertIn(1, g.defeated)

    def test_level_won_when_all_five_are_defeated(self):
        g = Game(ENTRY)
        g.sun = 500
        for lane in range(1, 6):
            g.happen("set_in_cell", pot=f"pot{lane - 1}", lane=lane)
        run(g, 29.0)
        self.assertTrue(g.over and g.completed)
        self.assertEqual(names(g)[-1], "level_won")
        self.assertEqual(g.score, 10)

    def test_unknown_rule_raises(self):
        with self.assertRaises(ValueError):
            Game(ENTRY, off=("no_such_rule",))


if __name__ == "__main__":
    unittest.main()
