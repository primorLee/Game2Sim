"""Fail on a missing bearing surface, a lifted arm or an outdated trace."""

from pathlib import Path
import json
import unittest

from tests.mount_record import validate, inputs_digest

ROOT = Path(__file__).resolve().parents[1]


class MountEvidence(unittest.TestCase):
    def test_coverage(self):
        result = json.loads((ROOT / "results/mount.json").read_text())
        self.assertEqual(result["archives"], 18)
        self.assertEqual(result["frames"], 22713)
        self.assertEqual(result["plate_m"], 0.6011)
        self.assertEqual(result["vertical_tolerance_mm"], 0.45)
        self.assertGreaterEqual(result["min_clearance_bound_mm"], 20)
        self.assertLessEqual(
            result["max_origin_error_mm"], result["vertical_tolerance_mm"]
        )
        self.assertEqual(result["inputs_sha256"], inputs_digest())

    def test_bad_fit(self):
        # Same checks as the USD measurement. Neither height nor overlap alone suffices.
        tol = 0.45 / 1000
        validate(0, 0.021, 10, tol)
        for height, margin, frames in (
            (0.001, 0.030, 10),
            (-0.001, 0.030, 10),
            (0, -0.001, 10),
            (0, 0.019, 10),
            (0, 0.030, 0),
        ):
            with self.subTest(height=height, margin=margin, frames=frames):
                with self.assertRaises(ValueError):
                    validate(height, margin, frames, tol)
