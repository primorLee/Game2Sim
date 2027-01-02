"""The capacity diagnostic keeps nominal geometry and restores official timing."""

import csv
from pathlib import Path
import unittest
import choice
from env import rules, trial

ROOT = Path(__file__).resolve().parents[1]


class Capacity(unittest.TestCase):
    def test_scoped_capacity(self):
        base = rules.layout(12000)
        with self.assertRaisesRegex(RuntimeError, "exiting"):
            with choice.reserve(26.0):
                self.assertEqual(trial.CAP, 26.0)
                self.assertEqual(rules.advance(25.9, 1, True, 0.02), (26.0, 1))
                self.assertEqual(rules.layout(12000), base)
                raise RuntimeError("exiting")
        self.assertEqual((rules.CAP, trial.CAP), (13.4, 13.4))

    def test_capacity_pairs(self):
        with (ROOT / "results/choice.csv").open() as f:
            pairs = list(csv.DictReader(f))
        jobs = {(int(r["seed"]), float(r["capacity_s"]), r["plan"]) for r in pairs}
        self.assertEqual(jobs, set(choice.schedule(range(12000, 12016))))
        self.assertEqual(len(jobs), len(pairs))
        for row in pairs:
            self.assertRegex(row["sha256"], r"^[a-f0-9]{64}$")
            if row["completed"] == "1":
                self.assertEqual((row["plates"], row["pushes"], row["end"]), ("2", "2", "escaped"))
            if row["capacity_s"] == "13.4":
                self.assertEqual(row["completed"] == "1", row["plan"] == "win")
