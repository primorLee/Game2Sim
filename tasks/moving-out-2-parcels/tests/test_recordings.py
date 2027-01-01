"""Audit published evidence without installing the simulator."""
import csv
import gzip
import json
import unittest
from pathlib import Path


RESULTS = Path(__file__).resolve().parents[1] / "results"


class Recordings(unittest.TestCase):
    def test_each_delivery_crosses_in_the_gripper(self):
        with (RESULTS / "trials.csv").open(encoding="utf-8", newline="") as stream:
            wins = [row for row in csv.DictReader(stream) if row["condition"] == "win"]
        self.assertEqual(len(wins), 16)
        for row in wins:
            with self.subTest(seed=row["seed"]):
                path = RESULTS / "games" / f"win-{row['seed']}.jsonl.gz"
                carried = set()
                with gzip.open(path, "rt", encoding="utf-8") as stream:
                    for line in stream:
                        frame = json.loads(line)
                        if "result" in frame:
                            break
                        for name, (position, _) in frame["parcels"].items():
                            x, _, z = position
                            if abs(x) >= 0.30 or z <= 0.20:
                                continue
                            jaws = {c["link"] for c in frame["contacts"][name]
                                    if c["normal_force_n"] > 0}
                            if {1, 2} <= jaws and name not in frame["floor_parcels"]:
                                carried.add(name)
                result = frame["result"]
                self.assertEqual(carried, set(result["start"]))
                self.assertEqual(len(carried), 5)
                self.assertTrue(result["completed"])
                self.assertAlmostEqual(result["seconds"], float(row["seconds"]), delta=0.001)
                trace = RESULTS.parents[0] / row["trace_ref"]
                self.assertEqual(result["events"], [json.loads(s) for s in trace.read_text().splitlines()])

    def test_relaxed_delivery_counts_a_held_carton(self):
        with gzip.open(RESULTS / "games/shortcut-rule-off-200.jsonl.gz", "rt") as stream:
            result = json.loads(list(stream)[-1])["result"]
        self.assertTrue(result["completed"])
        self.assertTrue(any(e["event"] == "unreleased_credit" and e["parcel"] == "box_5"
                            for e in result["events"]))
