"""Synthetic sensor boundaries independent of the physical reference plans."""

import unittest
from env.layout import layout, active, X, START
from env.rules import Dispatch, window, mm
from env.detect import measure, axes


class Sensors(unittest.TestCase):
    def setUp(self):
        self.s = layout(2)
        self.g = Dispatch(self.s)

    def row(self, j=0, **updates):
        h = self.s["heights"][j]
        d = dict(
            x=mm(X),
            y=self.s["targets"][j],
            left=h,
            right=h,
            free=1,
            gate=0,
            contained=0,
            touch=0,
            lost=0,
            seated=0,
            clear=0,
            illegal=0,
        )
        self.assertTrue(updates.keys() <= d.keys())
        d.update(updates)
        return tuple(d.values())

    def feed(self, n=1, j=0, **kw):
        r = self.row(j, **kw)
        for _ in range(n):
            self.g.tick(r)

    def dock(self, n=320, clear=1, seated=3):
        self.feed(
            n,
            y=self.s["targets"][2],
            left=230,
            right=230,
            free=0,
            gate=3,
            contained=63,
            clear=clear,
            seated=seated,
        )

    def six(self):
        self.feed(300)
        self.feed(150, gate=1, contained=7, touch=7)
        self.feed(300, 1, gate=1, contained=7)
        self.feed(150, 1, gate=3, contained=63, touch=56)
        self.assertEqual(self.g.points, 6)

    def test_six_not_win(self):
        self.six()
        self.assertEqual(self.g.state, "running")
        self.dock(319)
        self.assertEqual(self.g.points, 6)
        self.dock(1)
        self.assertEqual((self.g.state, self.g.points), ("delivered", 7))
        with self.assertRaises(RuntimeError):
            self.feed()

    def test_clock_reset(self):
        self.feed(299)
        self.feed(free=0)
        self.feed(299)
        self.assertFalse(self.g.latches)
        self.feed()
        self.assertEqual(self.g.latches, 1)
        self.assertEqual(self.g.events[0]["t"], 1.2)

    def test_mean_alone_fails(self):
        h = self.s["heights"][0]
        self.feed(1250, left=h - 15, right=h + 15)
        self.assertEqual(self.g.longest, [0, 0])

    def test_exact_limits_inclusive(self):
        h = self.s["heights"][0]
        y = self.s["targets"][0]
        self.feed(300, x=mm(X) - 25, y=y + 25, left=h - 14, right=h + 14)
        self.assertEqual(self.g.latches, 1)

    def test_just_outside(self):
        self.feed(300, x=mm(X) + 26)
        self.feed(300, y=self.s["targets"][0] - 26)
        self.assertFalse(self.g.latches)

    def test_unlatched_open(self):
        self.feed(1, gate=1, contained=7, touch=7)
        self.assertEqual(self.g.state, "forced_gate")
        self.assertEqual(self.g.points, 0)

    def test_one_tick_release(self):
        self.g = Dispatch(self.s, ["dwell"])
        self.feed()
        self.assertEqual(self.g.latches, 1)
        self.assertEqual(self.g.opened, 0)
        self.assertEqual(self.g.points, 0)

    def test_gems_require_their_own_door(self):
        self.feed(300)
        self.feed(500, gate=1, contained=63, touch=63)
        self.assertEqual(self.g.collected, 7)

    def test_containment_without_touch_does_nothing(self):
        self.feed(300)
        self.feed(350, gate=1, contained=63)
        self.assertFalse(self.g.collected)

    def test_touch_can_be_momentary(self):
        self.feed(300)
        self.feed(gate=1, contained=1, touch=1)
        self.feed(148, gate=1, contained=1)
        self.assertEqual(self.g.points, 0)
        self.feed(gate=1, contained=1)
        self.assertEqual(self.g.points, 1)
        self.feed(gate=1)
        self.assertEqual(self.g.points, 0)
        self.feed(180, gate=1, contained=1)
        self.assertEqual(self.g.points, 0)

    def test_dock_must_have_both_loads(self):
        self.six()
        self.dock(500, seated=1)
        self.dock(500, seated=2)
        self.assertFalse(self.g.berth)
        self.assertEqual(self.g.state, "running")

    def test_dock_must_be_released(self):
        self.six()
        self.dock(319)
        self.dock(2, clear=0)
        self.dock(319)
        self.assertEqual(self.g.state, "running")

    def test_missing_cargo(self):
        self.six()
        self.feed(1, gate=3, contained=31)
        self.dock()
        self.assertEqual((self.g.state, self.g.points), ("short_delivery", 5))

    def test_lost_before_finish(self):
        self.six()
        self.dock(319)
        self.feed(1, lost=2)
        self.assertEqual((self.g.state, self.g.points), ("lost_gem", 5))

    def test_fall_and_contact_prohibitions(self):
        for update, why in (
            (dict(left=134), "fallen_cart"),
            (dict(right=134), "fallen_cart"),
            (dict(illegal=1), "direct_transfer"),
            (dict(illegal=2), "forced_gate"),
        ):
            self.g = Dispatch(self.s)
            self.feed(1, **update)
            self.assertEqual(self.g.state, why)

    def test_limit_without_reward(self):
        self.g = Dispatch(self.s, limit=0.01)
        self.feed(5, free=0)
        self.assertEqual(
            (self.g.t, self.g.points, self.g.state), (10, 0, "benchmark_timeout")
        )

    def test_half_step_same_duration(self):
        self.g = Dispatch(self.s, ms=1)
        self.feed(599)
        self.assertEqual(self.g.latches, 0)
        self.feed()
        self.assertEqual(self.g.events[0]["t"], 0.6)

    def test_early_contacts_cannot_spend_future_hold(self):
        self.feed(299, contained=7, touch=7)
        self.feed()
        self.feed(180, contained=7, gate=1)
        self.assertFalse(self.g.collected)

    def test_geometric_measurement(self):
        cart = (X, 0, 0.338, 0.0, 0.0, 0.0, 1.0)
        objects = [cart] * 3 + [(X, 0.12, 0.38)] * 3 + [(X, 0.12, 1.35)] * 3
        row = measure(
            objects,
            [0.062, 0.063],
            {
                ("cart", "gem0"): 0.05,
                ("cart", "exit0shoe"): 0.16,
                ("Rig0/hand", "grip0"): 1.0,
            },
        )
        self.assertEqual(row, (617, 0, 338, 338, 0, 2, 7, 1, 0, 1, 0, 0))
        self.assertEqual(measure(objects, [0, 0], {("Rig0/hand", "gem0"): 1.0})[-1], 1)
        self.assertEqual(measure(objects, [0, 0], {("Gate1", "Rig1/hand"): 1.0})[-1], 2)

    def test_geometric_tilt(self):
        from math import sin, cos

        cart = (X, 0, 0.338, sin(0.03), 0, 0, cos(0.03))
        self.assertEqual(measure([cart] * 3, [0, 0], {})[2:4], (302, 374))


if __name__ == "__main__":
    unittest.main()
