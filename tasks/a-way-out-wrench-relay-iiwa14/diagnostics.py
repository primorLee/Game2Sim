"""Run the additional layout and detector checks outside the four official conditions."""

import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env.trial import run

RELAX = "handoff"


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
    for solo in ("sender_only", "receiver_only", "unchecked", "occupied_cell"):
        jobs.extend((solo, seed, ()) for seed in range(16))
    jobs.append(("nothing", 0, ()))
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(play, jobs))
    path = Path(__file__).with_name("results") / "diagnostics.csv"
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        if row["plan"] == "occupied_cell":
            assert row["note"] == "cell under inspection", row
        if row["plan"] == "unchecked":
            assert row["note"] == "wait for empty hand at bars", row
        if row["completed"] != (row["plan"] in ("win", "shortcut")):
            raise RuntimeError(row)
    print(f"Passed {len(rows)} additional checks")
