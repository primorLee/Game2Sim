"""Check the mounting chain and repeat the checks on the measured shoe bounds."""

import json
from pathlib import Path
import unittest

from env.mount import BASE_X, FLOOR, TOP, solids


def check_support(parts, low, high):
    level = FLOOR
    for name, (x, y, z), (sx, sy, sz) in parts:
        if min(sx, sy, sz) <= 0 or abs(z - sz / 2 - level) > 1e-6:
            raise ValueError("vertical discontinuity at " + name)
        level = z + sz / 2
    if name != "flange" or abs(level - TOP) > 1e-6 or abs(low[2] - level) > 1e-5:
        raise ValueError("shoe not seated")
    clearance = min(
        low[0] - x + sx / 2, low[1] - y + sy / 2, x + sx / 2 - high[0], y + sy / 2 - high[1]
    )
    if clearance < 0:
        raise ValueError("shoe overhang")
    return clearance


class Mount(unittest.TestCase):
    def setUp(self):
        log = Path(__file__).resolve().parents[1] / "results/mount.json"
        self.record = json.loads(log.read_text())
        self.low, self.high = self.record["shoe_bounds_m"]
        self.parts = list(solids())

    def test_mount(self):
        self.assertEqual(self.record["base_x_m"], BASE_X)
        self.assertEqual(self.record["floor_m"], FLOOR)
        self.assertGreaterEqual(self.record["recordings"], 16)
        self.assertLess(self.record["peak_base_shift_m"], 1e-5)
        self.assertEqual([p[0] for p in self.parts], ["foundation", "column", "flange"])
        clearance = check_support(self.parts, self.low, self.high)
        self.assertAlmostEqual(clearance, self.record["min_edge_clearance_m"], places=6)
        self.assertGreater(clearance, 0.025)

    def test_rejects_small_plate_and_gap(self):
        name, xyz, size = self.parts[-1]
        self.parts[-1] = (name, (BASE_X, 0, xyz[2]), (0.205, 0.205, size[2]))
        with self.assertRaisesRegex(ValueError, "overhang"):
            check_support(self.parts, self.low, self.high)
        with self.assertRaisesRegex(ValueError, "not seated"):
            check_support(list(solids()), self.low[:2] + [0.001], self.high)
        with self.assertRaisesRegex(ValueError, "discontinuity"):
            check_support(self.parts[:1] + self.parts[2:], self.low, self.high)
