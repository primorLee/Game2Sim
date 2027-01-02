"""One test or more for every row of RULES.md, and the plans played by the rules alone."""

import random
import unittest

from env import layout as lay
from env.papers import CARD_FLAWS, COUNTRIES, HOME, PASSPORT_FLAWS, PERMIT_FLAWS, TODAY, UNKNOWN, test_of, wrong_with_paper, wrong_with_passport
from env.rules import NEEDED, NUMBERS, Game, penalty

DATE = TODAY.isoformat()
DAY = NUMBERS["day"][1]


def foreigner(**changed):
    passport = {"country": "KESTRIA", "name": "ANNA ADLER", "number": "AB12345", "city": "SELK", "born": "1950-05-05", "expires": "1985-01-01"}
    paper = {"kind": "permit", "name": "ANNA ADLER", "number": "AB12345", "expires": "1982-12-24"}
    return changes(passport, paper, changed)


def citizen(**changed):
    passport = {"country": HOME, "name": "ANNA ADLER", "number": "AB12345", "city": "TARSK", "born": "1950-05-05", "expires": "1985-01-01"}
    return changes(passport, {"kind": "card", "name": "ANNA ADLER", "born": "1950-05-05"}, changed)


def changes(passport, paper, changed):
    for key, value in changed.items():
        which, field = key.split("_")
        (passport if which == "passport" else paper)[field] = value
    return {"passport": passport, "paper": paper}


def play(people, stamps, off=(), each=10.0):
    """Every traveller is called, takes `each` seconds, and gets the stamps at the same place of the list. Then the clock runs to the end."""
    game = Game([*people, *[foreigner()] * 3], off)
    for colors in stamps:
        if not game.call():
            break
        run(game, each)
        for color in colors:
            game.happen("stamped", color=color)
        reason = game.takes(True)
        game.happen("papers_refused", reason=reason) if reason else game.happen("handed_back")
    return game


def run(game, seconds):
    for _ in range(round(seconds / 0.5)):
        game.tick(0.5)


def right(people, stamps, off=()):
    """Whether the first traveller was judged right."""
    return play(people, [stamps], off).right == 1


class Papers(unittest.TestCase):
    def test_good_papers_may_enter(self):
        for person in (foreigner(), citizen()):
            self.assertTrue(right([person], ["green"]))

    def test_every_flaw_keeps_a_traveller_out(self):
        wrong = [foreigner(**flaw) for flaw in ({"passport_expires": "1982-11-25"}, {"passport_city": "TARSK"}, {"passport_country": UNKNOWN[0]}, {"paper_expires": "1982-11-25"}, {"paper_number": "AB12346"}, {"paper_name": "ANNA DORN"}, {"paper_kind": "ticket"}, {"paper_kind": "card"})]
        wrong += [citizen(**flaw) for flaw in ({"paper_name": "ANNA DORN"}, {"paper_born": "1950-05-06"}, {"paper_kind": "ticket"}, {"paper_kind": "permit"})]
        for person in wrong:
            self.assertFalse(right([person], ["green"]), person)
            self.assertTrue(right([person], ["red"]), person)

    def test_papers_are_good_on_their_last_day(self):
        self.assertTrue(right([foreigner(passport_expires=DATE, paper_expires=DATE)], ["green"]))

    def test_with_the_rule_off_nobody_asks_for_the_second_paper(self):
        self.assertTrue(right([foreigner(paper_kind="ticket")], ["green"], ["second_paper_must_agree"]))
        self.assertFalse(right([foreigner(passport_expires="1982-11-25")], ["green"], ["second_paper_must_agree"]))
        self.assertTrue(right([foreigner(passport_expires="1982-11-25")], ["green"], ["passport_must_be_valid"]))


