"""Small checks on the ground probe. Full recomputation needs USD and SciPy."""

import json
from pathlib import Path
import unittest


from tests.ground_probe import inputs


ROOT = Path(__file__).resolve().parents[1]


class Ground(unittest.TestCase):
    def test_source_and_coverage(self):
        record = json.loads((ROOT / "results/ground.json").read_text())
        self.assertEqual(inputs(ROOT), record["input_sha256"])
        self.assertEqual(record["files"], 18)
        self.assertGreater(record["frames"], 20000)
        self.assertGreater(record["loaded_at_least_100N"], 0.99 * record["frames"])

    def test_pose_clearance(self):
        record = json.loads((ROOT / "results/ground.json").read_text())
        self.assertEqual(record["above_5mm"], 0)
        for field in ["lowest_mesh_mm", "loaded_mesh_mm"]:
            quantiles = record[field]
            self.assertEqual(quantiles, sorted(quantiles))
            self.assertGreaterEqual(quantiles[0], -7.0)
            self.assertLessEqual(quantiles[-1], 5.0)
        self.assertAlmostEqual(
            record["highest"][0], record["lowest_mesh_mm"][-1], places=3
        )
        self.assertAlmostEqual(
            record["lowest"][0], record["lowest_mesh_mm"][0], places=3
        )
