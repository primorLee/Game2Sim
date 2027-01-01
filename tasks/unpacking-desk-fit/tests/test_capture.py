"""Verify each successful recording against the event log, including both fingers."""

import csv
import gzip
import json
from pathlib import Path
import unittest

from env.layout import NAMES


TASK = Path(__file__).resolve().parents[1]


class PublishedRuns(unittest.TestCase):
    def test_lift_and_result(self):
        with (TASK / "results/trials.csv").open(newline="") as stream:
            wins = [row for row in csv.DictReader(stream) if row["condition"] == "win"]
        self.assertEqual(len(wins), 16)
        for row in wins:
            with self.subTest(seed=row["seed"]):
                recording = TASK / "results/games" / f"win-{row['seed']}.jsonl.gz"
                lifted = set()
                pressed = opened = False
                with gzip.open(recording, "rt", encoding="utf-8") as stream:
                    for line in stream:
                        frame = json.loads(line)
                        if "result" in frame:
                            break
                        pressed |= frame["cover_contact_n"] > 0.01
                        opened |= pressed and frame["opened"] and frame["cover"][0] > 0.38
                        for name, (xyz, _) in frame["poses"].items():
                            if xyz[2] <= 0.17 or name in frame["on_table"]:
                                continue
                            contacts = {
                                link for link, force in frame["finger_forces"][name] if force > 0
                            }
                            if {3, 4}.issubset(contacts):
                                lifted.add(name)
                self.assertTrue(opened)
                self.assertEqual(lifted, set(NAMES))
                result = frame["result"]
                self.assertTrue(result["completed"])
                self.assertAlmostEqual(result["seconds"], float(row["seconds"]), delta=0.001)
                trace = (TASK / row["trace_ref"]).read_text(encoding="utf-8")
                self.assertEqual(result["events"], [json.loads(line) for line in trace.splitlines()])
