"""The rules on their own. No robot, no scene, no simulator."""

import unittest

from env.rules import NUMBERS, RULES, SCALE, START, TILES, Game


def after(game, seconds, dt=0.1):
    for _ in range(round(seconds / dt)):
        game.tick(dt)
    return game


def fed(off=(), **start):
    """A castaway who needs nothing for a while, for the tests of the other rules."""
    return Game(off, {**START, "thirst": 100.0, "hunger": 100.0, **start})


def armour(game, tile, plate=1):
    game.happen("plate laid", tile=tile, plate=plate)
    for nail in "ab":
        game.happen("nail in", plate=plate, nail=nail)


def told(game):
    return [event["event"] for event in game.events]


class Shark(unittest.TestCase):
    def test_it_bites_through_the_first_foundation_it_likes(self):
        game = after(fed(bites=("bench", "grill", "spare", "purifier")), 181)
        self.assertEqual(game.bitten, "bench")
        self.assertFalse(game.lost)
        after(game, 12.1)
        self.assertEqual((game.lost, game.bitten), ({"bench"}, None))

    def test_the_next_attack_takes_the_next_foundation(self):
        game = after(fed(bites=("bench", "grill", "spare", "purifier")), 372.3)
        self.assertEqual(game.lost, {"bench", "grill"})

    def test_it_passes_over_armor(self):
        game = fed(bites=("bench", "grill", "spare", "purifier"))
        armour(game, "bench")
        self.assertEqual(after(game, 192.3).lost, {"grill"})

    def test_armor_that_is_finished_in_time_stops_a_bite(self):
        game = after(fed(bites=("bench", "grill", "spare", "purifier")), 185)
        self.assertEqual(game.bitten, "bench")
        armour(game, "bench")
        self.assertIsNone(game.bitten)
        self.assertFalse(after(game, 20).lost)

    def test_with_armor_everywhere_it_goes_away(self):
        game = fed()
        for plate, tile in enumerate(TILES):
            armour(game, tile, plate)
        self.assertFalse(after(game, 200).lost)
        self.assertIn("shark finds only armor", told(game))

    def test_switched_off_it_bites_and_nothing_breaks(self):
        game = after(fed(["shark"]), 400)
        self.assertFalse(game.lost)
        self.assertEqual(told(game).count("shark bites"), 2)

    def test_what_is_on_a_lost_foundation_is_lost(self):
        game = fed(bites=("grill", "bench", "spare", "purifier"))
        game.happen("plate laid", tile="grill", plate=1)
        game.happen("barrel in")
        game.happen("potato on grill")
        after(game, 192.3)
        self.assertEqual((game.potato, game.laid, game.grilling), ("lost", {}, False))


class Armor(unittest.TestCase):
    def test_a_plate_with_two_nails_is_one_point(self):
        game = Game()
        game.happen("plate laid", tile="grill", plate=2)
        game.happen("nail in", plate=2, nail="a")
        self.assertFalse(game.armoured)
        game.happen("nail in", plate=2, nail="b")
        self.assertEqual((game.armoured, game.score), ({"grill"}, 1))

    def test_a_loose_plate_stops_nothing(self):
        game = fed(bites=("grill", "bench", "spare", "purifier"))
        game.happen("plate laid", tile="grill", plate=1)
        self.assertEqual(after(game, 192.3).lost, {"grill"})

    def test_with_nails_off_the_plate_is_enough(self):
        game = Game(["nails"])
        game.happen("plate laid", tile="grill", plate=1)
        self.assertEqual(game.armoured, {"grill"})

    def test_nails_that_are_driven_in_on_the_bench_hold_nothing(self):
        game = Game()
        for nail in "ab":
            game.happen("nail in", plate=1, nail=nail)
        game.happen("plate laid", tile="grill", plate=1)
        self.assertFalse(game.armoured)

    def test_a_plate_that_moves_away_loses_its_nails(self):
        game = Game()
        game.happen("plate laid", tile="grill", plate=1)
        game.happen("nail in", plate=1, nail="a")
        game.happen("plate moved", tile="grill", plate=1)
        game.happen("plate laid", tile="spare", plate=1)
        game.happen("nail in", plate=1, nail="b")
        self.assertFalse(game.armoured)

    def test_armor_stays(self):
        game = Game()
        armour(game, "grill")
        game.happen("plate moved", tile="grill", plate=1)
        self.assertEqual(game.armoured, {"grill"})


