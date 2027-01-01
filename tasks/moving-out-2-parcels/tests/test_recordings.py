"""Verify the submitted dataset independently of the simulator."""

import csv
import gzip
import json
import unittest
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]


class Motion(unittest.TestCase):
    def test_all_wins(self):
        with (TASK / "results/trials.csv").open(encoding="utf8") as f:
            table = {int(r["seed"]): r for r in csv.DictReader(f) if r["condition"] == "win"}
        self.assertEqual(len(table), 16)
        for seed, trial in table.items():
            with self.subTest(seed=seed):  # noqa: SIM117 - Python 3.9
                with gzip.open(TASK / f"results/games/win-{seed}.jsonl.gz", "rt", encoding="utf8") as f:
                    header = json.loads(next(f))
                    self.assertEqual(header["seed"], seed)
                    names = set(header["layout"])
                    lifted = set()
                    events = []
                    last = 0
                    seen = 0
                    for line in f:
                        row = json.loads(line)
                        if "result" in row:
                            result = row["result"]
                            break
                        self.assertTrue(0 <= row["tick"] - last <= 12)
                        last = row["tick"]
                        seen += 1
                        events.extend(row["events"])
                        for key in row["held"]:
                            if row["parts"][key][2] > 0.114:
                                lifted.add(key)
                        end = row
                    self.assertGreater(seen, 2000)
                    self.assertEqual(lifted, names)
                    self.assertEqual(set(end["credited"]), names)
                    self.assertEqual(events, result["events"])
                    self.assertTrue(result["completed"])
                    self.assertAlmostEqual(result["seconds"], float(trial["seconds"]), delta=0.00051)
                    self.assertFalse(end["held"])
                    for key in names:
                        self.assertTrue(
                            any({c[0], c[1]} == {key, "floor"} and c[-1] > 0 for c in end["contacts"])
                        )

    def test_holdout_and_diagnostic(self):
        for tag, passes in (("shortcut", False), ("shortcut-rule-off", True)):
            with gzip.open(TASK / f"results/games/{tag}-200.jsonl.gz", "rt", encoding="utf8") as stream:
                result = json.loads(next(reversed(list(stream))))["result"]
            self.assertEqual(result["completed"], passes)
            self.assertEqual(any(e["event"] == "unreleased_credit" for e in result["events"]), passes)
