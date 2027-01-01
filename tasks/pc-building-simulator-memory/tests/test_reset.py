"""Layout checks do not require the simulator."""

import unittest

from env.layout import describe, layout


class Reset(unittest.TestCase):
    def test_repeat_and_bounds(self):
        self.assertEqual(layout(104), layout(104))
        self.assertNotEqual(layout(104), layout(105))
        for seed in range(200):
            self.assertFalse(describe(seed)["problems"], seed)

    def test_capacity_and_frequency_disagree(self):
        choices = set()
        for seed in range(150):
            scene = layout(seed)
            a, b = scene["spares"]
            self.assertEqual(a["gb"], scene["order_gb"])
            self.assertLess(b["gb"], a["gb"])
            self.assertGreater(b["mhz"], a["mhz"])
            choices.add((scene["order_gb"], a["at"][0] < b["at"][0]))
        self.assertEqual(len(choices), 4)
