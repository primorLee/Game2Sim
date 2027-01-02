"""A roll measurement must survive translation and material compression."""

import importlib.util
import unittest


@unittest.skipUnless(
    all(importlib.util.find_spec(lib) for lib in ("numpy", "mujoco")),
    "Install the physics requirements",
)
class CarryCheck(unittest.TestCase):
    def test_deformed_and_translated(self):
        import numpy as np

        from carry_check import roll
        from env.cuts import form
        from env.layout import PORTIONS

        for name in PORTIONS:
            rest = form(name)
            v = rest * [0.85, 1.02, 1.03]
            rows = []
            for theta in np.radians([-45, 0, 53]):
                sine, cosine = np.sin(theta), np.cos(theta)
                r = np.array([[1, 0, 0], [0, cosine, sine], [0, -sine, cosine]])
                rows.append(v @ r + [0.18, -0.58, 0.94])
            np.testing.assert_allclose(
                roll(rest, np.stack(rows)), [-45, 0, 53], atol=1e-8
            )
            with self.assertRaises(ValueError):
                roll(rest, (v * [1, 1, -1])[None])
