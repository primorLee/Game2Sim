"""Recipe semantics and counterfactuals without a physics dependency."""

import unittest

from env.layout import BARS, INGOTS, ORE, PRODUCTS, WOOD, faults, layout
from env.rules import LIMIT, Game


def stage(g, desk, forge=(), output=(), clear=True):
    for n in set(desk) | set(forge):
        g.carry(n)
    return g.evaluate(desk, forge, output, clear, press=clear and g.score >= 3)


def smelt(g):
    for ore in ORE:
        assert stage(g, set(), {ore}) == ({ore}, INGOTS[ore])
    return g


def chest(g, second="Pb2"):
    smelt(g)
    ingredients = set(WOOD) | {"Pb1", second}
    assert stage(g, ingredients) == (ingredients, "chest")
    return g


class Ledger(unittest.TestCase):
    def test_smelting_requires_a_lift_a_clear_gripper_and_the_forge(self):
        g = Game()
        self.assertIsNone(g.evaluate({"ore1"}, {"ore1"}, (), True))
        self.assertIsNone(stage(g, set(), {"ore1"}, clear=False))
        self.assertIsNone(stage(g, {"ore1"}))
        self.assertIsNone(stage(g, {"ore1", "Fe1"}, {"ore1"}))
        self.assertEqual(g.score, 0)
        self.assertEqual(stage(g, set(), {"ore1"}), ({"ore1"}, "Fe3"))
        self.assertIsNone(stage(g, set(), {"ore1"}))
        self.assertNotIn("ore1", g.live)
        self.assertIn("Fe3", g.live)
        self.assertNotIn("Fe3", g.lifted)
        self.assertEqual(g.score, 1)
        with self.assertRaises(ValueError):
            g.craft("smelt", {"ore1"}, "Fe3")

    def test_chest_cost_and_mixed_chest(self):
        g = smelt(Game())
        for invalid in (
            ["wood1", "Fe1", "Fe2"],
            [*WOOD, "Pb1", "Pb1"],
            [*WOOD, "Pb2"],
            [*WOOD, "Pb2", "Fe3", "Fe4"],
        ):
            self.assertIsNone(stage(g, invalid))
        stage(g, [*WOOD, "Pb1", "Fe1"])
        self.assertEqual(g.chest_metals, ("Fe", "Pb"))
        self.assertEqual(g.outputs, ["Fe3", "Fe4", "Fe5", "chest"])
        self.assertEqual(g.live, {"Fe2", "Fe3", "Fe4", "Fe5", "Pb2", "chest"})
        self.assertEqual(g.score, 4)
        self.assertEqual(g.benchmark, 60)
        self.assertFalse(g.over)

    def test_anvil_rule_is_the_only_difference(self):
        for off in [(), ("uniform_anvil",)]:
            g = chest(Game(off), "Fe1")
            remaining = g.live & set(BARS)
            self.assertEqual(len(remaining), 5)
            stage(g, remaining)
            self.assertEqual(g.anvil_metals, ("Fe",) * 4 + ("Pb",))
            if off:
                self.assertIn("anvil", g.live)
                self.assertEqual(g.score, 5)
                self.assertFalse(g.completed)
            else:
                self.assertEqual(g.reason, "mixed_metals")
                self.assertEqual(g.score, 4)
                self.assertTrue(remaining <= g.live)
                self.assertFalse(g.timed_out)

    def test_repeat_does_not_count_as_five(self):
        for off in [(), ("uniform_anvil",), ("distinct_bars",)]:
            g = chest(Game(off))
            group = {"Fe1", "Fe2", "Fe3", "Fe4"}
            stage(g, group)
            stage(g, group)
            self.assertEqual(len(g.placements), 4)
            stage(g, group - {"Fe2"}, clear=False)
            stage(g, group)
            self.assertEqual(len(g.placements), 5)
            self.assertEqual(g.score, 5 if "distinct_bars" in off else 4)

    def test_completion_needs_two_supported_transported_products(self):
        g = chest(Game())
        stage(g, set(BARS[:5]))
        self.assertEqual(g.live, set(PRODUCTS))
        self.assertEqual(g.score, 5)
        self.assertEqual(g.benchmark, 60)
        g.evaluate((), (), PRODUCTS, True)
        self.assertFalse(g.completed)
        for n in PRODUCTS:
            g.carry(n)
        g.evaluate((), (), ["chest"], True)
        self.assertEqual(g.benchmark, 80)
        g.evaluate((), (), ["anvil"], True)
        self.assertFalse(g.completed)
        g.evaluate((), (), PRODUCTS, False)
        self.assertFalse(g.completed)
        g.evaluate((), (), PRODUCTS, True)
        self.assertTrue(g.completed)
        self.assertEqual(g.benchmark, 100)
        self.assertEqual(g.events[-1]["event"], "complete")
        g.end("timeout")
        self.assertFalse(g.timed_out)

    def test_timeout_and_invalid_override(self):
        with self.assertRaises(ValueError):
            Game(("ignore_materials",))
        g = Game()
        g.ticks = LIMIT - 1
        g.tick()
        self.assertFalse(g.over)
        g.ticks += 1
        g.tick()
        self.assertTrue(g.timed_out)
        self.assertEqual(g.score, 0)
        self.assertEqual(g.events[-1]["t"], 420)

    def test_resets_and_faults(self):
        self.assertEqual(len({repr(layout(i)) for i in range(160)}), 160)
        for seed in range(160):
            self.assertEqual(layout(seed), layout(seed))
            self.assertFalse(faults(layout(seed)))
        cfg = layout(0)
        cfg["initial"]["Pb1"] = cfg["initial"]["Fe2"]
        self.assertIn("gap", faults(cfg))
        cfg["initial"]["Pb2"] = [1.3, -0.72]
        self.assertIn("reach", faults(cfg))
        cfg["base"] = 8
        cfg["initial"].pop("Fe1")
        cfg["initial"]["ore1"] = (-0.39, -0.54)
        self.assertTrue({"stock", "base", "drawer"} <= set(faults(cfg)))

    def test_press_is_needed_twice(self):
        g = smelt(Game())
        items = set(WOOD) | {"Pb1", "Pb2"}
        for n in items:
            g.carry(n)
        g.evaluate(items, (), (), True)
        self.assertEqual(g.score, 3)
        g.evaluate(items, (), (), False, True)
        self.assertEqual(g.score, 4)
        for n in BARS[:5]:
            g.carry(n)
        g.evaluate(BARS[:5], (), (), True)
        self.assertEqual(g.score, 4)
        g.evaluate(BARS[:5], (), (), False, True)
        self.assertEqual(g.score, 5)

    def test_every_chest_pair_gives_only_one_viable_allocation(self):
        from itertools import combinations

        outcomes = []
        for first, second in combinations(BARS, 2):
            g = smelt(Game())
            stage(g, [*WOOD, first, second])
            self.assertEqual(g.score, 4)
            stage(g, g.live & set(BARS))
            if g.score == 5:
                outcomes.append((first, second))
            else:
                self.assertEqual(g.reason, "mixed_metals")
        self.assertEqual(outcomes, [("Pb1", "Pb2")])

    def test_end_does_not_consume_on_reject_or_retry(self):
        game = chest(Game(), "Fe1")
        before = game.live.copy()
        stage(game, before & set(BARS))
        total = len(game.events)
        game.evaluate(before, (), (), True)
        self.assertEqual(game.live, before)
        self.assertEqual(len(game.events), total)
