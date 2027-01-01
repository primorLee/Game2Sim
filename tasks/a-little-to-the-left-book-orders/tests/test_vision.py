import unittest
from importlib.util import find_spec


@unittest.skipUnless(find_spec("numpy"), "array library optional")
class ImageTest(unittest.TestCase):
    def test_calibrated_silhouettes(self):
        import numpy as np
        from policies.fixed import measure

        a = np.full((360, 480, 3), [35, 85, 79], dtype=np.uint8)
        self.assertEqual(measure(a), [])
        for j in range(6):
            x = round(240 + (0.12 * j - 0.3) * 360 / 0.66)
            a[80 : 135 + j * 4, x - 10 : x + 10] = [150, 70, 60]
        guesses = measure(a)
        self.assertEqual([h for h, _, _ in guesses], [55 + 4 * j for j in range(6)])

    def test_registration_requires_four_posts(self):
        import numpy as np
        from policies.vision import registration, measure

        im = np.zeros((360, 480, 3), np.uint8)
        for x, y in [(36, 40), (440, 62), (48, 316), (428, 296)]:
            self.assertEqual(measure(im), [])
            im[y - 3 : y + 4, x - 3 : x + 4] = [220, 4, 207]
        h = registration(im)
        pt = h.dot([0.385, 0.214, 1])
        np.testing.assert_allclose(pt[:2] / pt[2], [440, 62], atol=0.01)

    def test_appearance_split(self):
        from env.variation import sample

        train = [sample(i) for i in range(1000, 1160)]
        test = [sample(i) for i in range(300, 316)]
        self.assertLess(
            max(abs(v["roll"]) for v in train), min(abs(v["roll"]) for v in test)
        )
        for v in test:
            self.assertNotIn(v["mat"], [t["mat"] for t in train])
