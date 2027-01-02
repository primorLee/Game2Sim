"""The rules on their own, without a simulator. Run from the task folder: python -m unittest discover -s tests -t ."""

import unittest

from env.rules import NUMBERS, RULES, Game

ORDER = ["bun", "patty", "cheese", "tomato"]


def cook(g, seconds, food="patty", dt=0.01):
    for _ in range(int(round(seconds / dt))):
        g.tick(dt, [food])


def plate(g, items):
    for f in items:
        g.happen("picked_up", food=f)
        g.happen("placed_on_tray", food=f)


class Cooking(unittest.TestCase):
    def test_cold_griddle_does_not_cook(self):
        g = Game(ORDER)
        cook(g, 100)
        self.assertEqual(g.doneness["patty"], "raw")

    def test_stove_button_toggles(self):
        g = Game(ORDER)
        g.happen("pressed", button="stove")
        self.assertTrue(g.stove_on)
        g.happen("pressed", button="stove")
        self.assertFalse(g.stove_on)

    def test_cooks_then_burns_and_ends(self):
        g = Game(ORDER)
        g.happen("pressed", button="stove")
        cook(g, NUMBERS["cook_s"][1] - 0.05)
        self.assertEqual(g.doneness["patty"], "raw")
        cook(g, 0.1)
        self.assertEqual(g.doneness["patty"], "cooked")
        self.assertEqual(g.score, 1)
        cook(g, NUMBERS["burn_s"][1] - NUMBERS["cook_s"][1])
        self.assertTrue(g.over)
        self.assertFalse(g.completed)
        self.assertEqual(g.reason, "patty_burnt")

    def test_heat_adds_up_over_two_visits(self):
        g = Game(ORDER)
        g.happen("pressed", button="stove")
        cook(g, 15)
        for _ in range(500):
            g.tick(0.01, [])
        cook(g, 11)
        self.assertEqual(g.doneness["patty"], "cooked")

    def test_burning_off(self):
        g = Game(ORDER, off=["food_burns"])
        g.happen("pressed", button="stove")
        cook(g, 200)
        self.assertFalse(g.over)
        self.assertEqual(g.doneness["patty"], "cooked")
        self.assertIn("burn_skipped", [e["event"] for e in g.events])

    def test_switch_off(self):
        g = Game(ORDER, off=["stove_needs_switch"])
        cook(g, 30)
        self.assertEqual(g.doneness["patty"], "cooked")

    def test_other_food_heats_but_does_not_score(self):
        g = Game(ORDER)
        g.happen("pressed", button="stove")
        cook(g, 60, food="cheese")
        self.assertEqual(g.score, 0)
        self.assertFalse(g.over)


class Serving(unittest.TestCase):
    def cooked_game(self, off=()):
        g = Game(ORDER, off=off)
        g.happen("pressed", button="stove")
        cook(g, 30)
        return g

    def test_full_order_wins_with_six_points(self):
        g = self.cooked_game()
        plate(g, ORDER)
        g.happen("pressed", button="bell")
        self.assertTrue(g.completed)
        self.assertEqual(g.score, 6)
        self.assertEqual(g.reason, "order_accepted")

    def test_raw_patty_rejected(self):
        g = Game(ORDER)
        plate(g, ORDER)
        g.happen("pressed", button="bell")
        self.assertFalse(g.completed)
        self.assertEqual(g.reason, "order_rejected")
        self.assertEqual(g.score, 4)

    def test_raw_accepted_when_rule_off(self):
        g = Game(ORDER, off=["raw_rejected"])
        plate(g, ORDER)
        g.happen("pressed", button="bell")
        self.assertTrue(g.completed)
        self.assertIn("served_raw", [e["event"] for e in g.events])

    def test_missing_item_rejected(self):
        g = self.cooked_game()
        plate(g, ORDER[:3])
        g.happen("pressed", button="bell")
        self.assertEqual(g.reason, "order_rejected")

    def test_extra_item_rejected_and_not_scored(self):
        g = self.cooked_game()
        plate(g, ORDER + ["onion"])
        self.assertEqual(g.score, 5)
        g.happen("pressed", button="bell")
        self.assertEqual(g.reason, "order_rejected")

    def test_taken_off_tray_counts_once_and_must_return(self):
        g = self.cooked_game()
        plate(g, ORDER)
        g.happen("taken_off_tray", food="bun")
        plate(g, ["bun"])
        self.assertEqual(g.score, 5)
        g.happen("taken_off_tray", food="cheese")
        g.happen("pressed", button="bell")
        self.assertEqual(g.reason, "order_rejected")

    def test_patience_times_out(self):
        g = Game(ORDER)
        for _ in range(int(NUMBERS["patience_s"][1] / 0.01) + 5):
            g.tick(0.01)
        self.assertTrue(g.over and g.timed_out)
        self.assertEqual(g.reason, "customer_left")
        self.assertEqual(g.events[-1]["event"], "customer_left")

    def test_no_events_after_end(self):
        g = Game(ORDER)
        plate(g, ORDER)
        g.happen("pressed", button="bell")
        n = len(g.events)
        g.happen("placed_on_tray", food="onion")
        g.tick(0.01, ["patty"])
        self.assertEqual(len(g.events), n)

    def test_bell_after_patience_is_too_late(self):
        g = Game(ORDER, off=["raw_rejected"])
        plate(g, ORDER)
        for _ in range(int(NUMBERS["patience_s"][1] / 0.01)):
            g.tick(0.01)
        g.happen("pressed", button="bell")
        self.assertEqual(g.reason, "customer_left")
        self.assertFalse(g.completed)

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            Game(ORDER, off=["no_such_rule"])

    def test_every_rule_documented(self):
        for name, text in RULES.items():
            self.assertTrue(text)
        for name, (_, here, unit, source) in NUMBERS.items():
            self.assertTrue(source.startswith(("source", "own choice")))


if __name__ == "__main__":
    unittest.main()
