"""Compare the complete event sequence to independent pose logs."""

import argparse
import csv
import gzip
import json
from pathlib import Path

from env.sim import LOGS


def compare(row, folder):
    plan = "lose-interception" if row["condition"] == "lose_rule_off" else row["plan"]
    with gzip.open(folder / f"{plan}-{row['seed']}.jsonl.gz") as f:
        actual = [e for line in f for e in json.loads(line)["events"]]
    expected = [json.loads(s) for s in Path(row["trace_ref"]).read_text().splitlines()]
    if actual != expected:
        raise ValueError(f"{plan} seed {row['seed']} changed")
    print(row["condition"], row["seed"], actual[-1]["event"], "same", sep=",")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logs", type=Path, default=LOGS)
    args = parser.parse_args()
    print("condition,seed,ending,events")
    with open("results/trials.csv") as table:
        for row in csv.DictReader(table):
            compare(row, args.logs)
