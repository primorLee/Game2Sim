"""Cross-check the small public tables without relying on the ignored full recordings."""

import csv
import hashlib
import json
import math
import unittest
from pathlib import Path

from env.fixtures import BAGS
from env.robot import CONTROL_S
from env.rules import NUMBERS

TASK = Path(__file__).resolve().parents[1]
OUT = TASK / "results"
SEEDS = json.loads((TASK / "task.json").read_text(encoding="utf-8"))["seeds"]


def records(name):
    with (OUT / f"{name}.csv").open(encoding="utf-8") as file:
        return list(csv.DictReader(file))


@unittest.skipUnless((OUT / "controls.csv").is_file(), "requires the completed reference audit")
class Evidence(unittest.TestCase):
    def setUp(self):
        self.rows = {(r["condition"], int(r["seed"])): r for r in records("trials")}

    def test_matched_starts_and_alarms(self):
        controls = records("controls")
        self.assertEqual([int(r["seed"]) for r in controls], SEEDS)
        for c in controls:
            seed = int(c["seed"])
            for kind in ("win", "lose", "lose_rule_off", "shortcut"):
                row = self.rows[kind, seed]
                self.assertEqual(row["start"], c["start"])
                trace = (TASK / row["trace_ref"]).read_text(encoding="utf-8").splitlines()
                first, last = json.loads(trace[0]), json.loads(trace[-1])
                self.assertEqual(first["off"], ["stealth_detection"] if kind == "lose_rule_off" else [])
                self.assertEqual(last["t"], float(row["seconds"]))
                self.assertEqual(row["notes"], last["event"])
                if kind == "lose":
                    self.assertEqual(last["event"], "alarm_triggered")
                    self.assertEqual(last["t"], float(c["alarm_s"]))
                    for key in ("guard", "cctv"):
                        self.assertEqual(last[key], int(c[key]))
                elif kind == "shortcut":
                    self.assertEqual(last["event"], "laser_alarm")
                    self.assertEqual(last["t"], float(c["laser_s"]))
                else:
                    self.assertEqual(last["event"], "completed")
                    self.assertEqual(last["score"], 6)
            self.assertEqual(c["idle_end"], "timed_out")
            self.assertEqual(float(c["idle_s"]), NUMBERS["time_limit"][1])
            self.assertAlmostEqual(float(c["win_s"]) - float(c["express_off_s"]), float(c["saved_s"]))
            self.assertGreater(float(c["saved_s"]), 0)
            for leg, alarm in (("rush", "alarm_s"), ("express", "laser_s")):
                self.assertEqual(int(c[f"matched_{leg}_frames"]), math.ceil(round(float(c[alarm]) * 20, 6)))

    def test_every_delivery_has_contact_and_one_credit(self):
        rows = records("handling")
        measured = {(r["condition"], int(r["seed"]), r["bag"]): r for r in rows}
        self.assertEqual(len(measured), len(rows))
        expected = {key for key, r in self.rows.items() if r["completed"] == "1"}
        expected.update(("express_off", s) for s in SEEDS)
        self.assertEqual(set(measured), {(kind, seed, bag) for kind, seed in expected for bag in BAGS})
        for kind, seed in expected:
            evidence = [measured[kind, seed, bag] for bag in BAGS]
            for row in evidence:
                self.assertLess(float(row["grip_motion_mm"]), 3)
                self.assertLess(float(row["placement_mm"]), 5)
                self.assertGreater(float(row["min_pad_n"]), 1)
                self.assertGreater(int(row["contact_samples"]), 0)
            if kind != "express_off":
                lines = (TASK / self.rows[kind, seed]["trace_ref"]).read_text(encoding="utf-8").splitlines()
                events = [json.loads(line) for line in lines]
                for event, field in (("lifted", "lift_s"), ("bag_secured", "secured_s")):
                    self.assertEqual(
                        [(e["bag"], e["t"]) for e in events if e["event"] == event],
                        [(r["bag"], float(r[field])) for r in evidence],
                    )

    def test_replay_and_clock_provenance(self):
        repeats = records("replay")
        self.assertEqual([int(r["seed"]) for r in repeats], [0, 1])
        for r in repeats:
            row = self.rows["win", int(r["seed"])]
            self.assertEqual((r["start"], r["seconds"]), (row["start"], row["seconds"]))
            self.assertEqual(r["sha256_before"], r["sha256_after"])
        self.assertEqual(
            hashlib.sha256((OUT / "games/win-0.json.gz").read_bytes()).hexdigest(),
            repeats[0]["sha256_before"],
        )
        build = records("build_clock")
        self.assertEqual([int(r["seed"]) for r in build], list(range(20, 36)))
        self.assertTrue(all(int(r["secured"]) == len(BAGS) for r in build))
        slowest = max(float(r["seconds"]) for r in build)
        self.assertEqual(math.ceil(slowest * 1.5 / 10) * 10, NUMBERS["time_limit"][1])

    def test_state_log_manifest_covers_the_table(self):
        lines = (OUT / "recordings.sha256").read_text(encoding="ascii").splitlines()
        checksums = {}
        for entry in lines:
            digest, name = entry.split("  ")
            self.assertRegex(digest, "^[0-9a-f]{64}$")
            self.assertNotIn(name, checksums)
            checksums[name] = digest
        self.assertEqual(len(checksums), len(self.rows))
        for (kind, seed), r in self.rows.items():
            switch = "-no_stealth_detection" if kind == "lose_rule_off" else ""
            name = f"recordings/{r['plan']}-{seed}{switch}.json.gz"
            self.assertIn(name, checksums)
            if seed == 0 and kind in ("win", "lose"):
                sample = OUT / "games" / f"{kind}-0.json.gz"
                self.assertEqual(hashlib.sha256(sample.read_bytes()).hexdigest(), checksums[name])

    def test_finer_step_preserves_scores_and_outcomes(self):
        reruns = records("timestep")
        expected = {key for key in self.rows if key[1] in SEEDS}
        self.assertEqual(len(reruns), len(expected))
        self.assertEqual({(r["condition"], int(r["seed"])) for r in reruns}, expected)
        for r in reruns:
            original = self.rows[r["condition"], int(r["seed"])]
            self.assertEqual(r["start"], original["start"])
            self.assertEqual(r["end"], original["notes"])
            self.assertEqual(r["seconds_5ms"], original["seconds"])
            for field in ("source_score", "benchmark_score"):
                self.assertEqual(float(r[field]), float(original[field]))
            shift = float(r["max_event_shift_s"])
            self.assertLessEqual(shift, 0.0025)
            self.assertLessEqual(abs(float(r["seconds_2.5ms"]) - float(original["seconds"])), shift + 1e-9)
            for field, limit in (("max_grip_motion_mm", 3), ("max_placement_mm", 5)):
                if original["completed"] == "1":
                    self.assertLess(float(r[field]), limit)
                else:
                    self.assertEqual(r[field], "")

    def test_cover_waits_explain_the_paired_time_difference(self):
        plans = records("commands")
        self.assertEqual([int(r["seed"]) for r in plans], list(range(160)))
        for r in plans:
            seed = int(r["seed"])
            self.assertGreater(int(r["shared_commands"]), 0)
            self.assertAlmostEqual(float(r["wait_s"]), int(r["wait_ticks"]) * CONTROL_S)
            if seed not in SEEDS:
                continue
            win = self.rows["win", seed]
            rush = self.rows["lose_rule_off", seed]
            self.assertAlmostEqual(float(win["seconds"]) - float(rush["seconds"]), float(r["wait_s"]))
            with (TASK / win["trace_ref"]).open(encoding="utf-8") as trace:
                skills = [e for e in map(json.loads, trace) if e["event"] == "skill"]
            waits = [skills[i + 1]["t"] - a["t"] for i, a in enumerate(skills) if a["action"] == "wait_in_cover"]
            self.assertEqual(len(waits), int(r["cover_stops"]))
            self.assertAlmostEqual(sum(waits), float(r["wait_s"]))
