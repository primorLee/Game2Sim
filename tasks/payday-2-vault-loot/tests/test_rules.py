"""Contract for every event and rule switch. Runs with python -S."""

import unittest

from env.rules import LOSSES, NUMBERS, PROHIBITED, RULES, Game


def finish(game):
    game.happen("vault_opened")
    for i in range(1, 6):
        game.happen("bag_secured", bag=f"bag_{i}")
    game.happen("escaped")


class Rules(unittest.TestCase):
    def test_origins_and_names(self):
        for name, (old, value, unit, why) in NUMBERS.items():
            with self.subTest(name=name):
                self.assertTrue(unit and why and value > 0)
        self.assertEqual(set(RULES), {*LOSSES.values(), "deadline"})
        self.assertEqual(set(PROHIBITED), {"guard_blocked", "through_a_wall", "thrown_bag"})
        with self.assertRaises(ValueError):
            Game(["alarm"])

    def test_alarm_and_laser(self):
        for event in ("alarm_triggered", "laser_alarm"):
            with self.subTest(event=event):
                g = Game()
                g.happen(event)
                finish(g)
                self.assertEqual(g.loss_reason, event)
                self.assertTrue(g.over)
                self.assertFalse(g.completed or g.timed_out)
                self.assertEqual((g.source_score, g.benchmark_score), (0, 0))
                self.assertEqual(len(g.events), 1)

    def test_every_loss_off_independently(self):
        for event, rule in LOSSES.items():
            with self.subTest(event=event):
                g = Game((rule,))
                g.happen(event)
                finish(g)
                self.assertTrue(g.completed)
                self.assertEqual((g.source_score, g.benchmark_score), (6, 100))
                for other in set(LOSSES) - {event}:
                    h = Game((rule,))
                    h.happen(other)
                    self.assertEqual(h.loss_reason, other)

    def test_forbidden_events(self):
        for reason in PROHIBITED:
            with self.subTest(reason=reason):
                g = Game()
                g.happen("vault_opened")
                g.happen(reason, bag="bag_2")
                g.happen("bag_secured", bag="bag_2")
                self.assertEqual(g.source_score, 0)
                self.assertEqual(g.events[-1]["event"], reason)
                self.assertEqual(g.benchmark_score, 10.0)

    def test_only_one_credit_per_bag_and_latch(self):
        g = Game()
        g.happen("bag_secured", bag="bag_1")
        g.happen("escaped")
        self.assertEqual(g.events, [])
        for _ in range(2):
            g.happen("vault_opened")
            g.happen("bag_secured", bag="bag_1")
            g.happen("bag_secured", bag="bag_9")
            g.happen("escaped")
        self.assertEqual((g.source_score, g.benchmark_score), (1, 25))
        self.assertEqual(len(g.events), 2)
        finish(g)
        self.assertEqual(
            [e["event"] for e in g.events], ["vault_opened"] + ["bag_secured"] * 5 + ["escaped", "completed"]
        )
        self.assertEqual(g.events[-1]["score"], 6)
        g.happen("laser_alarm")
        self.assertTrue(g.completed)

    def test_five_bags_require_return(self):
        g = Game()
        g.happen("vault_opened")
        for name in sorted(g.bags):
            g.happen("bag_secured", bag=name)
        self.assertEqual((g.source_score, g.benchmark_score), (5, 85))
        self.assertFalse(g.over)
        g.happen("alarm_triggered")
        self.assertEqual((g.source_score, g.benchmark_score), (5, 85))
        self.assertFalse(g.completed)

    def test_timeout_and_switch(self):
        g = Game()
        t = g.number["time_limit"]
        g.tick(t - 0.005)
        self.assertFalse(g.over)
        g.tick(0.005)
        finish(g)
        self.assertTrue(g.over and g.timed_out)
        self.assertEqual(g.source_score, 0)
        self.assertEqual(g.events[-1]["event"], "timed_out")
        h = Game(("deadline",))
        h.tick(t + 1)
        finish(h)
        self.assertTrue(h.completed)
        self.assertFalse(h.timed_out)
