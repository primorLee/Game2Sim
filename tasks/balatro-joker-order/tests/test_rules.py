"""One test for each rule of RULES.md, and the plans played by the rules alone."""

import unittest

from env import layout as L
from env.rules import NUMBERS, RULES, Game, contains, evaluate, score
from env.trial import describe

KKK = ["KS", "KH", "KD"]


def game(off=(), goal=3000):
    return Game(KKK + ["2S", "4H", "7D", "9C", "AS"], ["trio", "zany", "joker"], ["KC"], goal, off)


def lay(g, jokers, cards):
    for k, j in enumerate(jokers):
        g.happen("lies_in_slot", item=j, row="jokers", slot=k)
    for k, c in enumerate(cards):
        g.happen("lies_in_slot", item=c, row="play", slot=k)


def names(g):
    return [e["event"] for e in g.events]


class Rules(unittest.TestCase):
    def test_poker_hands(self):
        for cards, name, scoring in (
            ("2S", "high card", 1), ("2S AH 9D", "high card", 1), ("2S 2H 9D", "pair", 2), ("2S 2H 9D 9S KC", "two pair", 4),
            ("2S 2H 2D 9S", "three of a kind", 3), ("10S JH QD KS AC", "straight", 5), ("AS 2H 3D 4S 5C", "straight", 5), ("QS KH AD 2S 3C", "high card", 1),
            ("2S 5S 9S JS KS", "flush", 5), ("2S 2H 2D 9S 9H", "full house", 5), ("2S 2H 2D 2C 9H", "four of a kind", 4), ("5S 6S 7S 8S 9S", "straight flush", 5)):
            got, of = evaluate(cards.split())
            self.assertEqual((got, len(of)), (name, scoring), cards)
        self.assertEqual(evaluate(["2S", "AH", "9D"])[1], ["AH"])
        self.assertEqual(evaluate(["2S", "3S", "4S", "5S"])[0], "high card")      # a flush needs five

    def test_chips_of_cards_and_hands(self):
        self.assertEqual(score(["KS", "KH", "KD"], [])[:2], (60, 3))
        self.assertEqual(score(["AS", "AH", "2D"], [])[:2], (32, 2))               # the 2 does not score
        self.assertEqual(score(["KS", "KH", "KD", "KC"], [])[:2], (100, 7))

    def test_three_of_a_kind_contains_a_pair(self):
        self.assertTrue(contains(KKK, "pair"))
        self.assertFalse(contains(["KS", "KH"], "three of a kind"))
        self.assertEqual(score(KKK, ["jolly", "duo"])[:2], (60, 22))

    def test_a_joker_without_its_hand_does_nothing(self):
        self.assertEqual(score(["KS", "KH"], ["zany", "trio", "joker"])[:2], (30, 6))

    def test_jokers_act_from_left_to_right(self):
        self.assertEqual(score(KKK, ["zany", "joker", "trio"])[:2], (60, 57))
        self.assertEqual(score(KKK, ["zany", "trio", "joker"])[:2], (60, 49))
        self.assertEqual(score(KKK, ["trio", "zany", "joker"])[:2], (60, 25))

    def test_without_the_tested_rule_the_order_does_not_matter(self):
        for row in (["zany", "joker", "trio"], ["zany", "trio", "joker"], ["trio", "zany", "joker"]):
            self.assertEqual(score(KKK, row, left_to_right=False)[:2], (60, 57))

    def test_the_hand_beats_or_misses_the_blind(self):
        for row, off, won in ((["zany", "joker", "trio"], (), True), (["trio", "zany", "joker"], (), False), (["trio", "zany", "joker"], ("left_to_right",), True)):
            g = game(off)
            lay(g, row, KKK)
            g.happen("play_pressed")
            self.assertEqual((g.over, g.completed), (True, won))
            self.assertEqual(g.reason, "blind_beaten" if won else "blind_missed")
            self.assertEqual(names(g).count("card_scored") + names(g).count("joker_scored"), 6)

    def test_a_discarded_card_ends_the_round(self):
        g = game()
        lay(g, [], KKK + ["KC"])
        self.assertEqual((g.over, g.completed, g.reason), (True, False, "played_discarded_card"))
        g = game(["hand_only"])
        lay(g, [], KKK + ["KC"])
        self.assertFalse(g.over)
        self.assertIn("played_discarded_card", names(g))

    def test_nothing_to_play_is_refused_and_costs_no_hand(self):
        g = game()
        g.happen("play_pressed")
        self.assertEqual((names(g), g.hands_left, g.over), (["refused"], 1, False))

    def test_cards_and_jokers_have_their_own_places(self):
        g = game()
        g.happen("lies_in_slot", item="KS", row="jokers", slot=0)
        g.happen("lies_in_slot", item="trio", row="play", slot=0)
        self.assertEqual((names(g), g.play[0], g.row[0]), (["refused", "refused"], None, None))

    def test_a_card_can_be_taken_back(self):
        g = game()
        lay(g, ["trio"], ["KS"])
        g.happen("left_slot", item="trio", row="jokers", slot=0)
        self.assertEqual((g.row[0], g.play[0], names(g)[-1]), (None, "KS", "taken_back"))

    def test_the_clock_is_a_timeout(self):
        g = game()
        for _ in range(601):
            g.tick(1.0)
        self.assertTrue(g.timed_out and g.over and not g.completed)
        self.assertEqual(g.seconds, NUMBERS["round_s"][1])

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            game(["no_such_rule"])
        self.assertIn("left_to_right", RULES)


class PlansByTheRulesAlone(unittest.TestCase):
    def play(self, lay_, row, cards, off=()):
        g = Game(lay_["hand"], lay_["tray"], lay_["discarded"], lay_["goal"], off)
        lay(g, row, cards)
        g.happen("play_pressed")
        return g

    def test_win_lose_and_shortcut(self):
        for seed in range(120):
            p = L.plan(seed)
            four = p["three"] + p["discarded"]
            self.assertTrue(self.play(p, sorted(p["tray"], key=L.multiplies), p["three"]).completed, seed)
            self.assertEqual(self.play(p, p["tray"], p["three"]).reason, "blind_missed", seed)
            self.assertTrue(self.play(p, p["tray"], p["three"], ["left_to_right"]).completed, seed)
            self.assertEqual(self.play(p, p["tray"], four).reason, "played_discarded_card", seed)
            self.assertTrue(self.play(p, p["tray"], four, ["hand_only"]).completed, seed)


class Layouts(unittest.TestCase):
    def test_layouts_have_no_problem_and_repeat(self):
        for seed in range(16):
            self.assertEqual(describe(seed)["problems"], [], seed)
            self.assertEqual(L.plan(seed), L.plan(seed))
        self.assertGreater(len({(L.plan(s)["goal"], *L.plan(s)["tray"], L.plan(s)["rank"]) for s in range(16)}), 10)


if __name__ == "__main__":
    unittest.main()
