"""Audit the panel controls with the standard library."""

import csv
from collections import Counter
from pathlib import Path
import unittest

import panels
from env.rules import layout


class PanelChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / "results/panels.csv"
        with path.open(encoding="utf8", newline="") as f:
            cls.data = list(csv.DictReader(f))
        cls.grid = {(int(r["seed"]), int(r["swapped"]), r["plan"]): r for r in cls.data}

    def test_native_bands(self):
        for seed in range(4096):
            scene = layout(seed)
            answer = panels.prove(scene)
            self.assertEqual(panels.band(tuple(scene["percent"].items())), answer, seed)

    def test_paired_reset(self):
        self.assertEqual(len(self.data), 192)
        self.assertEqual(len(self.grid), 192)
        for seed in panels.SEEDS:
            a, b = panels.check(seed)
            self.assertEqual(
                list(a["positions"].values()), list(b["positions"].values())
            )
            self.assertEqual(list(a["percent"].values()), list(b["percent"].values()))
            self.assertEqual(sum(u != v for u, v in zip(a["percent"], b["percent"])), 2)
            correct = [panels.prove(q) for q in (a, b)]
            self.assertEqual(len(correct[0] ^ correct[1]), 2)
            for flip, q in enumerate((a, b)):
                pct = q["percent"]
                for policy in panels.POLICIES:
                    r = self.grid[seed, flip, policy]
                    self.assertEqual(r["foods"].split(), list(pct))
                    self.assertEqual(
                        list(map(int, r["percentages"].split())), list(pct.values())
                    )
                    self.assertEqual(r["required"], panels.label(correct[flip]))
                    ok = r["selected"] == r["required"]
                    self.assertEqual(r["end"], "preserved" if ok else "rotted")
                    self.assertEqual(int(r["score"]), 100 if ok else 80)
                    self.assertEqual(int(r["completed"]), int(ok))
                    self.assertEqual(float(r["margin_days"]) > 0, ok)
                    self.assertTrue(0 < float(r["seconds"]) < 75)
                    self.assertTrue(0.05 < float(r["press_N"]) < 5)
                    for key in ("sha256", "commands_sha256"):
                        self.assertRegex(r[key], "^[a-f0-9]{64}$")

    def test_blind_selections(self):
        totals = Counter()
        for seed in panels.SEEDS:
            self.assertEqual(
                self.grid[seed, 0, "days"]["sha256"],
                self.grid[seed, 0, "band"]["sha256"],
            )
            for plan in panels.POLICIES:
                left, right = (self.grid[seed, i, plan] for i in (0, 1))
                self.assertEqual(left["selected"] == right["selected"], plan != "days")
                totals[plan] += int(left["completed"]) * int(right["completed"])
                if plan != "days":
                    self.assertLessEqual(
                        abs(float(left["seconds"]) - float(right["seconds"])), 0.002001
                    )
        self.assertEqual(totals, Counter(days=32, band=0, lowest=0))
        self.assertEqual(
            sum(int(self.grid[i, 1, "lowest"]["completed"]) for i in panels.SEEDS), 22
        )