class Needs(unittest.TestCase):
    def test_thirst_and_hunger_end_the_day(self):
        for need, end in (("thirst", "died of thirst"), ("hunger", "died of hunger")):
            game = fed(**{need: 10.0})
            seconds = 10.0 / 100 * game.number[need]
            after(game, seconds - 0.5)
            self.assertFalse(game.over)
            after(game, 1.0)
            self.assertTrue(game.over and not game.completed and not game.timed_out)
            self.assertEqual(game.events[-1]["event"], end)
            self.assertTrue(game.events[-1]["why"])

    def test_with_thirst_off_nobody_gets_thirsty(self):
        self.assertEqual(after(Game(["thirst"]), 100).thirst, START["thirst"])

    def test_a_cup_of_fresh_water_helps_and_counts(self):
        game = Game()
        game.happen("drink", water="fresh", amount=0.8)
        self.assertEqual((game.thirst, game.score, game.cups), (START["thirst"] + game.number["cup"], 1, 1))

    def test_a_sip_gives_its_share_and_no_point(self):
        game = Game()
        game.happen("drink", water="fresh", amount=0.5)
        self.assertEqual((game.thirst, game.score), (START["thirst"] + 0.5 * game.number["cup"], 0))

    def test_salt_water_makes_it_worse(self):
        game = Game()
        game.happen("drink", water="salt", amount=1.0)
        self.assertEqual((game.thirst, game.score), (START["thirst"] - game.number["salt"], 0))

    def test_nobody_gets_fuller_than_full(self):
        game = fed()
        game.happen("drink", water="fresh", amount=1.0)
        self.assertEqual(game.thirst, 100.0)

    def test_three_cups_do_not_last_until_the_sunset_and_four_do(self):
        from env.scene import layout

        needed = 100.0 * NUMBERS["day"][1] / NUMBERS["thirst"][1]
        for seed in range(200):
            first = layout(seed)["thirst"]
            self.assertLess(first + 3 * NUMBERS["cup"][1], needed)
            self.assertGreater(first + 4 * NUMBERS["cup"][1], needed + 5)


class Food(unittest.TestCase):
    def potato(self):
        game = fed(hunger=40.0)
        game.happen("barrel in")
        return game

    def test_the_whole_way_gives_three_points(self):
        game = self.potato()
        self.assertEqual((game.potato, game.score), ("raw", 1))
        game.happen("potato on grill")
        after(game, game.number["cook"] + 0.2)
        self.assertEqual((game.potato, game.score), ("cooked", 2))
        game.happen("potato off grill")
        before = game.hunger
        game.happen("potato on dish")
        self.assertEqual((game.potato, game.score, game.hunger), ("eaten", 3, before + game.number["meal"]))

    def test_a_raw_potato_gives_nothing(self):
        game = self.potato()
        game.happen("potato on dish")
        self.assertEqual((game.potato, game.score), ("raw", 1))

    def test_it_cooks_only_on_the_grill(self):
        game = self.potato()
        game.happen("potato on grill")
        after(game, 10)
        game.happen("potato off grill")
        after(game, 60)
        self.assertEqual(game.potato, "raw")

    def test_one_barrel_counts(self):
        game = self.potato()
        game.happen("barrel in")
        self.assertEqual(game.score, 1)


class Day(unittest.TestCase):
    def test_the_sunset_completes_it(self):
        game = after(fed(["shark"]), 479.5)
        self.assertFalse(game.over)
        after(game, 1)
        self.assertTrue(game.completed and not game.timed_out)
        self.assertEqual((game.events[-1]["event"], game.score), ("sunset", 1))

    def test_who_falls_in_has_lost(self):
        game = Game()
        game.happen("overboard")
        self.assertTrue(game.over and not game.completed)
        game.happen("drink", water="fresh", amount=1.0)
        self.assertEqual(game.score, 0)

    def test_one_factor_shortens_all_times(self):
        for name, (theirs, ours, unit, _) in NUMBERS.items():
            if unit == "s" and theirs is not None:
                self.assertAlmostEqual(ours, theirs * SCALE, msg=name)

    def test_what_sinks_is_remembered(self):
        game = Game()
        game.happen("sank", thing="hammer")
        self.assertEqual(game.sunk, {"hammer"})

    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            Game(off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            Game(off=["a rule that does not exist"])


if __name__ == "__main__":
    unittest.main()
