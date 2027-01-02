"""Boundary, intervention, adversarial accounting and layout tests. No graphics."""

import unittest

from env.layout import PORTIONS, faults, layout
from env.rules import Game
from env.trial import describe


def start(off=()):
    g = Game(off)
    g.carry("wood")
    g.stoke(True, True, True)
    return g


def advance(g, contacts, n):
    for _ in range(n):
        g.ticks += 1
        g.tick(contacts)


class Temperature(unittest.TestCase):
    def test_wood_and_stroke_required(self):
        g = Game()
        g.stoke(True, True, True)
        self.assertFalse(g.fire)
        g.carry("wood")
        for cfg in [(True, False, True), (False, True, True), (True, True, False)]:
            g.stoke(*cfg)
            self.assertFalse(g.fire)
        g.stoke(True, True, True)
        self.assertTrue(g.fire)
        g.stoke(False, False, False)
        self.assertTrue(g.fire)

    def test_cold_rack(self):
        g = Game()
        advance(g, {"B1": 0}, 5000)
        self.assertFalse(g.active)
        self.assertEqual(g.heat["B1"], 0)

    def test_last_edible_tick_inclusive_boundaries(self):
        for name, (cook, burn) in [("B1", (2500, 5000)), ("L1", (6000, 12000))]:
            with self.subTest(name=name):
                g = start()
                advance(g, {name: 2}, cook - 1)
                self.assertEqual(g.state[name], "raw")
                advance(g, {name: 2}, 1)
                self.assertEqual(g.state[name], "cooked")
                advance(g, {name: 2}, burn - cook - 1)
                self.assertEqual(g.state[name], "cooked")
                advance(g, {name: 2}, 1)
                self.assertEqual(g.state[name], "coal")
                advance(g, {name: 0}, 190)
                self.assertEqual(g.heat[name], burn)
                self.assertEqual(g.state[name], "coal")

    def test_five_independent_clocks(self):
        g = start()
        order = {n: i for i, n in enumerate(PORTIONS)}
        advance(g, order, 2500)
        self.assertEqual(
            [g.state[n] for n in PORTIONS], ["cooked", "raw", "cooked", "raw", "raw"]
        )
        advance(g, {"L2": 4}, 3500)
        self.assertEqual(g.heat["L2"], 6000)
        self.assertEqual(g.state["L2"], "cooked")
        self.assertEqual(g.state["L3"], "raw")
        self.assertEqual(g.heat["B1"], 2500)
        self.assertEqual(g.score, 0)

    def test_heating_resumes_on_another_bay(self):
        g = start()
        advance(g, {"L1": 2}, 5999)
        advance(g, {}, 350)
        self.assertEqual(g.state["L1"], "raw")
        advance(g, {"L1": 0}, 1)
        self.assertEqual(g.state["L1"], "cooked")
        self.assertEqual(g.events[-1]["exposure"], 6000)

    def test_double_occupancy_pauses_both(self):
        g = start()
        advance(g, {"B2": 0, "L3": 0, "B1": 1}, 275)
        self.assertEqual((g.heat["B2"], g.heat["L3"], g.heat["B1"]), (0, 0, 275))

    def test_invalid_switch_contact_and_index(self):
        with self.assertRaises(ValueError):
            Game(["disable_scoring"])
        for illegal in ({"missing": 0}, {"L1": -1}, {"B1": 5}):
            with self.assertRaises(ValueError):
                start().tick(illegal)


class Tray(unittest.TestCase):
    def serve(self, g, late=False):
        for n in PORTIONS:
            g.carry(n)
        advance(g, {"B1": 0, "L1": 1}, 2500)
        advance(g, {"B1": 0, "L1": 1} if late else {"L1": 1}, 3500)
        advance(g, {"B2": 2, "L2": 3, "L3": 4}, 2500)
        advance(g, {"L2": 3, "L3": 4}, 3500)
        advance(g, {}, 1)
        g.plate(PORTIONS, True)
        return (g.reason, g.score, g.benchmark)

    def test_win(self):
        self.assertEqual(self.serve(start()), ("complete", 5, 100))

    def test_waiting_for_lox_loses_boar(self):
        self.assertEqual(self.serve(start(), True), ("coal", 4, 80))

    def test_disable_only_burn(self):
        g = start(["burn"])
        self.assertEqual(self.serve(g, True), ("complete", 5, 100))
        self.assertEqual(g.heat["B1"], 6000)
        self.assertTrue(g.food_only)

    def test_raw_shortcut_and_diagnostic(self):
        for off, reason, points in (([], "shortcut", 0), (["food_only"], "complete", 100)):
            g = start(off)
            for name in PORTIONS:
                g.carry(name)
            g.plate(PORTIONS, True)
            self.assertEqual((g.reason, g.score, g.benchmark), (reason, 0, points))

    def test_duplicate_and_unlifted_items(self):
        g = start()
        advance(g, {"B1": 0}, 2500)
        advance(g, {}, 1)
        g.plate(["B1", "B1"], False)
        self.assertEqual(g.score, 0)
        g.carry("B1")
        for _ in range(8):
            g.plate(["B1"] * 5, True)
        self.assertFalse(g.over)
        self.assertEqual((g.score, g.benchmark), (1, 20))
        self.assertEqual(sum(e["event"] == "plated" for e in g.events), 1)
        g.plate([], False)
        self.assertEqual((g.score, g.benchmark), (0, 0))
        g.plate(["B1"], False)
        self.assertEqual(g.score, 1)

    def test_terminal_result_cannot_change(self):
        g = start()
        self.serve(g)
        before = len(g.events)
        g.plate([], True)
        g.end("timeout")
        self.assertEqual((len(g.events), g.reason, g.benchmark), (before, "complete", 100))


class Layout(unittest.TestCase):
    def test_variety_and_reproducibility(self):
        test = [describe(seed) for seed in range(160)]
        self.assertTrue(all(not d["problems"] for d in test))
        self.assertEqual(len({str(d["layout"]) for d in test}), 160)
        self.assertGreater(len({str(d["layout"]["columns"]) for d in test}), 60)
        self.assertEqual(test[97], describe(97))
        self.assertTrue(all(d["objects"] == 6 and d["min_gap"] > 0.096 for d in test))

    def test_missing_fuel_and_meat(self):
        for item in ("wood", "B2", "L3"):
            p = layout(8)
            del p["initial"][item]
            self.assertIn("stock", faults(p))

    def test_unreachable_and_outside_table(self):
        p = layout(17)
        p["base"] = 1.8
        p["initial"]["L2"] = [1.3, -0.5]
        self.assertIn("base", faults(p))
        self.assertIn("prep", faults(p))

    def test_broken_placement_and_overlapping_columns(self):
        p = layout(5)
        p["initial"]["L3"] = p["initial"]["B2"]
        self.assertIn("gap", faults(p))
        p["columns"]["L1"] = p["columns"]["B1"]
        self.assertIn("columns", faults(p))
