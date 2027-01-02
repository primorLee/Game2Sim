"""Extra checks separate from the project's official results table.

Run on CPU with "python diagnostics.py --jobs 4". Add --suite rgb for the
one-image policy (requires EGL). The output goes into results/*.csv.
"""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env import layout
from env.station import Station
from policies import plans

ROOT = Path(__file__).resolve().parent
CARD = json.loads((ROOT / "task.json").read_text(encoding="utf-8"))


def scenarios(suite):
    if suite == "rgb":
        return [("from_rgb", (), 0.002)]
    if suite == "fine":
        return [
            ("win", (), 0.001),
            ("lose", (), 0.001),
            ("lose", (CARD["tested_rule"],), 0.001),
            ("shortcut", (), 0.001),
        ]
    allow = "current_occupancy" if layout.KIND == "fair" else "four_slots"
    conditions = [("nothing", (), 0.002), ("shortcut", (allow,), 0.002)]
    if layout.KIND == "pots":
        conditions.append(("shortcut", ("watchdog",), 0.002))
    return conditions


def measure(job):
    seed, plan, off, dt = job
    capture = plan == "from_rgb"
    robot = Station(seed, off, dt=dt, record=capture)
    report = robot.play(getattr(plans, plan), plan)
    events = report["events"]
    return dict(
        seed=seed,
        plan=plan,
        off=",".join(off),
        step_ms=round(1000 * dt),
        completed=int(report["completed"]),
        timed_out=int(report["timed_out"]),
        seconds=round(report["seconds"], 3),
        score=report["source_score"],
        last=events[-1]["event"] if events else "no_event",
        grasps=sum(e["event"] == "grasp" for e in events),
        lifted=sum(e["event"] == "lifted" for e in events),
        placed=sum(e["event"] == "placed" for e in events),
        pressed=sum(e["event"] in ("bell", "cooking", "incomplete_start", "busy_press") for e in events),
        refused=sum(e["event"] == "incomplete_start" for e in events),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--jobs", type=int, default=1, help="CPU workers. RGB uses one process.")
    ap.add_argument("--suite", choices=("controls", "fine", "physics", "rgb"), default="physics")
    ap.add_argument("--out", type=Path, default=ROOT / "results")
    args = ap.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    for suite in ["controls", "fine"] if args.suite == "physics" else [args.suite]:
        jobs = [(s, *scenario) for s in CARD["seeds"] for scenario in scenarios(suite)]
        n = args.jobs if suite != "rgb" else 1
        if n == 1:
            rows = []
            for job in jobs:
                r = measure(job)
                rows.append(r)
                print(suite, r["seed"], r["last"], r["score"], flush=True)
        else:
            with ProcessPoolExecutor(max_workers=n) as pool:
                rows = list(pool.map(measure, jobs))
        with (args.out / f"{suite}.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        print(f"{suite} · {len(rows)} runs", flush=True)


if __name__ == "__main__":
    main()
