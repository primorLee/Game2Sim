"""Check the five rest geometries, artwork binding and the repeat diagnostic."""

import importlib.util
import unittest
from types import SimpleNamespace

HAVE_NUMPY = importlib.util.find_spec("numpy") is not None


@unittest.skipUnless(HAVE_NUMPY, "Install the physics requirements")
class CutChecks(unittest.TestCase):
    def test_positive_volumes_and_distinct_cut_shapes(self):
        import numpy as np

        from env.cuts import PROFILES, SIZES, elements, form
        from env.layout import PORTIONS

        self.assertEqual(set(PROFILES), set(PORTIONS))
        shapes = []
        for name in PORTIONS:
            v = form(name)
            self.assertEqual(v.shape, (27, 3))
            tet = v[np.array(elements())]
            self.assertGreater(float(np.linalg.det(tet[:, 1:] - tet[:, :1]).min()), 0)
            shapes.append(v / SIZES[name[0]])
        for i, shape in enumerate(shapes):
            for other in shapes[:i]:
                self.assertGreater(float(np.max(abs(shape - other))), 0.04)

    def test_trilinear_map_inverts_measured_motion(self):
        import numpy as np

        from env.cuts import RADIUS, SIZES, form
        from env.layout import PORTIONS
        from env.skin import weights

        rng = np.random.default_rng(7)
        for name in PORTIONS:
            w = weights(form(name), np.array(SIZES[name[0]]) / 2 - RADIUS)
            self.assertEqual(np.linalg.matrix_rank(w), 8)
            np.testing.assert_allclose(w.sum(axis=1), 1)
            nodes = rng.standard_normal((8, 3))
            np.testing.assert_allclose(np.linalg.pinv(w) @ (w @ nodes), nodes, atol=1e-11)

    def test_five_distinct_texture_coordinate_fields(self):
        import numpy as np

        from env.cuts import PROFILES
        from env.skin import field

        coords = np.linspace(-1, 1, 7)
        values = []
        for name in PROFILES:
            x = field(name, *np.meshgrid(coords, coords))
            self.assertEqual(x.shape, (6, 7, 7, 3))
            self.assertTrue(np.isfinite(x).all())
            values.append(x.tobytes())
        self.assertEqual(len(set(values)), 5)

    def test_contact_comparison_accepts_reordering_but_catches_wrong_partner(self):
        import numpy as np

        from repeat_check import contacts

        def sample(reverse=False, change=False):
            order = slice(None, None, -1 if reverse else 1)
            return SimpleNamespace(
                ticks=[0],
                frames={
                    "offset": np.array([0, 2]),
                    "pair": np.array([[1, -1], [1, -1]]),
                    "flex": np.array([[-1, 1, -1, 12], [-1, 3 if change else 1, -1, 10]])[order],
                    "contact": np.array([[1, 8, 2, 0], [4, 3, 0, -2]])[order],
                },
            )

        match = contacts(sample(), sample(reverse=True))
        self.assertEqual(match["max_nearest_contact_or_gap_units"], 0)
        self.assertEqual(match["different_flex_rows_at_original_indices"], 2)
        with self.assertRaises(ValueError):
            contacts(sample(), sample(change=True))
