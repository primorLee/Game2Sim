"""Unit tests for detectors and layout validator. Pure stdlib."""

import unittest

from env.detect import Held, inside_xy
from env.layout import make_layout, validate_layout


class Detectors(unittest.TestCase):
    def test_held_debounce(self):
        h = Held(start_s=0.10, end_s=0.10)
        self.assertIsNone(h.step(0.05, True))
        self.assertEqual(h.step(0.05, True), "began")
        self.assertIsNone(h.step(0.05, False))
        self.assertEqual(h.step(0.05, False), "ended")

    def test_inside_xy(self):
        self.assertTrue(inside_xy((0.1, 0.7), (0.0, 0.68), (0.45, 0.15)))
        self.assertFalse(inside_xy((0.6, 0.7), (0.0, 0.68), (0.45, 0.15)))

    def test_layout_validator_clean(self):
        for seed in (0, 1, 16, 100):
            res = validate_layout(make_layout(seed))
            self.assertEqual(res["problems"], [], f"seed {seed}: {res['problems']}")


if __name__ == "__main__":
    unittest.main()
