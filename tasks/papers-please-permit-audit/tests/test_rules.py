"""One test or more for every row of RULES.md, and the plans played by the rules alone."""

import unittest

from env import layout as lay
from env.papers import COUNTRIES, test_of
from env.rules import NUMBERS, Game

TODAY = "1984-03-14"


def traveller(**changed):
    passport = {"country": "BELMORA", "name": "ANNA ADLER", "number": "AB12345", "city": "TARSK", "expires": "1985-01-01"}
    permit = {"name": "ANNA ADLER", "number": "AB12345", "expires": "1984-04-01"}
    for key, value in changed.items():
        paper, field = key.split("_")
        (passport if paper == "passport" else permit)[field] = value
    return {"passport": passport, "permit": permit}


def play(people, stamps, off=(), today=TODAY):
    """Every traveller gets the stamps at the same place of the list."""
    game = Game(today, people, off)
    for colors in stamps:
        for color in colors:
            game.happen("stamped", color=color)
        reason = game.takes(True)
        game.happen("papers_refused", reason=reason) if reason else game.happen("handed_back")
    return game


class Papers(unittest.TestCase):
    def test_good_papers_may_enter(self):
        self.assertTrue(play([traveller()], [["green"]]).completed)

    def test_every_flaw_keeps_a_traveller_out(self):
        for flaw in ({"passport_expires": "1984-03-13"}, {"passport_city": "SELK"}, {"permit_expires": "1984-03-13"}, {"permit_number": "AB12346"}, {"permit_name": "ANNA DORN"}):
            self.assertFalse(play([traveller(**flaw)], [["green"]]).completed, flaw)
            self.assertTrue(play([traveller(**flaw)], [["red"]]).completed, flaw)

    def test_papers_are_good_on_their_last_day(self):
        self.assertTrue(play([traveller(passport_expires=TODAY, permit_expires=TODAY)], [["green"]]).completed)


class Judgement(unittest.TestCase):
    def test_turning_away_good_papers_is_a_citation(self):
        game = play([traveller()], [["red"]])
        self.assertEqual((game.citations, game.score, game.completed), (1, 0, False))
        self.assertTrue(play([traveller()], [["red"]], ["no_false_denial"]).completed)

    def test_red_overrules_green_in_any_order(self):
        for stamps in (["green", "red"], ["red", "green"]):
            self.assertFalse(play([traveller()], [stamps]).completed)
            self.assertTrue(play([traveller(permit_number="AB00000")], [stamps]).completed)
            self.assertTrue(play([traveller()], [stamps], ["red_overrules"]).completed)

    def test_nobody_leaves_without_a_stamp(self):
        game = play([traveller()], [[]])
        self.assertFalse(game.over)
        self.assertEqual(game.events[-1]["event"], "papers_refused")
        off = play([traveller()], [[]], ["visa_before_return"])
        self.assertTrue(off.completed)
        self.assertIn("handed_back_unstamped", [e["event"] for e in off.events])

    def test_a_missing_paper_is_refused(self):
        game = Game(TODAY, [traveller()])
        game.happen("stamped", color="green")
        self.assertEqual(game.takes(False), "a paper is missing")

    def test_pay_and_penalties(self):
        self.assertEqual([play([traveller()] * n, [["red"]] * n).score for n in range(1, 8)], [0, 0, -5, -10, -20, -35, -55])  # 0, 0, 5, 5, 10, 15, 20
        self.assertEqual(play([traveller()] * 5, [["green"]] * 5).score, 25)

    def test_one_citation_spoils_the_shift_and_does_not_end_it(self):
        game = play([traveller()] * 3, [["red"], ["green"], ["green"]])
        self.assertEqual((game.over, game.completed, game.right, game.events[-1]["event"]), (True, False, 2, "shift_over"))

    def test_the_clock_of_this_task(self):
        game = Game(TODAY, [traveller()])
        for _ in range(round(NUMBERS["longest_shift"][1] / 0.01)):
            game.tick(0.01)
        self.assertEqual((game.over, game.timed_out, game.completed, game.events[-1]["event"]), (True, True, False, "shift_too_long"))

    def test_an_unknown_rule(self):
        self.assertRaises(ValueError, Game, TODAY, [traveller()], ["no_such_rule"])


class PlansByTheRulesAlone(unittest.TestCase):
    """What each way of looking finds, on many seeds. No robot takes part."""

    def outcomes(self, choose, off=(), seeds=range(300)):
        won = 0
        for seed in seeds:
            plan = lay.layout_of(seed)
            won += play(plan["travellers"], [choose(t, plan["today"]) for t in plan["travellers"]], off, plan["today"]).completed
        return won

    def test_plans(self):
        from env.papers import wrong_with_passport, wrong_with_permit

        both = lambda t, day: ["red"] if test_of(t, day) else ["green"]
        top = lambda t, day: ["red"] if wrong_with_passport(t["passport"], day) else ["green"]
        below = lambda t, day: ["red"] if wrong_with_permit(t["passport"], t["permit"], day) else ["green"]
        self.assertEqual(self.outcomes(both), 300)
        self.assertEqual(self.outcomes(top), 0)
        self.assertEqual(self.outcomes(top, ["permit_must_agree"]), 300)
        for shortcut in (below, lambda t, day: ["red"], lambda t, day: ["green"], lambda t, day: ["green", "red"]):
            self.assertEqual(self.outcomes(shortcut), 0)
        self.assertEqual(self.outcomes(lambda t, day: ["red"], ["no_false_denial"]), 300)


class Layouts(unittest.TestCase):
    def test_no_layout_has_a_fault(self):
        for seed in range(300):
            self.assertEqual(lay.faults(lay.layout_of(seed)), [], seed)

    def test_at_least_two_travellers_have_a_flaw_that_only_the_permit_shows(self):
        for seed in range(300):
            flaws = [str(t["flaw"]) for t in lay.layout_of(seed)["travellers"]]
            self.assertGreaterEqual(sum(f.startswith("permit") for f in flaws), 2)
            self.assertGreaterEqual(sum(f.startswith("passport") for f in flaws), 1)
            self.assertGreaterEqual(flaws.count("None"), 1)

    def test_a_seed_repeats_and_seeds_differ(self):
        self.assertEqual(lay.layout_of(5), lay.layout_of(5))
        self.assertNotEqual(lay.layout_of(5), lay.layout_of(6))

    def test_no_city_has_two_countries(self):
        cities = [city for group in COUNTRIES.values() for city in group]
        self.assertEqual(len(cities), len(set(cities)))


if __name__ == "__main__":
    unittest.main()
