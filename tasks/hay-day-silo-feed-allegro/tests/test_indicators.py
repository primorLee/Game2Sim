"""Check that two full silos show the same queue but different ingredients."""

import unittest
from types import SimpleNamespace

from env.mill import status


class MillSignals(unittest.TestCase):
    def test_capacity_and_orders(self):
        lamps = {
            f"{key}{i}": SimpleNamespace(rgba=[0] * 4)
            for key in ("cell", "needle", "order")
            for i in range(5)
        }
        model = SimpleNamespace(geom=lamps.__getitem__)

        def row(key):
            return [tuple(lamps[f"{key}{i}"].rgba) for i in range(4)]

        status(model, 2, 2, 2)
        mixed = row("cell")
        queue = row("order")
        self.assertNotEqual(mixed[1], mixed[2])
        self.assertNotEqual(queue[1], queue[2])
        status(model, 4, 0, 2)
        self.assertEqual(row("cell"), [mixed[0]] * 4)
        self.assertEqual(row("order"), queue)
        self.assertEqual(lamps["needle4"].rgba[3], 1)
        status(model, 0, 0, 4)
        self.assertEqual(row("order"), [queue[0]] * 4)
        status(model, 0, 0, 0)
        self.assertEqual(row("order"), [queue[3]] * 4)
        self.assertEqual(lamps["needle0"].rgba[3], 1)
        self.assertEqual(lamps["needle4"].rgba[3], 0)
