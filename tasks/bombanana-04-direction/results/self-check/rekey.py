"""Repeat the separate handout-change study without touching results/trials.csv."""

import argparse
import csv
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("task", type=Path)
    cli.add_argument("--seeds", type=int, nargs="+", default=list(range(16)))
    cli.add_argument("--all-conditions", action="store_true")
    cli.add_argument("--output", type=Path)
    args = cli.parse_args()
    t = args.task.resolve()
    sys.path.insert(0, str(t))
    from env.trial import experiment

    folder = HERE / "transfer"
    folder.mkdir(exist_ok=True)
    dest = args.output or folder / (t.name + "-rerun.csv")
    os.environ.setdefault("RECORDINGS", str(t / "recordings" / "variable"))
    reference = folder / (t.name + ".csv")
    expected = {}
    if reference.exists():
        with reference.open() as f:
            expected = {(int(r["seed"]), r["condition"]): r for r in csv.DictReader(f)}
    conditions = {"win": ("win", [])}
    if args.all_conditions:
        conditions.update(
            lose=("lose", []), lose_rule_off=("lose", ["slider_drift"]), shortcut=("shortcut", [])
        )
    with dest.open("w", newline="") as f:
        out = csv.DictWriter(
            f, fieldnames="seed condition completed seconds source_score benchmark_score notes".split()
        )
        out.writeheader()
        for s in args.seeds:
            for name, (plan, off) in conditions.items():
                result = experiment(plan, s, off, manual_seed=s)
                row = dict(
                    seed=s,
                    condition=name,
                    completed=int(result["completed"]),
                    seconds=result["seconds"],
                    source_score=result["source_score"],
                    benchmark_score=result["benchmark_score"],
                    notes=result["notes"],
                )
                out.writerow(row)
                f.flush()
                old = expected.get((s, name))
                if old:
                    for key in ("seconds", "source_score", "benchmark_score", "completed"):
                        if abs(float(row[key]) - float(old[key])) > 0.00001:
                            raise ValueError((s, name, key))
                    if row["notes"] != old["notes"]:
                        raise ValueError((s, name, "termination"))
                print(t.name, name, s, row["notes"], row["seconds"], flush=True)


if __name__ == "__main__":
    main()
