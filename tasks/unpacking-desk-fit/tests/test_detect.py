import unittest

from env.detect import contained
from env.layout import assignments, layout, nearest


class Footprints(unittest.TestCase):
    def test_center_alone_is_not_enough(self):
        self.assertTrue(contained(((-.04, -.03, 0), (.04, .03, .1)), (0, 0), (.1, .1)))
        self.assertFalse(contained(((-.06, -.03, 0), (.06, .03, .1)), (0, 0), (.1, .1)))

    def test_solvable_but_greedy_leaves_an_item_out(self):
        for seed in range(1000, 1200):
            scene = layout(seed)
            valid = list(assignments(scene))
            self.assertEqual(len(valid), 1)
            self.assertNotIn(nearest(scene), valid)
