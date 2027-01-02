"""The recordings in results/rounds/ against the table. Needs numpy, and skips itself without it. It fails if a recording is missing."""

import csv
import json
import unittest
from importlib.util import find_spec
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
ROUNDS = sorted((HERE / "results" / "rounds").glob("*.npz"))


@unittest.skipUnless(find_spec("numpy"), "needs numpy")
class Rounds(unittest.TestCase):
    def test_every_recording_is_a_trial_of_the_table(self):
        from env.recording import load

        task = json.loads((HERE / "task.json").read_text(encoding="utf-8"))
        with (HERE / "results" / "trials.csv").open(encoding="utf-8", newline="") as file:
            rows = {(row["plan"], row["seed"]): row for row in csv.DictReader(file) if row["condition"] != "lose_rule_off"}
        seeds = set()
        for path in ROUNDS:
            film = load(path)
            row = rows[film["about"]["plan"], str(film["about"]["seed"])]
            trace = [json.loads(line) for line in (HERE / row["trace_ref"]).read_text(encoding="utf-8").splitlines()]
            self.assertEqual(film["events"], trace, path.name)
            self.assertAlmostEqual(float(film["t"][-1]), float(row["seconds"]), delta=0.01)
            self.assertEqual(int(film["score"][-1]), float(row["source_score"]))
            seeds.add(film["about"]["seed"])
        self.assertEqual(seeds, {int(seed) for _, seed in rows}, "one recording for every seed of the table")
        self.assertLessEqual(set(task["seeds"]), seeds)


if __name__ == "__main__":
    unittest.main()
