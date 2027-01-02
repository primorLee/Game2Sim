"""Run from the repo root after --replay. Writes replays.csv to stdout.

Use --layouts for layouts.csv instead. Only the simulator's fresh recordings/
outputs are compared. The release copies in downloads/ are never consulted.
"""
import argparse
import csv
import gzip
import hashlib
import json
import subprocess
import sys
from itertools import zip_longest
from pathlib import Path

BASE = "fireboy-watergirl-temple-gate"
TASKS = {
    "Panda": Path("tasks") / BASE,
    "Jaco2": Path("tasks") / (BASE + "-kinova-jaco2"),
    "iiwa": Path("tasks") / (BASE + "-kuka-allegro"),
}
SEEDS = (0, 5, 12, 2)  # Only the last of these changes the first holder.
JOBS = [(c, i) for i in range(3) for c in ("win", "lose", "lose_rule_off", "shortcut")]
JOBS += [("win", 9), ("lose", 13)]


def layouts():
    # Fresh imports per folder prevent accidental reuse of the first env module.
    code = (
        "import json; from env.trial import describe; "
        f"print(json.dumps([describe(i) for i in {SEEDS}]))"
    )
    reference = None
    for robot, task in TASKS.items():
        starts = json.loads(subprocess.check_output([sys.executable, "-B", "-c", code], cwd=task))
        if reference is None:
            reference = starts
        for seed, start, first in zip(SEEDS, starts, reference):
            row = {k: v for k, v in start.items() if k not in ("layout", "problems")}
            status = start["problems"] or (["different from Panda"] if start != first else [])
            yield dict(robot=robot, seed=seed, **row, differences="|".join(status) or "none")


def compare(task, cfg, code, row, file):
    import trials

    with gzip.open(file, "rt", encoding="utf-8") as stream:
        record = json.load(stream)
    report = record["report"]
    events = report["events"]
    lines = (task / row["trace_ref"]).read_text(encoding="utf-8").splitlines()
    actual = [json.dumps(e) for e in events]
    mismatch = next((i for i, (a, b) in enumerate(zip_longest(lines, actual), 1) if a != b), 0)
    order = [e["event"] for e in events] == [json.loads(line)["event"] for line in lines]
    prohibited = next((e["event"] for e in events if e["event"] in cfg["prohibited_events"]), "")
    measured = dict(
        start=trials.digest(report["start"]),
        completed=int(report["completed"]),
        timed_out=int(report["timed_out"]),
        seconds=round(report["seconds"], 3),
        source_score=round(report["source_score"], 6),
        benchmark_score=round(report["benchmark_score"], 6),
        prohibited_action=prohibited,
        notes=report["notes"],
    )
    # The task code revision in the first event is independent of the merge HEAD.
    metadata = dict(
        task_id=cfg["id"], code=code, simulator_build=cfg["simulator"],
        plan=record["plan"], seed=record["seed"], trial=0,
        commit=events[0]["revision"][:len(row["commit"])],
    )
    errors = [k for k, v in {**measured, **metadata}.items() if str(v) != row[k]]
    if not order:
        errors.append("event_order")
    if mismatch:
        errors.append("trace")
    digest = hashlib.sha256(("".join(line + "\n" for line in actual)).encode()).hexdigest()
    return dict(
        **measured, events=len(events), order_equal=int(order),
        first_different_line=mismatch or "", replay_trace_sha256=digest,
        differences="|".join(errors) or "none",
    )


def replays():
    import trials

    for robot, task in TASKS.items():
        cfg = trials.load_task(task)
        code = trials.code_of(task, cfg)
        conditions = trials.conditions_of(cfg)
        table = trials.read_rows(task / "results/trials.csv")
        for condition, seed in JOBS:
            row, = [r for r in table if (r["condition"], int(r["seed"])) == (condition, seed)]
            plan, off = conditions[condition]
            stem = "-".join([plan, str(seed), *("no_" + name for name in off)])
            file = task / "recordings" / (stem + ".json.gz")
            metrics = compare(task, cfg, code, row, file)
            yield dict(robot=robot, condition=condition, seed=seed, **metrics)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layouts", action="store_true")
    args = parser.parse_args()
    sys.path.insert(0, str(Path("skills/game2sim/scripts").resolve()))
    rows = list(layouts() if args.layouts else replays())
    writer = csv.DictWriter(sys.stdout, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return int(any(row["differences"] != "none" for row in rows))


if __name__ == "__main__":
    sys.exit(main())
