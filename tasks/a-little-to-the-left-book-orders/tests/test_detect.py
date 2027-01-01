import unittest
from env.detect import Bays
from env.rules import X, TARGET


class Detector(unittest.TestCase):
    def test_stability_and_revocation(self):
        b = Bays()
        p = [(X[1], TARGET, 0.015, True, 0, 0)]
        self.assertEqual(b.sample(0, p, {0}, set()), {})
        self.assertEqual(b.sample(0.1, p, {0}, set()), {})
        self.assertEqual(b.sample(0.15, p, {0}, set()), {1: 0})
        self.assertEqual(b.sample(0.2, p, {0}, {0}), {})
        self.assertEqual(b.sample(0.4, p, {0}, set()), {})
        self.assertEqual(b.sample(0.6, p, set(), set()), {})

    def test_rejects_moving_held_or_unsupported(self):
        p = (X[0], TARGET, 0.015, True, 0, 0)
        for i, v in enumerate((0.1, 0, 0.1, False, 0.1, 0.5)):
            b = Bays()
            bad = list(p)
            bad[i] = v
            for t in (0, 1):
                self.assertEqual(b.sample(t, [bad], {0}, set()), {})
        b = Bays()
        for t in (0, 1):
            self.assertEqual(b.sample(t, [p, p], {0, 1}, set()), {})
