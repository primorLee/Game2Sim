"""The alternate hand must change mechanics without changing the sampled game."""

import csv
import hashlib
import unittest
from pathlib import Path

from env import hand
from dexterity import schedule, path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"


def read(name):
    with (OUT / name).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


class Crossover(unittest.TestCase):
    def test_limits_and_sensor(self):
        from unittest.mock import patch

        with patch.object(hand, "DEX3", True):
            opening = []
            for mm in range(81):
                q = hand.check(hand.targets(mm * 0.001))
                self.assertEqual(len(q), 7)
                opening.append(hand.aperture(q))
            self.assertTrue(all(x < y for x, y in zip(opening, opening[1:])))
            self.assertLess(max(abs(n * 0.001 - x) for n, x in enumerate(opening)), 0.002)
            for q in ((0,) * 6, (0,) * 8, (float("nan"),) + (0,) * 6, (9,) + (0,) * 6):
                with self.assertRaises(ValueError):
                    hand.check(q)
            for gap in (-0.001, 0.081):
                with self.assertRaises(ValueError):
                    hand.targets(gap)

    def test_all_resets_and_repeats(self):
        rows = read("dexterity.csv")
        base = {(int(r["seed"]), r["condition"]): r for r in read("trials.csv")}
        self.assertEqual(len(rows), 64)
        self.assertEqual(set(base), {(int(r["seed"]), r["condition"]) for r in rows})
        self.assertEqual(len({r["sha256"] for r in rows}), 64)
        for row in rows:
            seed = int(row["seed"])
            arm = base[seed, row["condition"]]
            self.assertEqual(row["start"], arm["start"])
            self.assertEqual(row["sha256"], row["repeat"])
            self.assertEqual(len(row["repeat"]), 64)
            self.assertEqual(float(arm["seconds"]), float(row["gripper_s"]))
            self.assertEqual(float(arm["benchmark_score"]), float(row["gripper_points"]))
            self.assertEqual(row["gripper_end"], arm["notes"])
            self.assertEqual(row["ok"] == "1", row["condition"] in ("win", "lose_rule_off"))
            if row["condition"] == "win":
                self.assertGreater(float(row["finger_rad"]), 0)
                self.assertGreater(float(row["middle_Ns"]), 0)
                self.assertGreater(float(row["index_Ns"]), 0)
                self.assertEqual(
                    (row["three_loaded"], row["lifts"], row["stored"]), ("5", "5", "5")
                )
                self.assertGreater(float(row["thumb_Ns"]), 0)
        example = next(schedule("matrix"))
        first = next(
            r for r in rows if int(r["seed"]) == example[1] and r["condition"] == example[2]
        )
        log = path(OUT / "hand", example)
        self.assertEqual(hashlib.sha256(log.read_bytes()).hexdigest(), first["sha256"])

    def test_calibration_pairs(self):
        records = read("hand_controls.csv")
        lookup = {(int(r["seed"]), r["mode"]): r for r in records}
        self.assertEqual(len(lookup), 24)
        self.assertEqual(set(lookup), {(i, m) for m, i, _ in schedule("probe")})
        for seed in sorted({k[0] for k in lookup}):
            a, b = lookup[seed, "paired"], lookup[seed, "open_thumb"]
            self.assertEqual(a["start"], b["start"])
            self.assertEqual(a["ok"], "1")
            self.assertEqual(b["end"], "open_box")
            self.assertGreaterEqual(float(a["slide_mm"]), 255)
            self.assertLess(float(b["slide_mm"]), 255)
