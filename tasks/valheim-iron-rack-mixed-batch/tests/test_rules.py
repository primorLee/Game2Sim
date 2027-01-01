"""Independent clocks, terminal support and paired control."""

import unittest

from env.layout import layout
from env.rules import Game


class Rules(unittest.TestCase):
    def test_thresholds(self):
        for i, cook, burn in [(0, 2500, 5000), (1, 6000, 12000)]:
            g = Game()
            for ticks, edible in [
                (cook - 1, False),
                (cook, True),
                (burn - 1, True),
                (burn, False),
            ]:
                g.heat[i] = ticks - 1
                g.sample(i, 0, False, False)
                self.assertEqual(g.edible(i), edible)

    def test_off(self):
        g = Game(["burn"])
        g.heat[0] = 4999
        g.sample(0, -2, False, False)
        self.assertTrue(g.edible(0))
        self.assertFalse(g.edible(2))
        self.assertEqual(g.score, 0)
        with self.assertRaises(ValueError):
            Game(["time"])

    def test_pause(self):
        g = Game()
        for k in range(8):
            g.sample(1, None if k % 2 else 0, False, False)
        self.assertEqual(g.heat, [0, 4, 0, 0, 0])

    def test_transport(self):
        g = Game()
        g.heat[0] = 2720
        for _ in range(45):
            g.sample(0, None, True, False)
        self.assertEqual(g.score, 0)
        for j in range(2):
            g.sample(0, None, False, True)
            self.assertEqual(g.score, 0)
            for _ in range(39):
                g.sample(0, None, True, False)
            self.assertEqual(g.score, 0)
            g.sample(0, None, True, False)
            self.assertEqual(g.score, 1)
        self.assertEqual(sum(e["event"] == "delivered" for e in g.events), 1)

    def test_bad_food(self):
        g = Game()
        g.heat[0] = 5000
        for i in range(5):
            g.sample(i, None, False, True)
            for _ in range(50):
                g.sample(i, None, True, False)
        self.assertEqual(g.score, 0)

    def test_layout(self):
        self.assertEqual(len({repr(layout(i)) for i in range(16)}), 16)
        for i in range(16):
            self.assertEqual(layout(i), layout(i))
            for _, _, y in layout(i)["raw"]:
                self.assertLess(-y - 0.121, 0.52)

    def test_two_cuts_cannot_share_a_bay(self):
        from env.rules import exclusive_slots

        self.assertEqual(
            exclusive_slots([0, 0, None, -1, 2]), [None, None, None, -1, 2]
        )
        self.assertEqual(exclusive_slots([-2, -1, 0, 1, 2]), [-2, -1, 0, 1, 2])

    def test_raw_ablation_preserves_spoilage(self):
        g = Game(("cooked_only",))
        for i in range(2):
            g.sample(i, None, False, True)
            for _ in range(40):
                g.sample(i, None, True, False)
        self.assertEqual(g.score, 2)
        self.assertFalse(g.edible(0))
        g.heat[0] = 5000
        self.assertFalse(g.acceptable(0))
        self.assertEqual(g.score, 1)

    def test_loaded_geometry(self):
        from env.layout import faults

        for i in range(160):
            self.assertEqual(faults(layout(i)), [])
        cfg = layout(0)
        cfg["raw"][0] = cfg["raw"][1]
        self.assertTrue({"clearance", "inventory"} <= set(faults(cfg)))
        cfg["raw"][0] = ("boar", 0, -0.81)
        cfg["tray"] = 0.10
        self.assertTrue({"reach", "board support", "tray support"} <= set(faults(cfg)))
        cfg["base"] = 4
        self.assertIn("base", faults(cfg))

    def test_coal_is_irreversible_after_regrasp(self):
        g = Game()
        g.heat[1] = 11999
        g.sample(1, 0, False, False)
        g.sample(1, None, False, True)
        for _ in range(100):
            g.sample(1, None, True, False)
        self.assertEqual(g.heat[1], 12000)
        self.assertEqual(g.score, 0)
        g.sample(1, 2, False, False)
        self.assertEqual(g.heat[1], 12001)
        self.assertFalse(g.edible(1))
        self.assertEqual(sum(e["event"] == "coal" for e in g.events), 1)

    def test_same_handling_different_retrieval_trigger(self):
        from policies.plans import lose, win

        class Spy:
            def __init__(self):
                self.calls = []

            def move(self, *args):
                self.calls.append(args)

            def transfer(self, *args):
                self.calls.append(args)

        a, b = Spy(), Spy()
        win(a)
        lose(b)
        self.assertEqual([p[:2] for p in a.calls], [p[:2] for p in b.calls])
        self.assertEqual(
            [(p, q) for p, q in zip(a.calls, b.calls) if p != q],
            [((0, "tray", (0, 25)), (0, "tray", (1, 60)))],
        )
