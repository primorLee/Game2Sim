"""Read each table row and inspect its own trace without a simulator."""

import csv
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "results/trials.csv").open(encoding="utf-8-sig") as stream:
            cls.rows = list(csv.DictReader(stream))
        cls.card = json.loads((ROOT / "task.json").read_text())

    def test_paired_schedule(self):
        starts = set()
        self.assertEqual(len(self.rows), 64)
        for seed in self.card["seeds"]:
            rows = [r for r in self.rows if int(r["seed"]) == seed]
            self.assertEqual(
                {r["condition"] for r in rows}, {"win", "lose", "lose_rule_off", "shortcut"}
            )
            self.assertEqual(len({r["start"] for r in rows}), 1)
            starts.add(rows[0]["start"])
        self.assertEqual(len(starts), 16)

    def test_no_skipped_events(self):
        for row in self.rows:
            trace = ROOT / "results/traces" / f"{row['condition']}-{row['seed']}-0.jsonl"
            self.assertEqual(trace.relative_to(ROOT).as_posix(), row["trace_ref"])
            e = [json.loads(line) for line in trace.read_text().splitlines()]
            case = row["condition"]
            self.assertEqual(e[0]["event"], "reset")
            self.assertEqual(e[0]["seed"], int(row["seed"]))
            self.assertEqual(e[-1]["event"], row["notes"])
            self.assertEqual(e[-1]["t"], float(row["seconds"]))
            self.assertEqual([v["t"] for v in e], sorted(v["t"] for v in e))
            self.assertEqual(bool(row["prohibited_action"]), case == "shortcut")
            self.assertEqual(row["completed"] == "1", case in ("win", "lose_rule_off"))
            self.assertEqual(
                row["timed_out"] == "1",
                case == "lose" and self.card["tested_rule"] == "dark_decay",
            )
            self.specific(row, e)

    def test_record_checksums_present(self):
        state_files = sorted((ROOT / "results/states").glob("win-*.npz"))
        self.assertEqual({p.stem for p in state_files}, {f"win-{n}" for n in self.card["seeds"]})
        audit = json.loads((ROOT / "results/audit.json").read_text())
        self.assertEqual(audit["inspected"], 64)
        self.assertEqual(audit["paired_dynamics"], 16)
        self.assertEqual(len(audit["sha256"]), 64)
        import hashlib

        for p in (ROOT / "results/states").glob("*.npz"):
            if p.stem.startswith("slip-"):
                continue
            self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(), audit["sha256"][p.name])


    def test_withdrawn_credit_and_recovery(self):
        from extras import inventory

        add = dict(event="stored", item="meat", slot=1)
        lose = dict(event="displaced", item="meat", slot=1)
        end = dict(event="day_four", slots={"meat": 1, "carrot": None})
        self.assertEqual(inventory([add, lose]), ({}, 1))
        self.assertEqual(inventory([add, lose, add, end]), ({"meat": 1}, 1))
        with self.assertRaises(ValueError):
            inventory([add, lose, end])
        with self.assertRaises(ValueError):
            inventory([add, add])

    def test_other_runs(self):
        with (ROOT / "results/robustness.csv").open() as f:
            rows = list(csv.DictReader(f))
        groups = {
            name: self.card["seeds"]
            for name in ("new_percentages", "omit_allowed", "fine_win", "fine_lose")
        }
        groups["unseen"] = range(13000, 13120)
        expected = {(g, s) for g, seeds in groups.items() for s in seeds}
        self.assertEqual(len(rows), len(expected))
        self.assertEqual({(r["group"], int(r["seed"])) for r in rows}, expected)
        for row in rows:
            self.assertEqual(row["ok"] == "1", row["group"] != "fine_lose")
            self.assertEqual(row["end"], "rotted" if row["group"] == "fine_lose" else "preserved")
            self.assertEqual(
                float(row["dt_s"]), 0.001 if row["group"].startswith("fine_") else 0.002
            )
            self.assertEqual(int(row["packed"]), 4 if row["group"] == "omit_allowed" else 5)
            self.assertRegex(row["sha256"], r"^[a-f0-9]{64}$")

    def specific(self, row, events):
        n = 4 if row["condition"] == "shortcut" else 5
        lifts = {e["item"]: e for e in events if e["event"] == "lift"}
        placed = {e["item"]: e for e in events if e["event"] == "stored"}
        self.assertEqual(len(lifts), n)
        self.assertEqual(set(placed), set(lifts))
        self.assertEqual(len({e["slot"] for e in placed.values()}), n)
        for key, e in lifts.items():
            self.assertLess(e["t"], placed[key]["t"])
            self.assertGreater(e["height_mm"], 115.0)
            self.assertGreater(min(e["normals_N"]), 0.01)
            self.assertLessEqual(placed[key]["error_mm"], 22)
        opened, sealed = [e for e in events if e["event"] in ("opened", "sealed")]
        self.assertGreaterEqual(opened["mm"], 255.0)
        self.assertLessEqual(sealed["mm"], 8.0)
        self.assertGreaterEqual(min(opened["loaded_mm"], sealed["loaded_mm"]), 160.0)
        self.assertLess(opened["t"], min(e["t"] for e in lifts.values()))
        self.assertLess(max(e["t"] for e in placed.values()), sealed["t"])
        button = [e for e in events if e["event"] in ("press", "release")]
        self.assertEqual(len(button), 2)
        self.assertLess(sealed["t"], button[0]["t"])
        self.assertGreater(button[0]["mm"], 7.0)
        self.assertLess(button[1]["peak_mm"], 11.0)
        self.assertLess(button[1]["rest_mm"], 1.0)
        if n == 5:
            day = next(e for e in events if e["event"] == "day_four")
            self.assertEqual(
                sum(v > 0 for v in day["margin_days"].values()), int(row["source_score"])
            )
        else:
            self.assertEqual(row["notes"], "incomplete_storage")
        self.assertEqual(int(row["benchmark_score"]), int(row["source_score"]) * 20)