class Judgement(unittest.TestCase):
    def test_turning_away_good_papers_is_a_citation(self):
        game = play([foreigner()], [["red"]])
        self.assertEqual((game.citations, game.score), (1, 0))
        self.assertTrue(right([foreigner()], ["red"], ["no_false_denial"]))

    def test_red_overrules_green_in_any_order(self):
        for stamps in (["green", "red"], ["red", "green"]):
            self.assertFalse(right([foreigner()], stamps))
            self.assertTrue(right([foreigner(paper_number="AB00000")], stamps))
            self.assertTrue(right([foreigner()], stamps, ["red_overrules"]))

    def test_nobody_leaves_without_a_stamp(self):
        game = play([foreigner()], [[]])
        self.assertEqual((game.turn, game.events[-1]["event"]), (0, "papers_refused"))
        self.assertIn("handed_back_unstamped", [e["event"] for e in play([foreigner()], [[]], ["visa_before_return"]).events])

    def test_a_missing_paper_is_refused(self):
        game = Game([foreigner()])
        game.happen("stamped", color="green")
        self.assertEqual(game.takes(False), "a paper is missing")

    def test_pay_and_penalties(self):
        self.assertEqual([penalty(n) for n in range(1, 8)], [0, 0, 5, 5, 10, 15, 20])
        self.assertEqual([play([foreigner()] * n, [["red"]] * n).score for n in range(1, 8)], [0, 0, -5, -10, -20, -35, -55])
        self.assertEqual(play([foreigner()] * 5, [["green"]] * 5).score, 25)

    def test_an_unknown_rule(self):
        self.assertRaises(ValueError, Game, [foreigner()], ["no_such_rule"])


class TheDay(unittest.TestCase):
    def test_the_horn_calls_one_at_a_time(self):
        game = Game([foreigner()] * 3)
        self.assertTrue(game.call())
        self.assertFalse(game.call())
        game.happen("stamped", color="green")
        game.happen("handed_back")
        self.assertTrue(game.call())

    def test_the_clock_shows_6_to_18(self):
        game = Game([foreigner()])
        self.assertEqual(game.clock(), 6)
        run(game, DAY / 2)
        self.assertEqual(game.clock(), 12)
        run(game, DAY / 2)
        self.assertEqual((game.clock(), game.over, game.timed_out, game.events[-1]["event"]), (18, True, True, "day_over"))

    def test_the_last_traveller_is_finished_and_nobody_more_is_called(self):
        game = Game([foreigner()] * 3)
        run(game, DAY - 10)
        self.assertTrue(game.call())
        run(game, 20)
        self.assertEqual((game.over, game.closed), (False, True))
        game.happen("stamped", color="green")
        game.happen("handed_back")
        self.assertEqual((game.over, game.score, game.turn), (True, 5, 1))
        self.assertFalse(game.call())

    def test_the_last_traveller_cannot_take_for_ever(self):
        game = Game([foreigner()] * 3)
        game.call()
        run(game, DAY + NUMBERS["overtime"][1])
        self.assertEqual((game.over, game.completed, game.events[-1]["event"]), (True, False, "day_cut_off"))

    def test_a_robot_that_fails_does_not_win_whatever_it_has_earned(self):
        game = play([foreigner()] * 12, [["green"]] * 11)
        self.assertEqual((game.over, game.score), (False, 55))
        game.end("robot_failed", reason="out of reach")
        self.assertEqual((game.over, game.completed, game.timed_out), (True, False, False))

    def test_the_day_has_to_pay_for_rent_food_and_heat(self):
        self.assertEqual(NEEDED, 50)
        for good, bad, wins in ((9, 0, False), (10, 0, True), (10, 2, True), (10, 3, False), (11, 3, True), (11, 4, False), (12, 4, True)):
            game = play([foreigner()] * (good + bad), [["red"]] * bad + [["green"]] * good)
            run(game, DAY)
            self.assertEqual((game.over, game.completed), (True, wins), (good, bad))

    def test_a_slow_robot_gets_a_longer_day(self):
        game = Game([foreigner()], pace=1.3)
        run(game, DAY)
        self.assertFalse(game.over)
        run(game, 0.3 * DAY)
        self.assertTrue(game.over)


