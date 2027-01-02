"""Cross-check every event trace against the trial table and state recording."""

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent


def check(row, path):
    events = [json.loads(s) for s in (ROOT / row["trace_ref"]).read_text().splitlines()]
    assert events and events[0]["event"] == "reset"
    seed = int(row["seed"])
    success = row["completed"] == "1"
    assert (events[-1]["event"] == "success") == success
    assert events[-1]["t"] == float(row["seconds"])
    assert np.all(np.diff([e["t"] for e in events]) >= 0)
    with np.load(path, allow_pickle=False) as f:
        meta = json.loads(str(f["meta"]))
        assert meta["seed"] == seed and meta["plan"] == row["plan"]
        assert bool(meta["rules_off"]) == (row["condition"] == "lose_rule_off")
        assert meta["events"] == events and meta["reason"] == row["notes"]
        timestamps = f["time"]
        assert (
            np.all(np.diff(timestamps) > 0) and np.max(np.diff(timestamps)) <= 0.05001
        )
        assert abs(timestamps[-1] - float(row["seconds"])) < 1e-5
        for name in ("qpos", "qvel", "ctrl", "view", "score"):
            assert np.isfinite(f[name]).all() and len(f[name]) == len(timestamps)
        assert f["contacts"].shape[1] == 7 and f["contacts"].shape[0] > 0
        assert np.max(f["contacts"][:, 0]) < len(timestamps)
        for event in ("lead_connected", "isolator_closed"):
            assert sum(e["event"] == event for e in events) == 1
        assert f["qpos"][:, -3].max() >= 0.055 and f["qpos"][:, -2].max() >= 1.04
        labels = meta["geoms"]
        pairs = {
            tuple(sorted((labels[a], labels[b])))
            for _, a, b in f["contacts"][:, :3].astype(int)
        }
        for knob in ("pull", "knob"):
            for finger in ("left_finger", "right_finger"):
                assert tuple(sorted((finger, knob))) in pairs
        assert f["score"][-1] == events[-1]["score"]
        assert events[-1]["score"] * 10 == int(row["benchmark_score"])
        assert sum(e["event"] == "lamp_on" for e in events) == 5
        assert sum(e["event"] == "switch_closed" for e in events) == 1
        assert len({e["socket"] for e in events if e["event"] == "socket_seated"}) == 5
        names = [e["event"] for e in events]
        assert f["qpos"][:, -5:-3].max(axis=0).min() >= 0.48
        assert not np.any(f["score"][:-1] == 10)
        assert len({e["score"] for e in events if e["event"] == "socket_seated"}) == 5
        if success:
            assert events[-1]["score"] == 10
        else:
            assert "blackout" in names and events[-1]["score"] == 0
        assert (
            names.index("lights_dimmed")
            < names.index("isolator_closed")
            < names.index("load_restored")
            < names.index("sunset")
        )
        assert int(f["view"][:, 9].max()) == 8 and f["view"][-1, 9] == 5
        assert np.any(f["view"][:, 10]) and not f["view"][-1, 10]
        assert not np.any(f["view"][:, 11])
        assert int(f["view"][-1, 12]) == (17 if row["condition"] == "win" else 100)
        dusk = next(e["t"] for e in events if e["event"] == "sunset")
        assert abs(events[-1]["t"] - dusk - (5 if success else 16)) < 1e-5
        assert np.any(f["view"][:, 2:7].sum(axis=1) == 5)
        assert f["view"][-1, 2:7].sum() == (5 if success else 0)
        assert row["prohibited_action"] == (
            "unseated_test" if row["condition"] == "shortcut" else ""
        )
        return (
            float(abs(f["qvel"][:, :7]).max()),
            float(f["qpos"][:, -1].max()),
            float(f["contacts"][:, 6].min()),
        )


def audit(recordings, all_conditions=True):
    task = json.loads((ROOT / "task.json").read_text())
    with (ROOT / "results" / "trials.csv").open() as fh:
        rows = list(csv.DictReader(fh))
    seen = Counter((int(r["seed"]), r["condition"]) for r in rows)
    conditions = ("win", "lose", "lose_rule_off", "shortcut")
    assert seen == Counter((s, c) for s in task["seeds"] for c in conditions)
    metrics = []
    for row in rows:
        if not all_conditions and row["condition"] != "win":
            continue
        off = "-" + task["tested_rule"] if row["condition"] == "lose_rule_off" else ""
        path = recordings / (row["plan"] + off + "-" + row["seed"] + ".npz")
        metrics.append(check(row, path))
    print(f"Verified {len(metrics)} recordings and matching traces.")
    print("Peak joint speed (rad/s)", np.max(metrics, axis=0)[0])
    print("Least peak switch travel (mm)", np.min(metrics, axis=0)[1] * 1000)
    print("Deepest sampled contact (mm)", np.min(metrics, axis=0)[2] * 1000)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archive", type=Path, help="Check the 16 published winning records"
    )
    args = parser.parse_args()
    audit(args.archive or ROOT / "recordings", args.archive is None)
