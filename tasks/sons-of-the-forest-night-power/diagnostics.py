"""Run the additional layout and detector checks outside the four official conditions."""

import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env.trial import run

RELAX = "terminals"


def play(job):
    plan, seed, off = job
    trial = run(plan, seed, off)
    return {
        "plan": plan,
        "seed": seed,
        "disabled": ",".join(off),
        "completed": int(trial["completed"]),
        "seconds": trial["seconds"],
        "score": trial["benchmark_score"],
        "note": trial["notes"],
    }


if __name__ == "__main__":
    jobs = [("win", seed, ()) for seed in range(1000, 1016)]
    jobs.extend(("shortcut", seed, (RELAX,)) for seed in range(16))
    jobs.extend(("overload", seed, ()) for seed in range(16))
    jobs.extend(("repair", seed, ()) for seed in range(16))
    jobs.append(("nothing", 0, ()))
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows = list(pool.map(play, jobs))
    path = Path(__file__).with_name("results") / "diagnostics.csv"
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        if row["plan"] == "overload":
            assert row["note"] == "auxiliary load tripped the grid"
        if row["completed"] != (row["plan"] not in ("nothing", "overload")):
            raise RuntimeError(row)
    print(f"Passed {len(rows)} additional checks")
