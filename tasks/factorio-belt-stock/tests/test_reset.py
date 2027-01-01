"""Layout checks do not require the simulator."""

import unittest

from env.layout import describe, layout


class Reset(unittest.TestCase):
    def test_repeat_and_bounds(self):
        self.assertEqual(layout(104), layout(104))
        self.assertNotEqual(layout(104), layout(105))
        for seed in range(200):
            self.assertFalse(describe(seed)["problems"], seed)

    def test_distinct_mineral_shapes_and_starts(self):
        from env.ore import lump

        self.assertEqual(len({tuple(lump(i)[0]) for i in range(4)}), 4)
        for seed in range(80):
            scene = layout(seed)
            self.assertEqual(len(set(map(tuple, scene["ore"]))), 4)
            self.assertNotEqual(scene["gear"], scene["belt"])
