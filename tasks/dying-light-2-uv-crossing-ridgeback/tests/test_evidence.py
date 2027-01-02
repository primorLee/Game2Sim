"""Read each table row and inspect its own trace without a simulator."""

import csv
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


SEEDS = json.loads((ROOT/"task.json").read_text())["seeds"]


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
                {r["condition"] for r in rows},
                {"win", "lose", "lose_rule_off", "shortcut"},
            )
            self.assertEqual(len({r["start"] for r in rows}), 1)
            starts.add(rows[0]["start"])
        self.assertEqual(len(starts), 16)

    def test_no_skipped_events(self):
        for row in self.rows:
            trace = (
                ROOT / "results/traces" / f"{row['condition']}-{row['seed']}-0.jsonl"
            )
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
        self.assertEqual({p.stem for p in state_files}, {f"win-{n}" for n in SEEDS})
        audit = json.loads((ROOT / "results/audit.json").read_text())
        self.assertEqual(audit["inspected"], 64)
        self.assertEqual(audit["paired_dynamics"], 16)
        self.assertEqual(len(audit["sha256"]), 64)
        import hashlib

        for p in (ROOT / "results/states").glob("*.npz"):
            if p.stem.startswith("slip-"):
                continue
            self.assertEqual(
                hashlib.sha256(p.read_bytes()).hexdigest(), audit["sha256"][p.name]
            )

    def specific(self, row, events):
        keys = [e["part"] for e in events if e["event"] in ("press", "push")]
        case = row["condition"]
        if case == "lose":
            self.assertIn(keys, (["pad1", "gate1"], ["pad1", "gate1", "pad2"]))
            self.assertEqual(row["notes"], "exhausted")
        else:
            self.assertEqual(
                keys,
                ["pad1", "gate1", "gate2"]
                if case == "shortcut"
                else ["pad1", "gate1", "pad2", "gate2"],
            )
        self.assertEqual(events[0]["dt_s"], 0.002)
        self.assertEqual(
            [e["part"] for e in events if e["event"] == "hand_contact"],
            [p for p in keys if p.startswith("gate")],
        )
        for e in events:
            if e["event"] == "press":
                self.assertRegex(e["link"],r"^wheel[0-3]$")
                self.assertGreater(e["peak_N"], 25)
                self.assertGreater(e["mm"], 1.2)
                self.assertGreaterEqual(e["contact_steps"], 3)
                self.assertGreaterEqual(e["impulse_Ns"], 0.05)
            if e["event"] == "push":
                self.assertGreater(e["peak_N"], 0)
                self.assertGreaterEqual(e["deg"], 25)
                self.assertIn(e["link"], ("hand", "left_finger", "right_finger"))
                self.assertGreaterEqual(e["hand_impulse_Ns"], 0.50)
                self.assertGreaterEqual(e["hand_advance_m"], 0.060)
                self.assertGreaterEqual(e["mm"], 2.0)
                self.assertGreaterEqual(e["held_ms"], 6)
                first = [
                    x
                    for x in events
                    if x.get("part") == e["part"] and x["event"] == "hand_contact"
                ]
                self.assertEqual(len(first), 1)
                self.assertLess(first[0]["t"], e["t"])
        self.assertEqual(
            "enter_uv" in [e["event"] for e in events], case in ("win", "shortcut")
        )
        self.assertEqual("landing" in [e["event"] for e in events], case != "lose")
        if case == "shortcut":
            self.assertEqual(row["notes"], "missed_plate")
        score = 100 if row["completed"] == "1" else len(keys) * 20
        self.assertEqual(int(row["benchmark_score"]), score)


def read_csv(name):
    with (ROOT / "results" / name).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


