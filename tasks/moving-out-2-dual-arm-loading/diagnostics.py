"""Reproduce development measurements separately from the official seeds.

Run from the task directory. Diagnostic rows do not enter the trial table.
"""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env.motion import Request
from env.trial import simulate


def jobs():
    for s in range(3000, 3012):
        for p in ("win", "lose", "right_first"):
            yield "calibration", p, s, 0.33, 0.243, ("deadline",)
    for s in range(3020, 3028):
        for name, off in (
            ("shortcut", ()),
            ("shortcut", ("delivery",)),
            ("shortcut", ("deadline",)),
            ("nothing", ()),
        ):
            yield "scoring", name, s, 0.33, 0.243, off
        for off in (0.0, 1.4, 2.8, 4.2):
            yield "offset", str(off), s, 0.33, 0.243, ()
        for name in ("win", "open_left", "open_right", "left_only", "right_only"):
            yield "rail", name, s, 0.33, 0.243, ()
        for name in ("center", "regrasp", "push"):
            for side in (0, 1):
                yield "grasp", f"{side}_{name}", s, 0.33, 0.243, ()
        for mass in (0.22, 0.66, 1.0):
            for half in (0.23, 0.27):
                yield "stress", "win", s, mass, half, ()


def measure(job):
    family, name, seed, mass, half, off = job
    probe = None
    plan = name
    if family == "offset":
        plan = Request(offset=float(name))
    if family == "grasp":
        side, strategy = name.split("_")
        probe = (int(side), strategy)
        plan = "win"
    short = family in ("rail", "grasp", "stress")
    r = simulate(
        plan, seed, off, rail_only=short, mass=mass, half=half, solo_probe=probe
    )
    events = r["events"]
    bar = next(
        (e for e in events if e["event"] == "rail_transfer"),
        {"deck_ticks": "", "min_lift_mm": "", "tilt_deg": "", "support_N": ["", ""]},
    )
    end = next(
        (e for e in events if e["event"] == "rail_settled"), {"delivered": False}
    )
    stats = json.loads(r["notes"])
    first = next((e for e in events if e["event"] == "incidental"), {})
    return {
        "group": family,
        "seed": seed,
        "plan": name,
        "off": " ".join(off),
        "kg": mass,
        "length_m": 2 * half,
        "completed": "" if short else int(r["completed"]),
        "seconds": r["seconds"],
        "last_event": events[-1]["event"],
        "score": "" if short else r["benchmark_score"],
        "invalid": sum(e["event"] == "invalid_credit" for e in events),
        "rail_credit_s": next(
            (e["t"] for e in events if e["event"] == "credit" and e["item"] == "bar"),
            "",
        ),
        "rail_in": int(end["delivered"]),
        "deck_ticks": bar["deck_ticks"],
        "lift_mm": bar["min_lift_mm"],
        "tilt_deg": bar["tilt_deg"],
        "left_N": bar["support_N"][0],
        "right_N": bar["support_N"][1],
        "extra_ticks": stats["incidental_ticks"],
        "first_pair": first.get("pair", ""),
        "first_s": first.get("t", ""),
        "depth_mm": stats["depth_mm"],
        "peak_rad_s": stats["peak_rad_s"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument(
        "--output", type=Path, default=Path("recordings/diagnostics.csv")
    )
    args = parser.parse_args()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with (
        args.output.open("w", encoding="utf-8", newline="") as f,
        ProcessPoolExecutor(args.workers) as pool,
    ):
        for i, row in enumerate(pool.map(measure, jobs())):
            if not i:
                out = csv.DictWriter(f, list(row), lineterminator="\n")
                out.writeheader()
            out.writerow(row)
            f.flush()
    print(i + 1, "measurements written to", args.output)


if __name__ == "__main__":
    main()
