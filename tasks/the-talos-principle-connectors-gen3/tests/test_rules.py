"""The rules on their own. No robot, no scene, no simulator. Whether two lenses see each other comes from a table."""

import unittest

from env.rules import MAX_POINTS, RULES, Game

NAMES = ["c0", "c1"]


def game(off=()):
    return Game({"emitter": "red"}, {"receiver1": "red", "receiver2": "red"}, NAMES, off)


def sees_from(pairs):
    pairs = {frozenset(p) for p in pairs}
    return lambda a, b: frozenset((a, b)) in pairs


def near(a, b):
    return 1.0


GOOD = sees_from([("emitter", "c0"), ("c0", "receiver1"), ("c0", "c1"), ("c1", "receiver2")])
STRAIGHT = sees_from([("emitter", "c0"), ("emitter", "c1"), ("c0", "c1")])      # the block hides both receivers


def link(g, c, sees):
    g.happen("picked_up", connector=c)
    g.happen("set_down", connector=c)
    g.happen("pressed", connector=c, sees=sees, distance=near)


def run_for(g, seconds):
    for _ in range(int(round(seconds / 0.01))):
        g.tick(0.01)


class Rules(unittest.TestCase):
    def test_every_rule_can_be_switched_off(self):
        for rule in RULES:
            game(off=[rule])

    def test_an_unknown_rule_is_refused(self):
        with self.assertRaises(ValueError):
            game(off=["a rule that does not exist"])

    def test_the_winning_chain_scores_everything(self):
        g = game()
        link(g, "c0", GOOD)
        link(g, "c1", GOOD)
        self.assertTrue(g.lit("receiver1") and g.lit("receiver2"))
        run_for(g, 0.6)
        self.assertTrue(g.gate_open)
        g.happen("sigil_lifted")
        self.assertTrue(g.completed)
        self.assertEqual(g.score, MAX_POINTS)

    def test_stone_stops_the_beam(self):
        g = game()
        link(g, "c0", STRAIGHT)
        link(g, "c1", STRAIGHT)
        self.assertTrue(g.lit("c0") and g.lit("c1"))
        self.assertFalse(g.lit("receiver1") or g.lit("receiver2"))
        run_for(g, 1.0)
        self.assertFalse(g.gate_open)

    def test_beams_blocked_off_lets_the_beam_through_stone(self):
        g = game(off=["beams_blocked"])
        link(g, "c0", STRAIGHT)
        self.assertTrue(g.lit("receiver1") and g.lit("receiver2"))
        self.assertIn("beam_through_stone", [e["event"] for e in g.events])

    def test_a_connector_in_the_hand_does_not_link(self):
        g = game()
        g.happen("picked_up", connector="c0")
        g.happen("pressed", connector="c0", sees=GOOD, distance=near)
        self.assertFalse(g.lit("c0"))
        self.assertEqual(g.events[-1]["event"], "link_failed")

    def test_lifting_a_connector_breaks_its_links_and_those_after_it(self):
        g = game()
        link(g, "c0", GOOD)
        link(g, "c1", GOOD)
        g.happen("picked_up", connector="c0")
        self.assertFalse(g.lit("c1") or g.lit("receiver2"))

    def test_a_blocked_link_is_checked_again(self):
        g = game()
        link(g, "c0", GOOD)
        g.check_links(sees_from([]))
        self.assertFalse(g.lit("c0") or g.lit("receiver1"))

    def test_the_barrier_drops_what_is_carried(self):
        g = game()
        g.happen("picked_up", connector="c0")
        g.happen("crossed_barrier", connector="c0")
        self.assertEqual(g.events[-1]["event"], "barrier_drops")
        g = game(off=["purple_drops_items"])
        g.happen("picked_up", connector="c0")
        g.happen("crossed_barrier", connector="c0")
        self.assertEqual(g.events[-1]["event"], "carried_through_barrier")

    def test_the_barrier_sends_a_connector_back(self):
        g = game()
        g.happen("crossed_barrier", connector="c0", held=True)       # also when it was never lifted high enough to count
        self.assertEqual(g.events[-1]["event"], "barrier_drops")
        g.happen("returned_by_barrier", connector="c0")
        self.assertIn("c0", g.standing)
        self.assertNotIn("c0", g.holding)

    def test_the_sigil_behind_a_shut_gate_does_not_count(self):
        g = game()
        g.happen("sigil_lifted")
        self.assertFalse(g.over)
        self.assertEqual(g.events[-1]["event"], "sigil_behind_shut_gate")

    def test_colours_must_match(self):
        g = Game({"emitter": "blue"}, {"receiver1": "red"}, ["c0"])
        link(g, "c0", sees_from([("emitter", "c0"), ("c0", "receiver1")]))
        self.assertFalse(g.lit("receiver1"))
        g = Game({"emitter": "blue"}, {"receiver1": "red"}, ["c0"], off=["colors_match"])
        link(g, "c0", sees_from([("emitter", "c0"), ("c0", "receiver1")]))
        self.assertTrue(g.lit("receiver1"))

    def test_the_own_clock_ends_the_round(self):
        g = game()
        run_for(g, 300.0)
        self.assertTrue(g.over and g.timed_out)
        self.assertEqual(g.events[-1]["event"], "own_time_limit")

    def test_the_gate_can_be_open_from_the_start(self):
        self.assertTrue(game(off=["gate_needs_receivers"]).gate_open)


class Layouts(unittest.TestCase):
    def test_every_seed_of_the_table_is_fair(self):
        from env import layout as L
        from env.trial import describe

        for seed in (0, 5, 10, 15):
            d = describe(seed)
            self.assertEqual(d["problems"], [], seed)
            lay = L.plan(seed)
            self.assertEqual(lay, L.plan(seed))


if __name__ == "__main__":
    unittest.main()
