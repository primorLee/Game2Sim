"""Check the visual samples against the rigid grip and the tabletop."""

import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy"), "requires NumPy")
class SackShape(unittest.TestCase):
    def test_cloth_and_grip(self):
        import numpy as np

        from env.sacks import surface

        for slot in range(5):
            with self.subTest(slot=slot):
                xyz, uv, faces = surface(slot)
                self.assertTrue(np.isfinite(xyz).all())
                self.assertEqual(uv.shape, (len(xyz), 2))
                self.assertTrue(((uv >= 0) & (uv <= 1)).all())
                self.assertTrue(((faces >= 0) & (faces < len(xyz))).all())
                x, y, z = xyz.T * 1000
                self.assertAlmostEqual(z.min(), -30)
                # Keep the printed cloth within 2 mm of both flat finger pads.
                pads = (abs(y) < 10) & (abs(z) < 14)
                for side in (-1, 1):
                    gap = x[pads & (x * side > 0)] * side - 22
                    self.assertLess(abs(gap).max(), 2)
