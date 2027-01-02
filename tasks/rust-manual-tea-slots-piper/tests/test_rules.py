import unittest
from itertools import permutations

from env.layout import RECIPE, layout
from env.rules import Game
from policies.plans import assignments


def press(g, travel=0.004):
    g.happen(
        "controls",
        travel=0.07,
        angle=0.53 if g.request == "wood" else -0.53,
        handle_contact=True,
        knob_contact=True,
    )
    g.happen("switch", travel_m=travel, finger_contact=True)


class Rules(unittest.TestCase):
    def test_interlocks_require_contact_travel_direction_and_live_state(self):
        for off in ((), ("slot_order",)):
            for travel, angle, handle, knob, reason in [
                (0.0639, -0.52, True, True, "lid_closed"),
                (0.07, -0.52, False, True, "lid_closed"),
                (0.07, -0.409, True, True, "wrong_selection"),
                (0.07, -0.52, True, False, "wrong_selection"),
                (0.07, 0.52, True, True, "wrong_selection"),
            ]:
                g = Game(off)
                g.happen("tray", ids=[0, 4, 1, 5])
                g.happen(
                    "controls",
                    travel=0.07,
                    angle=-0.52,
                    handle_contact=True,
                    knob_contact=True,
                )
                g.happen(
                    "controls",
                    travel=travel,
                    angle=angle,
                    handle_contact=handle,
                    knob_contact=knob,
                )
                g.happen("switch", travel_m=0.005, finger_contact=True)
                self.assertEqual(g.events[-1]["reason"], reason)
                self.assertTrue(g.over)
                self.assertEqual(g.score, 0)

    def test_bad_rule(self):
        with self.assertRaises(ValueError):
            Game(["override"])

    def test_exact_order_and_counts_over_all_distinct_assignments(self):
        for request in RECIPE:
            for off, expected in [((), 4), (("slot_order",), 24)]:
                count = 0
                for ids in permutations(range(6), 4):
                    game = Game(off, request)
                    game.happen("tray", ids=ids)
                    press(game)
                    game.tick(5.0)
                    count += game.score
                self.assertEqual(count, expected)

    def test_switch_needs_finger_and_travel(self):
        g = Game()
        g.happen("tray", ids=[0, 4, 1, 5])
        for t in [0.0, 0.00399, float("nan")]:
            press(g, t)
        g.happen("switch", travel_m=0.007, finger_contact=False)
        self.assertIsNone(g.ready_at)
        press(g)
        g.tick(4.999)
        self.assertFalse(g.over)
        g.tick(0.001)
        self.assertTrue(g.completed)
        self.assertEqual(g.progress, 5)

    def test_win_exactly_at_deadline(self):
        for t, expected in [(175.0, True), (175.01, False)]:
            g = Game()
            g.tick(t)
            g.happen("tray", ids=[0, 4, 1, 5])
            press(g)
            g.tick(10)
            self.assertEqual(g.completed, expected)
            self.assertNotEqual(g.timed_out, expected)
            self.assertEqual(g.seconds, 180.0)

    def test_occupancy_is_not_cumulative(self):
        g = Game()
        g.happen("tray", ids=[0, 4, 1, 5])
        g.happen("tray", ids=[0, None, 1, 5])
        self.assertEqual(g.progress, 3)
        press(g)
        self.assertTrue(g.over)
        self.assertEqual(g.score, 0)

    def test_duplicate_rejected_even_rule_off(self):
        g = Game(["slot_order"])
        g.happen("tray", ids=[0, 4, 0, 4])
        self.assertTrue(g.over)
        self.assertEqual(g.events[-1]["event"], "duplicate_id")

    def test_plans_differ_only_in_slot_assignment(self):
        for seed in range(16):
            L = layout(seed)
            a, b = [assignments(p, L) for p in ("win", "lose")]
            self.assertEqual([i for i, j in a], [i for i, j in b])
            for name, off, success in [
                ("win", (), True),
                ("lose", (), False),
                ("lose", ["slot_order"], True),
                ("wrong_color", ["slot_order"], False),
                ("shortcut", ["slot_order"], False),
            ]:
                g = Game(off, L["request"], L["colors"])
                for i, j in assignments(name, L):
                    ids = [x if x != i else None for x in g.slots]
                    ids[j] = i
                    g.happen("tray", ids=ids)
                press(g)
                g.tick(5.0)
                self.assertEqual(g.completed, success)

    def test_wait(self):
        g = Game()
        g.tick(180.0)
        self.assertTrue(g.timed_out)
        self.assertEqual(g.score, 0)

    def test_history_bug_can_be_exposed(self):
        for off, outcome in [((), 0), (("live_occupancy",), 1)]:
            g = Game(off)
            for ids in [(0, 4, None, None), (None, 4, 0, None), (None, None, 0, 4)]:
                g.happen("tray", ids=ids)
            press(g)
            g.tick(5)
            self.assertEqual(g.score, outcome)

    def test_order_of_arrival_is_free(self):
        for slots in permutations(range(4)):
            g = Game()
            ids = [None] * 4
            for i in slots:
                ids[i] = (0, 4, 1, 5)[i]
                g.happen("tray", ids=ids)
            press(g)
            g.tick(5)
            self.assertTrue(g.completed)

    def test_mixing_end_is_on_the_game_clock(self):
        for i in range(5900, 6401):
            game = Game()
            game.tick(i / 100)
            game.happen("tray", ids=[0, 4, 1, 5])
            press(game)
            game.tick(5)
            self.assertTrue(game.completed, i)
            self.assertEqual(game.seconds, (i + 500) / 100)
