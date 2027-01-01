"""Cross-check the full table, released data, and (optionally) the live replays."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np


def check_file(path, row):
    with np.load(path, allow_pickle=False) as f:
        ticks = f["tick"]
        assert int(f["seed"]) == int(row["seed"]) and str(f["plan"]) == row["plan"]
        assert len(ticks) == len(f["qpos"]) == len(f["ctrl"]) == len(f["score"])
        assert ticks[0] == 0 and ticks[-1] == round(float(row["seconds"]) * 100)
        assert np.all((np.diff(ticks) > 0) & (np.diff(ticks) <= 5))
        assert f["contact_offsets"][-1] == len(f["contact_pairs"])
        assert np.isfinite(f["qpos"]).all() and np.isfinite(f["qvel"]).all()
        assert f["score"][-1] == float(row["benchmark_score"])
        events = [
            json.loads(line) for line in Path(row["trace_ref"]).read_text().splitlines()
        ]
        assert json.loads(str(f["events"])) == events
        assert f["bilateral"].any(axis=0).all()
        assert np.max(np.abs(f["qvel"][:, 0])) < 1
        if row["condition"] == "shortcut":
            assert f["bilateral"][-1].sum() == 1
            final = int(np.argmax(f["bilateral"][-1]))
            pairs = f["contact_pairs"][f["contact_offsets"][-2] :]
            names = f["geom_names"][pairs]
            assert any(set(pair) == {f"tray{final}", f"fruit{final}"} for pair in names)
        return events


def audit(full):
    with Path("results/trials.csv").open(newline="") as table:
        rows = {(r["condition"], int(r["seed"])): r for r in csv.DictReader(table)}
    seeds = json.loads(Path("task.json").read_text())["seeds"]
    latest, earliest = 0, 60
    for seed in seeds:
        plans = ["win", "lose", "lose_rule_off", "shortcut"]
        assert len({rows[p, seed]["start"] for p in plans}) == 1
        for p in plans:
            row = rows[p, seed]
            events = [
                json.loads(s) for s in Path(row["trace_ref"]).read_text().splitlines()
            ]
            order = [e["plot"] for e in events if e["event"] == "dock"]
            lifts = [e for e in events if e["event"] == "harvest"]
            assert (
                sorted(order) == list(range(5)) and [e["plot"] for e in lifts] == order
            )
            deliveries = [e["plot"] for e in events if e["event"] == "delivery"]
            assert deliveries == (order[:-1] if p == "shortcut" else order)
            (visit,) = [e for e in events if e["event"] == "visit"]
            assert lifts[1]["t"] < visit["t"] < lifts[2]["t"]
            latest = max(latest, lifts[1]["t"])
            earliest = min(earliest, lifts[2]["t"])
            if full:
                tag = "lose-visit" if p == "lose_rule_off" else p
                check_file(Path(f"recordings/{tag}-{seed}.npz"), row)
            if p == "win" or (p == "lose" and seed == 6):
                check_file(Path(f"dataset/{p}-{seed}.npz"), row)
        if full:
            with (
                np.load(f"recordings/lose-{seed}.npz") as a,
                np.load(f"recordings/lose-visit-{seed}.npz") as b,
            ):
                for field in (
                    "tick",
                    "qpos",
                    "qvel",
                    "ctrl",
                    "action",
                    "contact_pairs",
                    "contact_offsets",
                ):
                    np.testing.assert_array_equal(
                        a[field], b[field], err_msg=f"{seed} {field}"
                    )
            with np.load(f"recordings/shortcut-release-{seed}.npz") as probe:
                assert probe["score"][-1] == 32 and probe["bilateral"][-1].any()
                assert json.loads(str(probe["events"]))[-1]["event"] == "success"
    print(
        f"{len(seeds)} matched sets. Latest second lift {latest:.2f}s, earliest third {earliest:.2f}s."
    )
    if full:
        print(
            "Row-order physical recordings match with and without removal. All held-fruit probes passed."
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--full",
        action="store_true",
        help="also check locally regenerated trials and release-off probes",
    )
    audit(ap.parse_args().full)
