"""Check the complete follow-up, including failed attempts and truncated orders."""

from collections import Counter
import csv
from pathlib import Path
import unittest

from env.rules import judge, layout
from experiments import schedule


RESULTS = Path(__file__).resolve().parents[1] / "results"
ORDERS = {"backtrack": "BNBBBF", "detour": "BFNBBB"}
SEEDS = range(41000, 41120)


def read(name):
    with (RESULTS / (name + ".csv")).open(newline="") as f:
        return list(csv.DictReader(f))


class RouteComparison(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = read("routes")

    def test_whole_panel(self):
        want = Counter((seed, plan) for seed in SEEDS for plan in ORDERS)
        got = Counter((int(r["seed"]), r["condition"]) for r in self.rows)
        self.assertEqual(got, want)
        self.assertEqual(
            Counter(schedule("routes")),
            Counter(
                (plan, seed, plan, "", 0.002, "standard", 64) for seed, plan in want
            ),
        )

    def test_controlled_swap(self):
        ref = {int(r["seed"]): r for r in read("reserve")}
        for seed in SEEDS[::2]:
            a = layout(seed)
            b = layout(seed + 1)
            self.assertEqual(dict(a, leaks=a["leaks"][::-1]), b)
        for r in self.rows:
            i = int(r["seed"])
            start = layout(i)
            self.assertEqual(r["condition"], r["plan"])
            self.assertEqual([float(r["near"]), float(r["far"])], start["leaks"])
            self.assertEqual(float(r["side_m"]), start["bay"])
            for k in ("dt_s", "profile", "limit_s", "off", "near", "far", "side_m"):
                self.assertEqual(r[k], ref[i][k])
            self.assertEqual(
                (r["dt_s"], r["profile"], r["limit_s"], r["off"]),
                ("0.002", "standard", "64", ""),
            )
            for k in ("actions", "sha256"):
                self.assertRegex(r[k], r"^[0-9a-f]{64}$")

    def test_elapsed_work(self):
        for r in self.rows:
            with self.subTest(seed=r["seed"], plan=r["plan"]):
                order = r["order"]
                self.assertTrue(ORDERS[r["plan"]].startswith(order))
                t = float(r["seconds"])
                self.assertGreater(t, 0)
                self.assertLessEqual(t, 64)
                self.assertAlmostEqual(t * 500, round(t * 500))
                self.assertEqual(
                    sum(r[s] != "" for s in ("near_s", "far_s")),
                    order.count("N") + order.count("F"),
                )
                self.assertEqual(int(r["bails"]), order.count("B"))
                self.assertLessEqual(int(r["full"]), int(r["bails"]))
                self.assertLessEqual(int(r["bails"]), int(r["tipped"]))
                self.assertLessEqual(int(r["tipped"]), 4)
                kept = int(r["retained"])
                self.assertLessEqual(kept, 9 * int(r["tipped"]))
                self.assertGreaterEqual(kept, 9 * int(r["full"]))
                self.assertEqual(kept > 0, r["first_drop_s"] != "")
                self.assertEqual(
                    int(r["points"]),
                    judge(len(order) - order.count("B"), kept, r["end"] == "safe"),
                )

    def test_stopping_rule(self):
        for r in self.rows:
            level = float(r["water"])
            self.assertGreaterEqual(level, 0)
            self.assertIn(
                r["end"],
                {
                    "safe",
                    "bell",
                    "sank",
                    "body_push",
                    "fell",
                    "off_deck",
                    "loose_patch",
                    "inboard",
                    "stopped",
                },
            )
            self.assertEqual(int(r["ok"]), int(r["end"] == "safe"))
            self.assertEqual(r["end"] == "sank", level >= 36)
            if r["end"] == "safe":
                self.assertLessEqual(level, 8)
                self.assertIn("N", r["order"])
                self.assertIn("F", r["order"])
                self.assertEqual(int(r["releases"]), len(r["order"]))
            if r["end"] == "bell":
                self.assertEqual(float(r["seconds"]), 64)
            if r["end"] == "body_push":
                self.assertGreaterEqual(float(r["body_Ns"]), 0.05)

    def test_step_size_at_the_route_boundary(self):
        extra = read("boundary")
        self.assertEqual(
            Counter((int(r["seed"]), r["condition"]) for r in extra),
            Counter((i, k) for i in (41110, 41111) for k in ("baseline", "refined")),
        )
        original = {int(r["seed"]): r for r in self.rows if r["plan"] == "backtrack"}
        for row in extra:
            i = int(row["seed"])
            control = original[i]
            self.assertEqual(row["plan"], "backtrack")
            for key in ("near", "far", "off", "profile", "side_m", "limit_s"):
                self.assertEqual(row[key], control[key])
            if row["condition"] == "baseline":
                self.assertEqual(row["dt_s"], "0.002")
                self.assertEqual(row["sha256"], control["sha256"])
            else:
                self.assertEqual(row["dt_s"], "0.001")
            self.assertEqual(row["end"] == "safe", row["ok"] == "1")
            self.assertEqual(row["end"] == "sank", float(row["water"]) >= 36)
            # On 41110 all 36 balls leave while the level is positive.
            # Reconstruct final water directly from the two independent seals.
            if row["near_s"] and row["far_s"] and row["retained"] == "36":
                net = 30 - 36
                for leak in ("near", "far"):
                    net += float(row[leak]) * float(row[leak + "_s"])
                self.assertAlmostEqual(float(row["water"]), net, places=5)
                self.assertEqual(row["ok"] == "1", net <= 8)
