"""Boundary tests on detector inputs. These do not need a physics installation."""

import unittest

from env.detect import Held, Placement, pressed, resting
from env.layout import build
from env.trial import describe, faults


class Detectors(unittest.TestCase):
    def test_transit_and_departure(self):
        d = Placement()
        for _ in range(9):
            self.assertIsNone(d.step(0.01, 1))
        self.assertIsNone(d.step(0.01, None))
        for _ in range(9):
            self.assertIsNone(d.step(0.01, 1))
        self.assertEqual(d.step(0.01, 1), ("placed", 1))
        self.assertIsNone(d.step(0.1, 1))
        self.assertEqual(d.step(0.01, None), ("removed", 1))
        self.assertIsNone(d.step(0.1, None))

    def test_separate_cells(self):
        d = Placement()
        self.assertIsNone(d.step(0.09, 1))
        self.assertIsNone(d.step(0.02, 2))
        self.assertEqual(d.step(0.08, 2), ("placed", 2))
        self.assertEqual(d.step(0.01, 3), ("removed", 2))

    def test_requires_support_and_release(self):
        defaults = dict(
            pos=(0, 0, 0.05),
            up=1.0,
            velocity=[0] * 6,
            cell=(0, 0, 0.02),
            height=0.06,
            supported=True,
            touched=False,
        )
        self.assertTrue(resting(**defaults))
        for change in [
            dict(pos=(0.025, 0, 0.05)),
            dict(pos=(0, 0, 0.056)),
            dict(up=0.9),
            dict(touched=True),
            dict(supported=False),
            dict(velocity=[0.1] * 6),
            dict(velocity=[0, 0, 0, 0.4, 0, 0]),
        ]:
            self.assertFalse(resting(**{**defaults, **change}))

    def test_switch_bounce_and_release(self):
        self.assertFalse(pressed(0.009, False))
        self.assertFalse(pressed(0.00599, True))
        self.assertTrue(pressed(0.006, True))
        d = Held(0.018, 0.02)
        self.assertIsNone(d.step(0.01, True))
        self.assertIsNone(d.step(0.01, False))
        self.assertEqual(d.step(0.02, True), "began")
        self.assertIsNone(d.step(0.01, False))
        self.assertIsNone(d.step(0.04, True))
        self.assertEqual(d.step(0.02, False), "ended")


class Layouts(unittest.TestCase):
    def test_reset(self):
        self.assertEqual(describe(5), describe(5))
        self.assertNotEqual(describe(5), describe(6))
        self.assertFalse(describe(5)["problems"])

    def test_fault_injection(self):
        a = build(8)
        a["sources"][1] = a["sources"][0]
        self.assertIn("insufficient clearance", faults(a))
        a = build(8)
        a["stock"].pop()
        self.assertIn("wrong stock", faults(a))
        a = build(8)
        a["buttons"][0][0] = 1.8
        self.assertIn("outside arm envelope", faults(a))
        a = build(8)
        a["cells"].pop()
        self.assertIn("wrong number of wells", faults(a))
