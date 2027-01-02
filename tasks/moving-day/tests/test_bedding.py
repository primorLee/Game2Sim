from types import SimpleNamespace
import unittest

from tests.dependencies import missing, requires_simulator
from env.rules import smooth

if not missing:
    import numpy as np
    from env.cloth import HEAD, L, W, NX, NY, measure


class QuiltRulesTest(unittest.TestCase):
    def test_acceptance_boundaries(self):
        stats = dict(coverage=.90, wrinkle_mm=1, alignment_mm=20,
                     height_mm=15, corners=[(4.01, 0), (4.11, 1)])
        self.assertTrue(smooth(stats))
        for key, value in dict(coverage=.899, wrinkle_mm=2, alignment_mm=40,
                               height_mm=30, corners=[(4.01, 0), (4.12, 1)]).items():
            with self.subTest(key=key):
                self.assertFalse(smooth({**stats, key: value}))


@requires_simulator
class BeddingTest(unittest.TestCase):
    def setUp(self):
        self.grid = np.zeros((NX, NY, 3))
        self.grid[:, :, 0] = np.linspace(HEAD - L, HEAD, NX)[:, None]
        self.grid[:, :, 1] = np.linspace(-W / 2, W / 2, NY)
        self.grid[:, :, 2] = 0.745

    def stats(self):
        return measure(SimpleNamespace(flexvert_xpos=self.grid.reshape(-1, 3)))

    def test_middle_matters_even_with_aligned_corners(self):
        self.assertTrue(smooth(self.stats()))
        self.grid[0, NY // 2, 0] += 0.06
        self.assertFalse(smooth(self.stats()))

    def test_double_layer_does_not_double_coverage(self):
        self.grid[:10] = self.grid[20:10:-1]
        self.assertLess(self.stats()["coverage"], 0.5)

    def test_wrinkles(self):
        self.grid[::2, :, 2] += 0.012
        self.assertFalse(smooth(self.stats()))
