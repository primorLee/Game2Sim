"""The rules alone, without a simulator. One test or more per rule of env/rules.py."""

import unittest

from env.rules import NUMBERS, RULES, Game
from env.trial import game_parts

RIGHT = {n: p["goes_to"] for n, p in game_parts().items()}


def play(where, off=()):
    """Delivers every part into where[part], in the order of `where`, as the detectors would report it."""
    g = Game(game_parts(), off)
    for part, rec in where.items():
        g.tick(10.0)
        g.happen("picked_up", part=part)
        g.happen("delivered", part=part, receptacle=rec)
    return g


def names(g):
    return [e["event"] for e in g.events]


class Rules(unittest.TestCase):
    def test_every_number_has_an_origin(self):
        for name, (_, here, unit, origin) in NUMBERS.items():
            self.assertTrue(unit and origin.split(":")[0] in ("source", "own choice"), name)

    def test_right_sorting_completes_with_full_credits(self):
        g = play(RIGHT)
        self.assertTrue(g.completed)
        self.assertEqual(g.credits, g.total_value)
        self.assertEqual(g.score, 7)
        self.assertEqual(names(g)[-3:], ["section_cleared", "contract_met", "shift_complete"])

    def test_fuel_tank_in_the_furnace_explodes(self):
        where = dict(RIGHT, fuel_tank="furnace")
        g = play(where)
        self.assertFalse(g.completed)
        self.assertEqual(g.reason, "explosion")
        self.assertIn("exploded", names(g))

    def test_volatile_explodes_off_lets_the_losing_sort_complete(self):
        g = play(dict(RIGHT, fuel_tank="furnace"), off=("volatile_explodes",))
        self.assertTrue(g.completed)
        self.assertIn("explosion_skipped", names(g))
        self.assertIn("wrong_receptacle", names(g))
        self.assertEqual(g.credits, g.total_value - 250)

    def test_fuel_tank_in_the_processor_does_not_explode_but_earns_nothing(self):
        g = play(dict(RIGHT, fuel_tank="processor"))
        self.assertNotIn("exploded", names(g))
        self.assertIn("destroyed", names(g))
        self.assertTrue(g.completed)        # 85 % of the value is still above the quota

    def test_wrong_receptacle_earns_nothing(self):
        g = play({"aluminium_panel": "processor"})
        self.assertEqual(g.credits, 0)
        self.assertEqual(g.destroyed_value, 150)
        self.assertIn("wrong_receptacle", names(g))

    def test_everything_into_one_receptacle_misses_the_quota(self):
        g = play({n: "processor" for n in RIGHT})
        self.assertFalse(g.completed)
        self.assertEqual(g.reason, "quota_missed")
        self.assertEqual(g.credits, 700)

    def test_wrong_receptacle_no_credit_off_lets_the_shortcut_complete(self):
        g = play({n: "processor" for n in RIGHT}, off=("wrong_receptacle_no_credit",))
        self.assertTrue(g.completed)
        self.assertIn("wrong_receptacle", names(g))

    def test_quota_off_accepts_any_cleared_section(self):
        g = play({n: "processor" for n in RIGHT}, off=("quota",))
        self.assertTrue(g.completed)

    def test_shift_ends_after_fifteen_minutes(self):
        g = Game(game_parts())
        for _ in range(899):
            g.tick(1.0)
        self.assertFalse(g.over)
        g.tick(1.0)
        self.assertTrue(g.timed_out and not g.completed)
        self.assertEqual(g.reason, "shift_over")

    def test_shift_timer_off(self):
        g = Game(game_parts(), off=("shift_timer",))
        for _ in range(1000):
            g.tick(1.0)
        self.assertFalse(g.over)

    def test_a_part_counts_once(self):
        g = Game(game_parts())
        g.happen("delivered", part="hull_plate", receptacle="processor")
        g.happen("delivered", part="hull_plate", receptacle="processor")
        self.assertEqual(g.credits, 300)

    def test_no_events_after_the_end(self):
        g = play(dict(RIGHT, fuel_tank="furnace"))
        n = len(g.events)
        g.happen("delivered", part="computer", receptacle="barge")
        self.assertEqual(len(g.events), n)

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            Game(game_parts(), off=("no_such_rule",))
        self.assertEqual(set(RULES), {"volatile_explodes", "wrong_receptacle_no_credit", "quota", "shift_timer"})


if __name__ == "__main__":
    unittest.main()
