"""Matched haptic control studies. Keep the formal CSV untouched."""

import argparse
import csv
import json
import os
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[3]
PROFILES = {
    "win": ("win", "shifted"),
    "refit": ("win", "refit"),
    "nominal_stroke": ("nominal_stroke", "shifted"),
    "deep_stroke": ("deep_stroke", "shifted"),
    "score_only": ("score_only", "shifted"),
    "no_registration": ("no_registration", "shifted"),
    "no_touch": ("no_touch", "shifted"),
}


def measure(file, variant):
    with np.load(file, allow_pickle=False) as f:
        m = json.loads(str(f["metadata"]))
        e = json.loads(str(f["events"]))
        ts = f["tactile"]
        states = [json.loads(z) for z in f["states"]]
        reg = json.loads(str(f["registration"]))
    g = e[-1]
    truth = m["start"]["fixture"]
    error = np.array([truth["x"], truth["y"]]) * 1000 + np.array(states[-1]["correction_mm"])
    norms = ts[(ts[:, 5] >= 0) & (ts[:, 6] >= 3), 1]
    first = np.flatnonzero(ts[:, 5] >= 0)
    firstpeak = 0.0
    if len(first):
        stop = np.flatnonzero(ts[first[0] :, 5] < 0)
        firstpeak = ts[first[0] : first[0] + (int(stop[0]) if len(stop) else len(ts)), 1].max()
    short = [k for k in e if k["event"] == "short_stroke"]
    saved = 0
    for i, edge in enumerate(e):
        if edge["event"] != "short_stroke":
            continue
        result = next(
            (
                k
                for k in e[i + 1 :]
                if k["event"] in ("pad_press", "press_not_registered", "wrong_direction", "short_stroke")
            ),
            None,
        )
        saved += bool(
            result and result["event"] == "pad_press" and result["input_direction"] == edge["axis"]
        )
    return dict(
        robot=m["robot"],
        seed=m["seed"],
        variant=variant,
        profile=m["profile"],
        status=g["status"],
        terminal=g["event"],
        complete=int(g["status"] == "cleared"),
        seconds=g["t"],
        score=g["score"],
        strikes=g["strikes"],
        mount_mm=round(float(np.linalg.norm([truth["x"], truth["y"]]) * 1000), 4),
        residual_mm=round(float(np.linalg.norm(error)), 5),
        views=len(reg),
        touch_scans=sum(k["event"] == "touch_read" for k in e),
        tactile_digits=sum(k["event"] == "touch_read" and k["value"] is not None for k in e),
        probe_peak_N=round(float(norms.max(initial=0)), 5),
        first_peak_N=round(float(firstpeak), 5),
        probe_integral_Ns=round(float(norms.sum()) / 100, 5),
        short=len(short),
        rescued=saved,
        realign_B=sum(k["event"] == "realign_view" for k in e),
        metres_B=states[-1]["distance"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    parser.add_argument("--modes", nargs="+", choices=list(PROFILES), default=list(PROFILES))
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(16)))
    parser.add_argument("--again", action="store_true")
    args = parser.parse_args()
    task = args.task.resolve()
    name = json.loads((task / "task.json").read_text())["arm_model"]
    sys.path.insert(0, str(task))
    from env.trial import experiment

    dest = HERE / "observations"
    dest.mkdir(exist_ok=True)
    for variant in args.modes:
        plan, profile = PROFILES[variant]
        save = dest / (name + "-" + variant + ".csv")
        backup = {}
        if save.exists():
            with save.open() as f:
                backup = {int(row["seed"]): row for row in csv.DictReader(f)}
        for seed in args.seeds:
            tag = ("refit-" if profile == "refit" else "") + plan + "-" + str(seed)
            path = task / "recordings" / (tag + ".npz")
            if variant != "win" and (args.again or not path.exists()):
                os.environ["RECORDINGS"] = str(task / "recordings")
                experiment(plan, seed, manual_seed=0, profile=profile)
            row = measure(path, variant)
            print(
                name,
                variant,
                seed,
                row["score"],
                row["status"],
                row["seconds"],
                row["probe_peak_N"],
                row["residual_mm"],
                flush=True,
            )
            backup[seed] = row
            temp = save.with_suffix(".tmp")
            with temp.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
                writer.writerows(backup[i] for i in sorted(backup))
            temp.replace(save)


if __name__ == "__main__":
    main()
