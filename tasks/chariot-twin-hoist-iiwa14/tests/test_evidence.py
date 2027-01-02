"""Validate evidence integrity. These tests need no Isaac installation."""

import unittest
from pathlib import Path
import json, hashlib, csv

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "results"
import sys

sys.path.insert(0, str(ROOT))
from env.model import DEX3, MODEL


def rows(name):
    with (DEST / (name + ".csv")).open() as src:
        return list(csv.DictReader(src))


class Audit(unittest.TestCase):
    def test_archives(self):
        records = rows("audit")
        self.assertEqual(len(records), 64)
        self.assertEqual(
            {r["file"] for r in records},
            {p.name for p in (DEST / "states").glob("*.npz")},
        )
        for r in records:
            src = DEST / "states" / r["file"]
            self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(), r["sha256"])
            self.assertEqual(int(r["both_samples"]), int(r["carry_samples"]))
            self.assertGreater(float(r["minimum_travel_m"]), 3.5)
            self.assertLess(float(r["max_projection_error_mm"]), 0.68)

    def test_repeat_coverage_and_hash(self):
        first = {row["file"]: row["sha256"] for row in rows("audit")}
        repeats = rows("replay")
        self.assertEqual(len(repeats), 64)
        self.assertEqual(set(first), {row["file"] for row in repeats})
        for row in repeats:
            self.assertEqual(row["replay_sha256"], first[row["file"]])
            self.assertEqual(row["same_file"], "1")
            self.assertFalse(row["arrays_differ"])
            self.assertGreaterEqual(int(row["attempt"]), 1)

    def test_stationary_entry(self):
        from policies import plans
        from types import SimpleNamespace

        times = []
        plans.nothing(SimpleNamespace(wait=times.append))
        self.assertEqual(times, [90.0])
        self.assertIs(plans.nothing, plans.idle)
        try:
            from playback import read
        except ImportError:
            return
        d = read(DEST / "nothing.npz")
        self.assertEqual(d["report"]["goals"], 0)
        self.assertEqual(d["report"]["notes"], "benchmark_timeout")
        self.assertEqual(d["report"]["seconds"], 90.0)
        self.assertEqual(int(d["step"][-1]), 45000)

    def test_public_numbers(self):
        from capture import scoreboard
        from types import SimpleNamespace

        # Even when a terminal bit is set, the agent sees only the player display.
        fake = SimpleNamespace(collected=21, total=[600, 176])
        panel = scoreboard((617, -1050, 342, 334, 1, 1, 21, 4, 0, 3, 0, 0), fake)
        self.assertEqual(
            panel,
            dict(
                retained=3,
                hold_ms=[600, 176],
                supports=2,
                travel_mm=1050,
                axle_mm=[342, 334],
            ),
        )
        fake.total[0] = 0
        self.assertEqual(panel["hold_ms"][0], 600)

    def test_observation_trip(self):
        rows = json.loads((DEST / "readout.json").read_text())
        self.assertGreaterEqual(len(rows), 7)
        self.assertEqual(rows[0]["seconds"], 0)
        self.assertEqual({r["retained"] for r in rows}, {0, 3, 6})
        self.assertEqual(rows[-1]["supports"], 2)
        self.assertEqual(rows[-1]["hold_ms"], [600, 600])
        self.assertTrue(
            all(y["seconds"] > x["seconds"] for x, y in zip(rows, rows[1:]))
        )
        self.assertTrue(all(0 <= h <= 600 for r in rows for h in r["hold_ms"]))

    def test_cross_host_coverage(self):
        evidence = rows("cross_host")
        self.assertEqual(len(evidence), 64)
        earlier = {r["file"]: r for r in rows("audit")}
        self.assertEqual({r["file"] for r in evidence}, set(earlier))
        for r in evidence:
            ref = earlier[r["file"]]
            self.assertEqual(r["seed"], ref["seed"])
            self.assertEqual(r["same_file"] == "1", r["sha256"] == ref["sha256"])
            self.assertEqual(r["same_trace"] == "1", r["first_changed_event"] == "0")
            self.assertEqual(
                int(r["duration_delta_ms"]), 2 * (int(r["ticks"]) - int(ref["ticks"]))
            )
            self.assertEqual(r["same_score"], "1")
            self.assertEqual(r["same_outcome"], "1")
            self.assertGreater(int(r["matched_samples"]), 700)

    def test_mount(self):
        m = json.loads((DEST / "mount.json").read_text())
        h = hashlib.sha256()
        for k in (
            "mine.usdc.gz",
            "arm.usdc.gz" if MODEL == "panda.json.gz" else "robot.usdc",
        ):
            h.update((ROOT / "assets" / k).read_bytes())
        self.assertEqual(m["render_sha256"], h.hexdigest())
        self.assertEqual(
            m["arm_frames"], sum(int(z["frames"]) * 2 for z in rows("audit"))
        )
        self.assertEqual(m["archives"], 64)
        self.assertEqual(m["low_support_frames"], 0)
        self.assertLess(m["foot_offset_bound_mm"], 0.45)
        self.assertLess(m["tire_road_bound_mm"], 0.8)
        self.assertGreater(m["foot_margin_min_mm"], 1)

    def test_four_way(self):
        table = rows("trials")
        self.assertEqual(len(table), 64)
        for seed in range(52000, 52016):
            sub = [r for r in table if int(r["seed"]) == seed]
            self.assertEqual(len(sub), 4)
            self.assertEqual(len({r["start"] for r in sub}), 1)
            self.assertEqual(
                {r["condition"] for r in sub if int(r["completed"])},
                {"win", "lose_rule_off"},
            )
            for r in sub:
                trace = [
                    json.loads(v)
                    for v in (ROOT / r["trace_ref"]).read_text().splitlines()
                ]
                self.assertEqual(float(r["seconds"]), trace[-1]["t"])
                if int(r["completed"]):
                    self.assertEqual(
                        {e["gem"] for e in trace if e["event"] == "caught"},
                        set(range(1, 7)),
                    )
                    self.assertEqual(trace[-1]["event"], "delivered")
                else:
                    self.assertEqual(trace[-1]["event"], "short_delivery")

    def test_step_and_stress(self):
        extra = rows("stress")
        self.assertEqual(len(extra), 22)
        for row in extra:
            valid = row["case"] in ("fine", "flash")
            self.assertEqual(int(row["completed"]), int(valid))
            if row["case"] in (
                "left",
                "right",
                "weak",
                "single",
                "peg",
                "swap_lr",
                "swap_rl",
            ):
                self.assertEqual(row["reason"], "fallen_cart")
            if row["case"] == "idle":
                self.assertEqual(row["reason"], "benchmark_timeout")

    def test_disjoint_holdout(self):
        hold = rows("holdout")
        self.assertEqual(len(hold), 16)
        self.assertEqual([int(row["seed"]) for row in hold], list(range(53000, 53016)))
        self.assertTrue(all(int(r["completed"]) for r in hold))

    def test_hand_interaction(self):
        if not DEX3:
            return
        winsets = []
        for n in ("hand", "hand_parallel"):
            t = [r for r in rows(n) if r["case"] == "unfiltered"]
            self.assertEqual(len(t), 16)
            self.assertEqual({int(r["seed"]) for r in t}, set(range(52000, 52016)))
            winsets.append({int(r["seed"]) for r in t if r["completed"] == "1"})
        self.assertEqual([len(s) for s in winsets], [4, 4])
        self.assertFalse(winsets[0] & winsets[1])
        ref = [r for r in rows("hand_parallel") if r["case"] == "win"]
        self.assertEqual(len(ref), 16)
        self.assertTrue(all(int(r["completed"]) for r in ref))
        self.assertTrue(all(float(r["thumb_N"]) > 1.0 for r in rows("thumb")))

    def test_audit_detects_tampering(self):
        try:
            from audit import read, scan
        except ImportError as e:
            self.skipTest(str(e))
        d = read(DEST / "states/win-52000.npz")
        original = scan(d)
        self.assertEqual(original["ticks"], len(d["ledger"]))
        d["ledger"][500, 5] = 1
        with self.assertRaises(ValueError):
            scan(d)
        d["ledger"][500, 5] = 0
        d["ledger"][-1, 10] = 0
        with self.assertRaises(ValueError):
            scan(d)

    def test_video_containers(self):
        for video in (DEST / "media").glob("*.mp4"):
            data = video.read_bytes()
            self.assertIn(b"avc1", data)
            self.assertLess(data.index(b"moov"), data.index(b"mdat"))
            self.assertLess(len(data), 10_000_000)
        self.assertTrue((DEST / "media/win.mp4").is_file())
        self.assertTrue((DEST / "media/held-left.jpg").is_file())
        self.assertTrue((DEST / "media/held-right.jpg").is_file())


if __name__ == "__main__":
    unittest.main()
