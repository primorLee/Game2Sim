"""Plays the conditions that the table of the Skill has no row for. Writes results/extra.csv and traces.

    no_memory    the best habit that luck.py has found for a player who remembers nothing. By the rules alone it wins about one bomb in seven

    python extra.py                      play what is missing on the 80 seeds of the table, one round after the other
    python extra.py --seeds 1000-1002
    python extra.py --part 2/8           one share of the rounds, in a table of its own
    python extra.py --merge              puts the shares together

A row that was played with other code, as its fingerprint in the column `code` tells, is played again.
"""

import argparse
import csv
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
CONDITIONS = {"no_memory": ("no_memory", "")}  # name -> the plan, and the rule that is off
FIELDS = ["commit", "code", "condition", "plan", "rule_off", "seed", "completed", "timed_out", "seconds", "source_score", "benchmark_score", "last_event", "trace_ref"]


def read(path):
    if not path.is_file():
        return []
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write(path, rows):
    """Writes the whole table and then puts it in place, so that a stop in between loses nothing."""
    new = path.with_suffix(".csv.new")
    with new.open("w", encoding="utf-8", newline="") as file:
        table = csv.DictWriter(file, FIELDS, lineterminator="\n")
        table.writeheader()
        table.writerows(sorted(rows, key=lambda row: (list(CONDITIONS).index(row["condition"]), int(row["seed"]))))
    os.replace(new, path)


def main():
    asked = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    asked.add_argument("--seeds", default="100-179", help="single seeds, and the first and the last one of a row")
    asked.add_argument("--only", nargs="+", choices=CONDITIONS, default=list(CONDITIONS))
    asked.add_argument("--part", default="1/1")
    asked.add_argument("--merge", action="store_true")
    asked = asked.parse_args()
    (RESULTS / "traces").mkdir(parents=True, exist_ok=True)
    whole, parts = RESULTS / "extra.csv", sorted(RESULTS.glob("trials.part-extra-*.csv"))  # git ignores files of this name
    if asked.merge:
        write(whole, {(row["condition"], row["seed"]): row for path in [whole, *parts] for row in read(path)}.values())
        for path in parts:
            path.unlink()
        print(f"{len(read(whole))} rounds in {whole.name}")
        return
    sys.path[:0] = [str(HERE), str(HERE.parents[1] / "skills" / "game2sim" / "scripts")]
    import trials

    from env.trial import run

    version = {"commit": trials.commit_of(HERE) or "no-git", "code": trials.code_of(HERE, trials.load_task(HERE))}
    version["commit"] += "-changed" if trials.not_committed(HERE) else ""
    spans = [[int(seed) for seed in span.split("-")] for span in asked.seeds.split(",")]
    seeds, (share, _, shares) = [seed for span in spans for seed in range(span[0], span[-1] + 1)], asked.part.partition("/")
    table = whole if shares == "1" else RESULTS / f"trials.part-extra-{share}-of-{shares}.csv"
    there = {(row["condition"], row["seed"]) for path in (whole, table) for row in read(path) if row["code"] == version["code"]}
    jobs = [(name, seed) for seed in seeds for name in CONDITIONS if name in asked.only]
    for name, seed in jobs[int(share) - 1 :: int(shares)]:
        if (name, str(seed)) in there:
            continue
        plan, rule = CONDITIONS[name]
        told = run(plan, seed, (rule,) if rule else ())
        trace = f"results/traces/{name}-{seed}-0.jsonl"
        (HERE / trace).write_text("".join(json.dumps(e) + "\n" for e in told["events"]), encoding="utf-8", newline="\n")
        row = {**version, "condition": name, "plan": plan, "rule_off": rule, "seed": seed, "completed": int(told["completed"]), "timed_out": int(told["timed_out"]), "seconds": told["seconds"],
               "source_score": told["source_score"], "benchmark_score": round(told["benchmark_score"], 6), "last_event": told["events"][-1]["event"], "trace_ref": trace}
        write(table, [*(old for old in read(table) if (old["condition"], old["seed"]) != (name, str(seed))), row])
        print(f"{name} {seed}", "completed" if told["completed"] else "not completed", told["seconds"], told["events"][-1]["event"], flush=True)


if __name__ == "__main__":
    main()