class ContactExperiments(unittest.TestCase):
    def test_matched_obstacle_controls(self):
        windows = {}
        for row in read_csv("response_samples.csv"):
            key = (row["profile"], int(row["seed"]), int(row["gate"]))
            windows.setdefault(key, []).append(row)
        expected = {
            (p, s, g)
            for p in ("light", "nominal", "heavy")
            for s in SEEDS
            for g in (1, 2)
        }
        self.assertEqual(set(windows), expected)
        table = read_csv("response.csv")
        self.assertEqual(len(table), len(expected))
        for item in table:
            key = (item["profile"], int(item["seed"]), int(item["gate"]))
            sample = windows.pop(key)
            self.assertEqual(len(sample), 36)
            t = float(item["collision_s"])
            lead = int(item["manifold_lead_ms"])
            self.assertIn(lead, range(0, 101, 2))
            drift = False
            for value, field, limit in (
                ("dv", "pre_load_max_dv", 0.0001),
                ("dx_mm", "pre_load_max_dx_mm", 0.01),
            ):
                worst = max(abs(float(r[value])) for r in sample[:10])
                self.assertEqual(float(item[field]), worst)
                drift |= worst > limit
            self.assertEqual(int(item['pre_load_flag']),int(drift))
            self.assertEqual(drift, False)
            for i, row in enumerate(sample):
                self.assertEqual(int(row["manifold_lead_ms"]), lead)
                offset = int(row["offset_ms"])
                self.assertEqual(offset, int(sample[10]["offset_ms"]) + (i - 10) * 20)
                self.assertAlmostEqual(
                    offset / 1000, float(row["time_s"]) - t, places=6
                )
                self.assertAlmostEqual(
                    float(row["dv"]), float(row["vx"]) - float(row["vx_free"]), places=6
                )
                self.assertEqual(item["mass_kg"], row["mass_kg"])
                self.assertEqual(item["hand_impulse_Ns"], row["hand_impulse_Ns"])
                if i < 10:
                    self.assertLess(offset, 0)
                if offset < -lead:
                    self.assertEqual(
                        (float(row["dv"]), float(row["dx_mm"])), (0.0, 0.0)
                    )
            region = [r for r in sample if 40 <= int(r["offset_ms"]) < 140]
            self.assertEqual(len(region), 5)
            for field in ("dv", "vx", "vx_free"):
                avg = sum(float(r[field]) for r in region) / len(region)
                self.assertAlmostEqual(avg, float(item["mean_" + field]), delta=5.01e-7)
            # Two light gates have a positive mean after an initial slowdown.
            # Check the measured sign and both position lags independently.
            exception = key in {("light", 12005, 1), ("light", 12006, 1)}
            if exception:
                self.assertLess(float(sample[10]["dv"]), 0.0)
            self.assertEqual(float(item["mean_dv"]) > 0.0, exception)
            self.assertNotEqual(float(item["mean_dv"]), 0.0)
            self.assertLess(float(item["dx_200_ms"]), 0.0)
            self.assertLess(float(item["dx_500_ms"]), 0.0)
            for i in (200, 500):
                tick = next(r for r in sample if i <= int(r["offset_ms"]) < i + 20)
                self.assertEqual(tick["dx_mm"], item[f"dx_{i}_ms"])
            if key[0] == "nominal":
                trace = ROOT / f"results/traces/win-{key[1]}-0.jsonl"
                events = [json.loads(s) for s in trace.read_text().splitlines()]
                touch, push = [e for e in events if e.get("part") == f"gate{key[2]}"]
                self.assertEqual(touch["t"], t)
                self.assertEqual(
                    push["hand_impulse_Ns"], float(item["hand_impulse_Ns"])
                )
        self.assertFalse(windows)

    def test_other_conditions_and_time_steps(self):
        extra = read_csv("robustness.csv")
        by_key = {(r["group"], int(r["seed"])): r for r in extra}
        self.assertEqual(len(extra), len(by_key))
        expected = {
            "holdout": range(13000, 13060),
            "reflection": range(13000, 13060),
        }
        for group in (
            "bump",
            "sprint",
            "light",
            "heavy",
            "mirror",
            "skip_allowed",
            "fine_win",
            "fine_lose",
            "fine_off",
            "fine_shortcut",
        ):
            expected[group] = SEEDS
        self.assertEqual(
            set(by_key), {(g, n) for g, block in expected.items() for n in block}
        )
        for (group, _), row in by_key.items():
            self.assertEqual(int(row["step_ms"]), 1 if group.startswith("fine_") else 2)
            if group in ("bump", "sprint", "skip_allowed"):
                self.assertEqual(
                    row["end"],
                    {
                        "bump": "body_push",
                        "sprint": "exhausted",
                        "skip_allowed": "escaped",
                    }[group],
                )
            self.assertEqual(row["ok"] == "1",group not in ("bump","sprint","fine_lose","fine_shortcut"))
            self.assertRegex(row["sha256"], r"^[a-f0-9]{64}$")
        changed = []
        for a in read_csv("trials.csv"):
            kind = "off" if a["condition"] == "lose_rule_off" else a["condition"]
            b = by_key["fine_" + kind, int(a["seed"])]
            self.assertEqual(
                (a["notes"], a["completed"], a["timed_out"]),
                (b["end"], b["ok"], b["timeout"]),
            )
            # Reconstruct the score independently from completed checkpoints.
            score = 20 * (int(b["foot_plates"]) + int(b["gates"]) + int(b["ok"]))
            self.assertEqual(float(b["score"]), score)
            if float(a["benchmark_score"]) != score:
                changed.append(
                    (kind, int(a["seed"]), float(a["benchmark_score"]), score)
                )
        # A partial-score change must come from the last tread, never a
        # changed ending, an extra push or a dropped success.
        self.assertEqual(changed, [])
        # Near the time limit, compare the second tread in the matched decay-off run.
        for seed in SEEDS:
            timed = by_key["fine_lose", seed]
            free = by_key["fine_off", seed]
            self.assertTrue(free["pad2_s"])
            self.assertEqual(
                bool(timed["pad2_s"]), float(free["pad2_s"]) <= float(timed["seconds"])
            )
            if timed["pad2_s"]:
                self.assertEqual(timed["pad2_s"], free["pad2_s"])
            self.assertAlmostEqual(float(timed["seconds"]), 14.4)

    def test_layout_faults_are_detectable(self):
        from env.rules import layout, faults

        for change, problem in [
            ({"pad1": 2.4}, "tread overlaps gate"),
            ({"uv": [4.0, 1.0]}, "light or fixture overlap"),
            ({"uv": [6.0, 0.1]}, "bay on centreline or too close to rail"),
            ({"end": 11.0}, "insufficient stopping distance"),
        ]:
            candidate = layout(0)
            candidate.update(change)
            self.assertIn(problem, faults(candidate))