class PlansByTheRulesAlone(unittest.TestCase):
    """What each way of looking finds, on many seeds. No robot takes part. The times for one traveller are those of the robot, a little too short."""

    def won(self, choose, each, off=(), seeds=range(200)):
        days = []
        for seed in seeds:
            people = lay.layout_of(seed)["travellers"]
            game = play(people, [choose(t) for t in people], off, each)
            run(game, DAY)
            days.append(game.completed)
        return sum(days)

    def test_plans(self):
        both = lambda t: ["red"] if test_of(t, DATE) else ["green"]
        top = lambda t: ["red"] if wrong_with_passport(t["passport"], DATE) else ["green"]
        below = lambda t: ["red"] if wrong_with_paper(t["passport"], t["paper"], DATE) else ["green"]
        for each in (32, 40):  # ten travellers are enough
            self.assertEqual(self.won(both, each), 200)
        for each in (24, 28):
            self.assertEqual(self.won(top, each), 0)
            self.assertEqual(self.won(top, each, ["second_paper_must_agree"]), 200)
            for shortcut in (lambda t: ["red"], lambda t: ["green"], lambda t: ["green", "red"]):
                self.assertEqual(self.won(shortcut, each), 0)
            self.assertEqual(self.won(lambda t: ["red"], each, ["no_false_denial"]), 200)
        self.assertEqual(self.won(below, 35), 0)  # three bad passports are one more than the day forgives. With 14 travellers they would be forgiven, and 35 s are enough for 13

    def test_who_leaves_out_one_kind_of_second_paper_wins_about_half_of_the_days(self):
        """A citizen's ID card, or the papers of foreigners. Who does not lift a passport is faster, so these two get more travellers than the others."""
        for home, least, most in ((True, 0.30, 0.50), (False, 0.50, 0.70)):
            forgets = lambda t: ["red"] if test_of(t, DATE) and ((t["passport"]["country"] == HOME) != home or wrong_with_passport(t["passport"], DATE)) else ["green"]
            share = self.won(forgets, 29, seeds=range(600)) / 600
            self.assertTrue(least < share < most, (home, share))


class Layouts(unittest.TestCase):
    def test_no_layout_has_a_fault(self):
        for seed in range(400):
            self.assertEqual(lay.faults(lay.layout_of(seed)), [], seed)

    def test_about_half_of_the_second_papers_are_wrong(self):
        flaws = [t["flaw"] for seed in range(400) for t in lay.layout_of(seed)["travellers"]]
        below = [f for f in flaws if f not in PASSPORT_FLAWS]
        self.assertAlmostEqual(sum(f is not None for f in below) / len(below), 0.5, delta=0.02)
        self.assertEqual(set(below), {None, *PERMIT_FLAWS, *CARD_FLAWS})
        self.assertEqual({f for f in flaws if f in PASSPORT_FLAWS}, set(PASSPORT_FLAWS))

    def test_blind_wins_finds_the_lines_that_forgive_too_much(self):
        line = lambda *flaws, home=(): [{"flaw": f, "passport": {"country": HOME if i in home else "KESTRIA"}} for i, f in enumerate(flaws)]
        self.assertTrue(lay.blind_wins(line(*[None] * 10, *["permit_name"] * 20)))
        self.assertTrue(lay.blind_wins(line(*["permit_name"] * 10, *[None] * 20)))
        self.assertFalse(lay.blind_wins(line(*[None, "permit_name"] * 15)))
        self.assertTrue(lay.blind_wins(line(*[None, "permit_name"] * 15, home=range(0, 30, 2))))  # all the citizens are honest, and no foreigner is

    def test_a_seed_repeats_and_seeds_differ(self):
        self.assertEqual(lay.layout_of(5), lay.layout_of(5))
        self.assertNotEqual(lay.layout_of(5), lay.layout_of(6))

    def test_no_city_has_two_countries(self):
        cities = [city for group in COUNTRIES.values() for city in group]
        self.assertEqual(len(cities), len(set(cities)))
        self.assertFalse(set(UNKNOWN) & set(COUNTRIES))

    def test_the_line_is_longer_than_the_day(self):
        self.assertGreater(lay.TRAVELLERS * 20, DAY)  # nobody gets a traveller through in 20 s


class Guessing(unittest.TestCase):
    def test_a_coin_wins_about_one_day_in_six(self):
        """Nobody lifts a passport. The bad passports are always found, a coin decides the rest, and the guesser stops at 50 credits."""
        won, days = 0, 3000
        for seed in range(days):
            coin, money, wrong = random.Random(f"coin {seed}"), 0, 0
            for t in lay.layout_of(seed)["travellers"][:17]:
                if t["flaw"] in PASSPORT_FLAWS or coin.random() < 0.5:
                    money += 5
                else:
                    wrong += 1
                    money -= penalty(wrong)
                if money >= NEEDED:
                    won += 1
                    break
        self.assertTrue(0.14 < won / days < 0.20, won / days)


if __name__ == "__main__":
    unittest.main()
