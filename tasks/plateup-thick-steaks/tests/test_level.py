"""The layouts, without a simulator."""

import unittest

from env.level import COUNTER_LONG, make
from env.trial import describe


class Layouts(unittest.TestCase):
    def test_a_seed_gives_one_layout(self):
        self.assertEqual(make(3), make(3))
        self.assertEqual(len({make(seed) for seed in range(50)}), 50)

    def test_many_layouts_have_no_fault(self):
        for seed in range(160):
            with self.subTest(seed):
                self.assertEqual(describe(seed)["problems"], [])

    def test_the_kitchen_is_laid_out_both_ways(self):
        left = sum(make(seed).hobs[0] < make(seed).steaks[0][1] for seed in range(50))
        self.assertTrue(10 < left < 40)
        self.assertEqual({make(seed).tables[0] < 0 for seed in range(50)}, {True, False})

    def test_everything_is_on_the_counter(self):
        for seed in range(50):
            level = make(seed)
            self.assertLess(max(abs(y) for _, y in level.dishes), COUNTER_LONG / 2 - 0.09)


if __name__ == "__main__":
    unittest.main()
