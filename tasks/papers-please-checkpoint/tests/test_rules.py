"""The rules alone, without a simulator: each rule, and both plans played by the rules alone."""

import unittest

from env import layout as L
from env.rules import RULES, Game, expired
from policies.plans import by_all_rules, by_nationality_only


def shift(seed, decide, off=()):
    """Plays a shift by the rules alone: every passport gets the stamps `decide` names and goes back."""
    lay = L.plan(seed)
    g = Game(lay["date"], lay["banned"], lay["entrants"], off)
    hud = {"date": lay["date"], "bulletin": {"banned_nationality": lay["banned"]}}
    for e in lay["entrants"]:
        if g.over:
            break
        g.happen("arrived", entrant=e["n"])
        doc = {"nationality": e["country"], "expires": e["expires"]}
        for s in decide(hud, doc):
            g.happen("stamped", entrant=e["n"], stamp=s)
        g.happen("handed_back", entrant=e["n"])
    return g


class Rules(unittest.TestCase):
    def test_win_by_rules_alone_on_every_seed(self):
        for seed in range(16):
            g = shift(seed, by_all_rules)
            self.assertTrue(g.completed, seed)
            self.assertEqual((g.score, g.credits, g.citations), (6, 30, 0))

    def test_lose_fails_at_the_third_citation(self):
        for seed in range(16):
            g = shift(seed, by_nationality_only)
            self.assertFalse(g.completed)
            self.assertEqual(g.reason, "shift_failed")
            self.assertEqual(g.citations, 3)

    def test_deny_all_and_expiry_only_do_not_cover_the_day(self):
        """Denying everybody, or ignoring the bulletin, costs only warnings, but the wages fall short of the day's costs."""
        deny_all = lambda hud, doc: ["deny"]
        expiry_only = lambda hud, doc: ["deny"] if expired(doc["expires"], hud["date"]) else ["approve"]
        for seed in range(16):
            for decide in (deny_all, expiry_only):
                g = shift(seed, decide)
                self.assertFalse(g.completed, seed)
                self.assertEqual(g.reason, "costs_not_covered", seed)
                self.assertTrue(shift(seed, decide, off=("day_costs",)).completed, seed)

    def test_lose_completes_without_the_expiry_rule(self):
        for seed in range(16):
            self.assertTrue(shift(seed, by_nationality_only, off=("expired_denied",)).completed)

    def test_both_stamps_is_a_citation_and_prohibited_when_allowed(self):
        both = lambda hud, doc: ["approve", "deny"]
        g = shift(0, both)
        self.assertFalse(g.completed)
        g = shift(0, both, off=("one_stamp",))
        self.assertTrue(g.completed)
        self.assertIn("stamped_both", [e["event"] for e in g.events])

    def test_unstamped_passport_is_a_citation(self):
        g = shift(0, lambda hud, doc: [])
        self.assertEqual(g.reason, "shift_failed")
        g = shift(0, lambda hud, doc: [], off=("needs_stamp",))
        self.assertIn("unstamped_accepted", [e["event"] for e in g.events])

    def test_two_warnings_then_a_penalty(self):
        lay = L.plan(3)
        g = Game(lay["date"], lay["banned"], lay["entrants"], off=("penalty_fails_shift",))
        for e in lay["entrants"]:
            g.happen("arrived", entrant=e["n"])
            g.happen("handed_back", entrant=e["n"])       # no stamp: every one is a citation
        warnings = [e["warning"] for e in g.events if e["event"] == "citation"]
        self.assertEqual(warnings, [True, True, False, False, False, False])
        self.assertEqual(g.credits, -4 * 5)

    def test_booth_closes(self):
        lay = L.plan(0)
        g = Game(lay["date"], lay["banned"], lay["entrants"])
        for _ in range(48000):
            g.tick(0.01)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.events[-1]["event"], "booth_closed")

    def test_expiry_is_a_date_comparison(self):
        self.assertTrue(expired("1988-03-01", "1988-03-02"))
        self.assertFalse(expired("1988-03-02", "1988-03-02"))
        self.assertFalse(expired("1989-01-01", "1988-12-31"))

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            Game("1988-01-01", "Orvane", [], off=("no_such_rule",))
        self.assertIn("expired_denied", RULES)

    def test_next_entrant_after_the_last_left(self):
        lay = L.plan(0)
        g = Game(lay["date"], lay["banned"], lay["entrants"])
        self.assertEqual(g.arrival_due(), 0)
        g.happen("arrived", entrant=0)
        self.assertIsNone(g.arrival_due())
        g.happen("handed_back", entrant=0)
        self.assertIsNone(g.arrival_due())
        for _ in range(101):
            g.tick(0.01)
        self.assertEqual(g.arrival_due(), 1)


if __name__ == "__main__":
    unittest.main()
