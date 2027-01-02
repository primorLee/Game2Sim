"""Confirm the pairing, intervention, interfaces and workspace before loading Kit."""

import unittest
import json
from pathlib import Path
from env.layout import (
    layout,
    active,
    faults,
    fixed,
    tray,
    X,
    ROWS,
    PAD,
    EYE,
    PICK,
    START,
    signed_length,
)
from env.trial import describe
from env import model
from policies.plans import win, lose, shortcut


class Commands:
    ids = (0, 1)

    def __init__(self, s):
        self.rows = []
        self.signs = {k: s[k] for k in ("targets", "direction", "heights", "lines")}

    def move(self, p, t):
        self.rows.append(("move", p, t))

    def drive(self, y, v, shape):
        self.rows.append(("drive", y, v, shape))

    def grip(self, a, *args):
        self.rows.append(("grip", a, args))

    def wait(self, t):
        self.rows.append(("wait", t))


def commands(s, plan):
    c = Commands(s)
    plan(c)
    return c.rows


class Layouts(unittest.TestCase):
    def test_counterbalanced(self):
        for seed in range(0, 160, 2):
            a, b = layout(seed), layout(seed + 1)
            self.assertNotEqual(a, b)
            self.assertEqual(dict(a, lines=a["lines"][::-1]), b)
            self.assertEqual(active(a, ["unequal_lines"]), active(b, ["unequal_lines"]))
            self.assertEqual(
                sum(a["lines"]), sum(active(b, ["unequal_lines"])["lines"])
            )

    def test_geometry_ranges(self):
        for i in range(1000):
            r = describe(i)
            self.assertEqual(r["problems"], [])
            s = r["layout"]
            self.assertGreaterEqual(min(s["lines"]), 209)
            self.assertLessEqual(max(s["lines"]), 281)
            self.assertGreater(0.001 * min(s["lines"]), PICK - START - EYE - PAD)
            self.assertLess(min(s["heights"]), max(s["heights"]))
            self.assertGreater(abs(s["lines"][0] - s["lines"][1]), 28)

    def test_rope_cap(self):
        for mm in (209, 245, 281):
            self.assertAlmostEqual(signed_length(mm) + 0.025, mm * 0.001)

    def test_invalid_seeds_and_rules(self):
        for s in (-1, 0.0, None, False, "1"):
            with self.assertRaises(ValueError):
                layout(s)
        with self.assertRaises(ValueError):
            active(layout(5), ["remove_gravity"])

    def test_bad_dimensions(self):
        for changes in (
            dict(lines=[150, 230]),
            dict(lines=[220, 220]),
            dict(targets=[1100, 1200, 4400]),
            dict(mass_g=351),
            dict(heights=[298, 353]),
            dict(direction=0),
        ):
            self.assertTrue(faults(dict(layout(0), **changes)))

    def test_unique_colliders(self):
        boxes = list(fixed(layout(2))) + list(tray())
        self.assertEqual(len({k for k, _, _ in boxes}), len(boxes))
        self.assertTrue(all(min(e) > 0 for _, _, e in boxes))

    def test_identical_summed_heights_and_timing(self):
        for seed in range(6):
            a, b = commands(layout(seed), win), commands(layout(seed), lose)
            self.assertEqual(len(a), len(b))
            self.assertNotEqual(a, b)
            for x, y in zip(a, b):
                self.assertEqual(x[0], y[0])
                if x[0] != "move":
                    self.assertEqual(x, y)
                    continue
                self.assertAlmostEqual(sum(p[2] for p in x[1]), sum(p[2] for p in y[1]))
                self.assertEqual(x[2], y[2])

    def test_equal_plan_invariant_under_intervention(self):
        for seed in range(20):
            s = layout(seed)
            a = active(s, ["unequal_lines"])
            self.assertEqual(commands(s, lose), commands(a, lose))
            self.assertEqual(commands(a, win), commands(a, lose))
            self.assertNotEqual(commands(s, win), commands(a, win))

    def test_moving_shortcut(self):
        s = layout(6)
        self.assertEqual(sum(r[0] == "drive" for r in commands(s, win)), 3)
        self.assertEqual(sum(r[0] == "drive" for r in commands(s, shortcut)), 5)

    def test_protocol(self):
        task = json.loads(
            (Path(__file__).resolve().parents[1] / "task.json").read_text()
        )
        self.assertEqual(task["robot"]["robots"], 2)
        self.assertEqual(
            task["robot"]["hand"], "dexterous" if model.DEX3 else "gripper"
        )
        self.assertEqual(task["seeds"], list(range(52000, 52016)))

    def test_entire_vertical_reach(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest("NumPy required for IK")
        for h in range(519, 729):
            q = model.ik([X - model.PX, 0, h * 0.001 - model.PZ])
            self.assertEqual(q.shape, (7,))
            self.assertTrue(np.isfinite(q).all())
        with self.assertRaises(ValueError):
            model.ik([2.0, 0.0, 0.0])

    def test_gap(self):
        if not model.DEX3:
            return
        h = model.tool
        for g in range(0, 81, 2):
            values = h.check(h.targets(0.001 * g))
            self.assertAlmostEqual(h.aperture(values), g * 0.001, places=6)
        with self.assertRaises(ValueError):
            h.check([0] * 6)
        with self.assertRaises(ValueError):
            h.check([99] * 7)


if __name__ == "__main__":
    unittest.main()
