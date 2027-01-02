"""Exercise the contact detectors and plans in memory, without writing trial recordings."""

import unittest
from importlib.util import find_spec

from policies import plans

SEED = 105  # Development only.


@unittest.skipUnless(find_spec("mujoco") and find_spec("numpy"), "requires MuJoCo and NumPy")
class CheckoutPhysics(unittest.TestCase):
    def checkout(self, plan=None, off=()):
        from env.robot import Checkout

        robot = Checkout(SEED, off)
        if plan is not None:
            plan(robot)
            self.assertFalse(robot.game.timed_out)
        return robot

    def test_reset_and_one_idle_minute(self):
        first = self.checkout()
        initial = first.screen()
        first.wait(60)
        self.assertAlmostEqual(first.game.seconds, 60)
        self.assertEqual(first.screen(), initial)
        self.assertEqual(first.game.events, [])
        self.assertEqual((first.game.score, first.game.revenue), (0, 0))
        # Include the intermediate samples. Allow 0.1 mm for contact settling.
        self.assertEqual(first.frames[-1]["t"], 60)
        start = first.frames[0]["q"]
        drift = max(abs(a - b) for f in first.frames for a, b in zip(start, f["q"]))
        self.assertLess(drift, 1e-4)
        second = self.checkout()
        self.assertEqual(second.start, first.start)
        self.assertEqual(second.frames[0], first.frames[0])

    def test_only_the_second_payment_changes(self):
        win = self.checkout(plans.win)
        lose = self.checkout(plans.lose)
        control = self.checkout(plans.lose, ("exact_amount",))
        first = sum(win.game.prices[:3])
        second = sum(win.game.prices[3:])

        # The plans share all commands and detected events up to the second entry.
        end = next(i for i, e in enumerate(win.game.events)
                   if e["event"] == "press" and e["customer"] == 2)
        self.assertEqual(win.game.events[:end], lose.game.events[:end])
        key = next(i for i, action in enumerate(win.actions)
                   if action[0] > win.game.events[end - 1]["t"] and action[1].startswith("seek "))
        self.assertEqual(win.actions[:key], lose.actions[:key])
        for event in ("lift", "scan", "pack"):
            items = [e["item"] for e in win.game.events if e["event"] == event]
            self.assertEqual(items, list(range(6)))
        self.assertTrue(win.game.completed)
        self.assertEqual([e["entered"] for e in win.game.events if e["event"] == "paid"],
                         [str(first), str(second)])
        self.assertEqual((win.game.score, win.game.revenue), (10, first + second))
        self.assertFalse(lose.game.completed)
        self.assertEqual((lose.game.score, lose.game.revenue), (5, first))
        rejected = lose.game.events[-1]
        self.assertEqual(rejected["event"], "amount_rejected")
        self.assertEqual((rejected["expected"], rejected["entered"]), (second, str(first + second)))

        # A successful OK ends the round before the hand retracts.
        self.assertEqual(control.actions, lose.actions[:len(control.actions)])
        self.assertEqual(control.game.events[:-1], lose.game.events[:-1])
        self.assertTrue(control.game.completed)
        self.assertEqual(control.game.revenue, first + second)

    def test_bypassing_the_reader_requires_disabling_the_scan_rule(self):
        blocked = self.checkout(plans.shortcut)
        control = self.checkout(plans.shortcut, ("scan_each",))
        self.assertFalse(blocked.game.completed)
        self.assertEqual((blocked.game.revenue, blocked.game.score), (0, 0))
        self.assertEqual(blocked.game.packed, {0, 1, 2})
        self.assertEqual(blocked.game.events[-1]["event"], "missing_scan")
        self.assertEqual(blocked.actions, control.actions[:len(blocked.actions)])
        self.assertEqual(blocked.game.events[:-1], control.game.events[:len(blocked.game.events) - 1])
        self.assertFalse(any(e["event"] == "scan" for e in control.game.events))
        self.assertTrue(control.game.completed)
        self.assertEqual(control.game.revenue, sum(control.game.prices))


if __name__ == "__main__":
    unittest.main()
