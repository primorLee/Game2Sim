"""Check motion evidence against the game events and official trial table."""

import csv
import gzip
import json
import unittest
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]


class Evidence(unittest.TestCase):
    def test_motion_and_results(self):
        with (TASK / "task.json").open(encoding="utf8") as f:
            task = json.load(f)
        with (TASK / "results/trials.csv").open(encoding="utf8") as f:
            rows = list(csv.DictReader(f))
        by_plan = {(r["plan"], int(r["seed"])): r for r in rows if r["condition"] != "lose_rule_off"}
        wins = set()
        controls = 0
        for path in sorted((TASK / "results/games").glob("*.jsonl.gz")):
            with self.subTest(record=path.name):
                with gzip.open(path, "rt", encoding="utf8") as f:
                    header = json.loads(next(f))
                    frames = [json.loads(line) for line in f]
                result = frames.pop()["result"]
                self.assertEqual(header["layout"], result["start"])
                self.assertEqual(frames[0]["tick"], 0)
                self.assertAlmostEqual(frames[-1]["seconds"], result["seconds"], places=5)
                self.assertEqual(frames[-1]["display"]["progress"], result["benchmark_score"])
                self.assertEqual([ev for row in frames for ev in row["events"]], result["events"])
                self.assertTrue(
                    all(0 <= b["tick"] - a["tick"] <= 12 for a, b in zip(frames, frames[1:]))  # noqa: RUF007 - Python 3.9
                )
                plan, seed = header["plan"], header["seed"]
                if header["rules_off"]:
                    self.assertEqual(header["rules_off"], ["press"])
                    self.assertTrue(result["completed"])
                    self.assertTrue(
                        set(task["prohibited_events"]) & {e["event"] for e in result["events"]}
                    )
                    controls += 1
                    continue
                row = by_plan[plan, seed]
                self.assertAlmostEqual(result["seconds"], float(row["seconds"]), delta=0.00051)
                self.assertEqual(result["completed"], row["completed"] == "1")
                self.assertAlmostEqual(result["source_score"], float(row["source_score"]))
                if plan != task["plans"]["win"]:
                    continue
                wins.add(seed)
                lifted = {
                    name for frame in frames for name in frame["held"] if frame["parts"][name][2] > 0.10
                }
                self.assertEqual(lifted, {f"ore_{n}" for n in range(4)})
                self.assertIn("belt_pair_supported", [e["event"] for e in result["events"]])
                for item in ("belt0", "belt1"):
                    self.assertTrue(
                        any(
                            {c[0], c[1]} == {item, "belt_tray"} and c[-1] > 0.01
                            for c in frames[-1]["contacts"]
                        )
                    )
        self.assertEqual(wins, set(task["seeds"]))
        self.assertEqual(controls, 1)
