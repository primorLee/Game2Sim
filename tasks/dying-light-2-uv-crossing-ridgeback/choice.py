"""Optional capacity experiment on the same roof. Does a stop save time overall?"""

import argparse
from contextlib import contextmanager
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

CAPACITIES = (13.4, 18.0, 26.0, 16.0)
ROUTES = ("win", "sprint")


@contextmanager
def reserve(seconds):
    """Configure both the reset charge and refill ceiling before making a stage.

    The optional level runs in a separate process. Never run two levels in
    threads. No state of a live trial is changed or supplied to a policy.
    """
    from env import rules, trial

    if seconds not in CAPACITIES or trial.CAP != 13.4 or rules.CAP != 13.4:
        raise ValueError("invalid or nested reserve configuration")
    saved = trial.CAP, rules.CAP
    try:
        trial.CAP = rules.CAP = seconds
        yield
    finally:
        trial.CAP, rules.CAP = saved


def schedule(seeds):
    # Exploratory levels on declared seeds. Then probe a new intermediate
    # budget on a separate block, after seeing the first sprint times.
    for seed in seeds:
        for cap in CAPACITIES[:3]:
            for plan in ROUTES:
                yield seed, cap, plan
    for seed in range(13060, 13076):
        for plan in ROUTES:
            yield seed, 16.0, plan


def name(job):
    seed, cap, plan = job
    return f"{seed}-{int(10 * cap)}-{plan}.npz"


def summarize(folder, jobs, output):
    import numpy as np
    from env.rules import inside, layout

    rows = []
    for job in jobs:
        seed, cap, plan = job
        path = folder / name(job)
        with np.load(path, allow_pickle=False) as d:
            report = json.loads(str(d["report"]))
            if report["start"] != layout(seed) or json.loads(str(d["off"])):
                raise ValueError(("map or disabled rule", job))
            # Rebuild the complete exposure trace without the task clock.
            q, health = cap, 1.0
            reserve_log, health_log = [q], [health]
            for pos in d["base"][1:]:
                if inside(pos, report["start"]):
                    q = min(cap, q + 7 * 0.02)
                else:
                    health = max(0.0, health - max(0.02 - q, 0.0))
                    q = max(0.0, q - 0.02)
                reserve_log.append(q)
                health_log.append(health)
            if not np.allclose(d["immunity"], reserve_log, atol=2e-6) or not np.allclose(
                d["health"], health_log, atol=2e-6
            ):
                raise ValueError(("meter mismatch", job))
            events = report["events"]
            plates = sum(e["event"] == "press" for e in events)
            pushes = sum(e["event"] == "push" for e in events)
            if report["completed"] and (plates, pushes) != (2, 2):
                raise ValueError(("missing physical event", job))
            rows.append(
                dict(
                    seed=seed,
                    capacity_s=cap,
                    plan=plan,
                    completed=int(report["completed"]),
                    end=report["notes"],
                    time_s=report["seconds"],
                    immunity_s=report["source_score"],
                    plates=plates,
                    pushes=pushes,
                    visits=sum(e["event"] == "enter_uv" for e in events),
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                )
            )
    with output.open("w", newline="") as stream:
        table = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    for cap in CAPACITIES:
        for plan in ROUTES:
            b = [r for r in rows if r["capacity_s"] == cap and r["plan"] == plan]
            print(
                cap,
                plan,
                sum(r["completed"] for r in b),
                "/",
                len(b),
                np.mean([r["time_s"] for r in b]),
                sorted(set(r["end"] for r in b)),
            )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--part", default="1/1")
    p.add_argument("--collect", type=Path)
    p.add_argument("--probe-only", action="store_true")
    a = p.parse_args()
    i, n = map(int, a.part.split("/"))
    if not 1 <= i <= n:
        p.error("bad part")
    jobs = list(schedule(json.loads((ROOT / "task.json").read_text())["seeds"]))
    if a.collect:
        summarize(a.folder, jobs, a.collect)
        return
    if a.probe_only:
        jobs = [job for job in jobs if job[1] == 16.0]
    from env.kit import boot, stop
    from env import trial

    try:
        boot()
        for job in jobs[i - 1 :: n]:
            seed, cap, plan = job
            target = a.folder / name(job)
            if target.exists():
                continue
            with reserve(cap):
                result = trial.run(plan, seed, [], record=target)
            print("CHOICE", job, result["notes"], result["seconds"], flush=True)
    finally:
        stop()


if __name__ == "__main__":
    main()
