"""Check trial traces, whole recordings and paired timings against the submitted table."""

import argparse
import csv
import itertools
import json
import statistics as st
from pathlib import Path

import numpy as np

from env.arm import MODEL

ROOT = Path(__file__).resolve().parent


def read_tape(path, events, row):
    with np.load(path, allow_pickle=False) as z:
        m = json.loads(str(z["meta"]))
        assert m["robot"] == MODEL
        k = z["k"]
        assert m["seed"] == int(row["seed"]) and m["plan"] == row["plan"]
        assert m["disabled"] == (
            ["deadline"] if row["condition"] == "lose_rule_off" else []
        )
        assert not m["interrupted"] and m["events"] == m["summary"]["events"] == events
        assert k[0] == 0 and np.all(np.diff(k[:-1]) == 25) and 0 < k[-1] - k[-2] <= 25
        assert abs(m["dt"] * k[-1] - float(row["seconds"])) < 1e-6
        assert z["event_count"][-1] == len(events)
        credit = z["credit"]
        assert np.sum(credit[-1]) * 20 == float(row["benchmark_score"])
        for key, width in [("qpos", 59), ("qvel", 54), ("action", 24), ("ctrl", 22)]:
            values = z[key]
            assert values.shape == (len(k), width) and np.isfinite(values).all()
        for key in (
            "xyz",
            "quat",
            "camera_pos",
            "camera_mat",
            "touch",
            "fingers",
            "credit",
        ):
            assert len(z[key]) == len(k)
        assert set(m["cameras"]) >= {"Lcam", "Rcam", "Lwrist", "Rwrist"}
        assert z["offset"][0] == 0 and z["offset"][-1] == len(z["contacts"])
        assert np.all(np.diff(z["offset"]) >= 0)
        ctrl = z["ctrl"]
        for pos in (16, 19):
            assert np.linalg.norm(ctrl[:, pos : pos + 2], axis=1).max() <= 240.0001
            assert np.abs(ctrl[:, pos + 2]).max() <= 48.0001
        if row["condition"] == "shortcut":
            assert z["touch"][-1, -1] and not credit[-1, -1]
        return len(k)


def audit(tapes):
    with (ROOT / "results/trials.csv").open() as f:
        rows = list(csv.DictReader(f))
    task = json.loads((ROOT / "task.json").read_text())
    starts = {}
    times = {}
    loads = []
    pushes = []
    peaks = []
    samples = 0
    for row in rows:
        s = int(row["seed"])
        c = row["condition"]
        events = [
            json.loads(line)
            for line in (ROOT / row["trace_ref"]).read_text().splitlines()
        ]
        assert row["start"] == starts.setdefault(s, row["start"])
        assert events[0]["seed"] == s and all(
            a["t"] <= b["t"] for a, b in itertools.pairwise(events)
        )
        credits = set()
        for e in events:
            if e["event"] == "credit":
                assert e["item"] not in credits
                credits.add(e["item"])
            elif e["event"] == "revoke":
                credits.remove(e["item"])
            assert e["event"] not in task["prohibited_events"]
        assert len(credits) * 20 == float(row["benchmark_score"])
        win = len(credits) == 5
        assert int(row["completed"]) == int(row["source_score"]) == int(win)
        assert int(row["timed_out"]) == int(not win)
        assert events[-1]["event"] == ("complete" if win else "deadline")
        assert events[-1]["t"] == float(row["seconds"])
        if win:
            assert {"drive", "push", "land", "release"} <= {
                e.get("phase") for e in events
            }
            drive = next(e for e in events if e["event"] == "cabinet_drive")
            press = next(e for e in events if e["event"] == "cabinet_push")
            assert drive["both"] == drive["ticks"] and min(drive["mean_N"]) > 1
            assert drive["min_bottom_m"] > 0.58
            assert (
                press["advance_m"] > 0.15
                and min(press["impulse_Ns"]) > 1
                and press["both"] > 100
            )
            assert press["supported"] > press["ticks"] * 0.5
            assert max(abs(x - 625) for x in press["center_z_mm"]) < 3
            begin = next(e["t"] for e in events if e.get("phase") == "push")
            assert any(
                e["event"] == "clear"
                and e["item"] == "cabinet"
                and drive["t"] < e["t"] < begin
                for e in events
            )
            assert any(
                e["event"] == "credit"
                and e["item"] == "cabinet"
                and e["t"] > press["t"]
                for e in events
            )
        if c == "win":
            pushes.append(press)
            loads.append(next(e for e in events if e["event"] == "cabinet_drive"))
        peaks.append(json.loads(row["notes"]))
        assert c not in times.setdefault(s, {})
        times[s][c] = float(row["seconds"])
        if tapes:
            suffix = "deadline" if c == "lose_rule_off" else "on"
            path = tapes / f"{row['plan']}-{s}-{suffix}.npz"
            samples += read_tape(path, events, row)
    listed = task["seeds"]
    assert len(set(starts.values())) == len(starts)
    assert all(
        set(times[s]) == {"win", "lose", "lose_rule_off", "shortcut"} for s in listed
    )
    serial = [times[s]["lose_rule_off"] for s in listed]
    stagger = [times[s]["win"] for s in listed]
    delta = [x - y for x, y in zip(serial, stagger)]
    print(
        len(rows),
        "traces,",
        len(starts),
        "distinct starts,",
        samples,
        "tape samples checked",
    )
    for name, xs in [
        ("win", stagger),
        ("serial", serial),
        ("paired_s", delta),
        ("paired_percent", [100 * d / x for d, x in zip(delta, serial)]),
    ]:
        print(
            name,
            "mean, SD, min, max",
            *(round(f(xs), 4) for f in (st.mean, st.stdev, min, max)),
        )
    print(
        "cabinet drive, both/all ticks",
        sum(e["both"] for e in loads),
        sum(e["ticks"] for e in loads),
    )
    print(
        "mean force ranges",
        [
            (min(e["mean_N"][i] for e in loads), max(e["mean_N"][i] for e in loads))
            for i in (0, 1)
        ],
    )
    print(
        "peak tilt and minimum centre-height minus half-height",
        max(e["tilt_deg"] for e in loads),
        min(e["min_bottom_m"] for e in loads),
    )
    print(
        "cabinet push, min and max advance",
        min(e["advance_m"] for e in pushes),
        max(e["advance_m"] for e in pushes),
    )
    print("minimum positive impulse per arm", min(min(e["impulse_Ns"]) for e in pushes))
    print(
        "maximum centre height variation (mm)",
        max(abs(z - 625) for e in pushes for z in e["center_z_mm"]),
    )
    print("peaks", {k: max(x[k] for x in peaks) for k in peaks[0] if k != "first"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tapes", type=Path, help="also cross-check every local replay tape"
    )
    audit(parser.parse_args().tapes)
