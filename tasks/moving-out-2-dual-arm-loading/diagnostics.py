"""Development controls. These do not write into trials.csv."""

import argparse
import csv
import json
from multiprocessing import Pool
from pathlib import Path

from env.trial import simulate


def measure(job):
    seed, plan, off = job
    r = simulate(plan, seed, (off,) if off else ())
    events = r["events"]
    stats = json.loads(r["notes"])
    lift = next((e for e in events if e["event"] == "cabinet_drive"), {})
    push = next((e for e in events if e["event"] == "cabinet_push"), {})
    first = stats["first"]
    return {
        "seed": seed,
        "plan": plan,
        "disabled": off,
        "seconds": r["seconds"],
        "completed": int(r["completed"]),
        "score": int(r["benchmark_score"]),
        "ending": events[-1]["event"],
        "invalid": sum(e["event"] == "invalid_credit" for e in events),
        "cabinet_s": next(
            (
                e["t"]
                for e in events
                if e["event"] == "credit" and e["item"] == "cabinet"
            ),
            "",
        ),
        "push_m": push.get("advance_m", ""),
        "both_push_ticks": push.get("both", ""),
        "both_ticks": lift.get("both", ""),
        "drive_ticks": lift.get("ticks", ""),
        "peak_m_s": stats["base_m_s"],
        "depth_mm": stats["depth_mm"],
        "incidental_ticks": stats["incidental_ticks"],
        "first_pair": next(iter(first), ""),
        "first_s": next(iter(first.values()), ""),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--jobs", type=int, default=1)
    p.add_argument("--output", default="results/controls.csv")
    opt = p.parse_args()
    jobs = [(s, a, "deadline") for s in range(5400, 5408) for a in ("win", "lose")]
    jobs += [
        (s, a, "")
        for s in range(5400, 5404)
        for a in (
            "simultaneous",
            "short_delay",
            "no_push",
            "parked",
            "open_left",
            "open_right",
            "left_only",
            "right_only",
        )
    ]
    jobs += [
        (s, "shortcut", a) for s in range(5400, 5404) for a in ("deadline", "delivery")
    ]
    jobs.extend([(5400, "right_first", "deadline"), (5400, "nothing", "")])
    with Pool(opt.jobs) as pool:
        rows = pool.map(measure, jobs, chunksize=1)
    with Path(opt.output).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} development runs in {opt.output}")


if __name__ == "__main__":
    main()
