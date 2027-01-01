"""Check what a reviewer can verify independently from the stored motion records."""

import gzip
import json
import unittest
from pathlib import Path


class Evidence(unittest.TestCase):
    def test_lid_then_transfers(self):
        recordings = Path(__file__).resolve().parents[1] / "results/games"
        count = 0
        for p in sorted(recordings.glob("win-*.jsonl.gz")):
            with gzip.open(p, "rt", encoding="utf8") as h:
                rows = [json.loads(line) for line in h]
            data = rows[1:-1]
            held = {name for row in data for name in row["held"] if row["parts"][name][2] > 0.10}
            self.assertEqual(len(held), 5, p.name)
            self.assertGreater(max(row["sliders"]["lid"][0] for row in data), 0.158)
            self.assertTrue(any(row["lid_force"] > 0.15 for row in data))
            self.assertEqual(len(data[-1]["display"]["accepted"]), 5)
            self.assertTrue(rows[-1]["result"]["completed"])
            count += 1
        self.assertEqual(count, 16)
