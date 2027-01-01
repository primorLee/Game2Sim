"""The public win and loss are state logs from two rows of the trial table."""

import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from env.recording import read, save
from env.shots import Edit

TASK = Path(__file__).resolve().parents[1]


class Logs(unittest.TestCase):
    def test_exact_roundtrip(self):
        root = TASK / "recordings"
        root.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=root) as folder:
            paths = [Path(folder) / f"{name}.json.gz" for name in ("a", "b")]
            data = {"frames": [{"t": 0, "q": [0.5, 0.5]}], "seed": 2, "events": []}
            for p in paths:
                save(p, data)
                self.assertEqual(data, read(p))
            self.assertEqual(paths[0].read_bytes(), paths[1].read_bytes())

    @unittest.skipUnless(
        (TASK / "results/trials.csv").is_file() and (TASK / "results/games").is_dir(),
        "needs archived seed-zero trials",
    )
    def test_galleries_use_complete_trials(self):
        with (TASK / "results/trials.csv").open(encoding="utf-8") as f:
            rows = {r["condition"]: r for r in csv.DictReader(f) if r["seed"] == "0" and r["trial"] == "0"}
        for kind in ("win", "lose"):
            path = TASK / "results/games" / f"{kind}-0.json.gz"
            self.assertLess(path.stat().st_size, 5_000_000)
            data = read(path)
            frames, r = data["frames"], data["report"]
            row = rows[kind]
            self.assertEqual(data["plan"], row["plan"])
            self.assertEqual(data["seed"], 0)
            self.assertEqual(frames[0]["t"], 0)
            self.assertEqual(frames[-1]["t"], float(row["seconds"]))
            self.assertTrue(frames[-1]["hud"]["ended"])
            for key in ("source_score", "benchmark_score", "seconds", "completed", "timed_out"):
                self.assertEqual(r[key], float(row[key]))
            self.assertTrue(r["events"][0]["revision"].startswith(row["commit"]))
            trace = (TASK / row["trace_ref"]).read_text(encoding="utf-8")
            self.assertEqual(r["events"], [json.loads(line) for line in trace.splitlines()])
            track = SimpleNamespace(
                seed=0,
                plan=data["plan"],
                events=r["events"],
                frames=frames,
                times=[f["t"] for f in frames],
                layout=r["start"]["layout"],
                end=r["seconds"],
            )
            edit = Edit(track)
            edit_frames = list(edit.times(24))
            self.assertLessEqual(len(edit_frames) + 2 * 24, 180 * 24)
            self.assertEqual(edit_frames[0][0], 0)
            self.assertEqual(edit_frames[-1], (r["seconds"], 1))
            for i, (t, speed) in enumerate(edit_frames[:-1]):
                next_t = edit_frames[i + 1][0]
                self.assertLessEqual(next_t - t, speed / 24 + 1e-8)
                self.assertGreater(next_t, t)
                edit.scene(t)
            for event in r["events"]:
                if event["event"] in {"escaped", "vault_opened", "lifted", "bag_secured", "alarm_triggered"}:
                    self.assertTrue(
                        all(speed == 1 for t, speed in edit_frames if event["t"] - 2 <= t <= event["t"])
                    )
