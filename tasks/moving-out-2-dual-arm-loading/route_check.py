"""Exploratory test: lift above the divider instead of using the shared gap."""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env.rules import DEADLINE
from env.trial import simulate


def measure(job):
    seed, plan = job
    r = simulate(plan, seed, ("deadline",))
    stats = json.loads(r["notes"])
    return {
        "seed": seed,
        "plan": plan,
        "completed": int(r["completed"]),
        "seconds": r["seconds"],
        "within_deadline": int(r["completed"] and r["seconds"] <= DEADLINE),
        "incidental_ticks": stats["incidental_ticks"],
        "peak_rad_s": stats["peak_rad_s"],
        "depth_mm": stats["depth_mm"],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", type=int, default=2)
    p.add_argument("--output", type=Path, default=Path("recordings/routes.csv"))
    args = p.parse_args()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    jobs = [
        (s, plan)
        for s in range(3020, 3028)
        for plan in ("win", "lose", "high_parallel", "high_serial")
    ]
    with (
        ProcessPoolExecutor(args.workers) as pool,
        args.output.open("w", newline="") as f,
    ):
        for i, row in enumerate(pool.map(measure, jobs)):
            if not i:
                out = csv.DictWriter(f, list(row), lineterminator="\n")
                out.writeheader()
            out.writerow(row)
            f.flush()


if __name__ == "__main__":
    main()
