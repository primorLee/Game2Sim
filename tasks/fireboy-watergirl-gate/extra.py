"""Plays the plans that do not stand in task.json, and the rules that the table does not switch off. Writes results/extra.csv.

    python extra.py            play what is missing, one trial after the other
"""

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TABLE = HERE / "results" / "extra.csv"
FIELDS = ["plan", "rule_off", "seed", "completed", "timed_out", "seconds", "gems", "benchmark_score", "last_event", "why"]
ROUNDS = (
    [("wedge", "no_gate_blocking", seed, "the shortcut without the rule that stops it") for seed in range(400, 408)]
    + [("dash", "", seed, "one robot presses, lets go, and races the gate") for seed in (400, 401)]
    + [("drag", "", seed, "one robot pulls the shut gate open by friction") for seed in (400, 401)]
    + [("lift_partners_gem", "", 400, "a robot takes a gem of the other color"), ("throw", "", 400, "a robot throws its gem")]
    + [("lose", "exit_keeps_robot", 400, "the losing plan if an exit lets its robot go again")]
    + [("by_tools", "", seed, "the tools of a model alone") for seed in (400, 401)]
    + [("nothing", "", 400, "nobody acts")]
)


def main():
    sys.path.insert(0, str(HERE))
    from env.trial import run

    rows = []
    if TABLE.exists():
        with TABLE.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
    there = {(row["plan"], row["rule_off"], row["seed"]) for row in rows}
    for plan, off, seed, why in ROUNDS:
        if (plan, off, str(seed)) in there:
            continue
        told = run(plan, seed, (off,) if off else ())
        rows.append(dict(zip(FIELDS, (plan, off, seed, int(told["completed"]), int(told["timed_out"]), told["seconds"], told["source_score"], told["benchmark_score"], told["events"][-1]["event"], why))))
        with TABLE.open("w", encoding="utf-8", newline="") as file:
            table = csv.DictWriter(file, FIELDS, lineterminator="\n")
            table.writeheader()
            table.writerows(rows)
        print(plan, off, seed, "completed" if told["completed"] else "not completed", told["seconds"], told["events"][-1]["event"], flush=True)


if __name__ == "__main__":
    main()
