import unittest

from env.layout import describe, layout


class Start(unittest.TestCase):
    def test_reset_and_reach(self):
        self.assertEqual(layout(200), layout(200))
        self.assertEqual(layout(200, 1)["box_1"], layout(200)["box_1"])
        self.assertEqual(len({str(layout(k)) for k in range(200, 216)}), 16)
        for seed in range(200):
            self.assertFalse(describe(seed)["problems"], seed)
        with self.assertRaises(ValueError):
            layout(200, 0)

    def test_five_independent_crates(self):
        self.assertEqual(len(layout(0)), 5)
        self.assertEqual(len(layout(0, 1)), 1)
