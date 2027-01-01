"""Layout checks do not require the simulator."""

import unittest

from env.layout import describe, layout


class Reset(unittest.TestCase):
    def test_repeat_and_bounds(self):
        self.assertEqual(layout(104), layout(104))
        self.assertNotEqual(layout(104), layout(105))
        for seed in range(200):
            self.assertFalse(describe(seed)["problems"], seed)

    def test_one_scarce_bay(self):
        from env.layout import assignments, nearest

        for seed in range(24):
            scene = layout(seed)
            legal = list(assignments(scene))
            self.assertTrue(legal)
            self.assertFalse(nearest(scene) in legal)
            for match in legal:
                self.assertEqual(match[1], nearest(scene)[0])
