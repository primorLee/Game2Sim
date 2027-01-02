"""Check the independent replay ledger against the task tables, traces and digests."""
from collections import Counter
from pathlib import Path
import csv
import hashlib
import json
import sys


HERE = Path(__file__).resolve().parent
TASKS = HERE.parents[2]


def rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def events(ref):
    return " ".join(ev["event"] + ("." + str(ev["part"]) if "part" in ev else "")
                    for ev in map(json.loads, ref.read_text().splitlines()))


def verify(model, records, folder=None):
    task = TASKS / model
    results = task / "results"
    hashes = json.loads((results / "audit.json").read_text())["sha256"]
    table = rows(results / "trials.csv")
    names = {}
    for row in table:
        suffix = ""
        if row["condition"] == "lose_rule_off":
            suffix = "-ice_penalty" if "cold-storage" in model else "-dark_decay"
        name = row["plan"] + suffix + "-" + row["seed"] + ".npz"
        names[name] = row
    check(len(names) == len(table) == 64 and hashes.keys() == names.keys(), model)
    counts = Counter()
    for fresh in records:
        key = fresh["capture"]
        if folder is not None:
            source = folder / model / fresh["call"] / key
            check(hashlib.sha256(source.read_bytes()).hexdigest() == fresh["sha256"], source)
        if not fresh["call"].startswith(("single", "group")):
            check(fresh["matches_archive"] == "", key)
            continue
        row = names[key]
        counts[key] += 1
        check(fresh["matches_archive"] == "1" and fresh["sha256"] == hashes[key], key)
        check(fresh["events"] == events(task / row["trace_ref"]), key)
        check(fresh["end"] == row["notes"], key)
        for k, other in (("points", "benchmark_score"), ("seconds", "seconds"),
                         ("completed", "completed"), ("terminal_source", "source_score")):
            check(float(fresh[k]) == float(row[other]), (key, k))
    check(all(counts[k] == 1 + (int(v["seed"]) < 12002) for k, v in names.items()), model)
    for name in hashes:
        archive = results / "states" / name
        if archive.is_file():
            check(hashlib.sha256(archive.read_bytes()).hexdigest() == hashes[name], name)
        else:
            check(not name.startswith("win-"), name)
    count = sum(counts.values())
    print(model, count, "replays match,", len(records) - count, "additional runs")


if __name__ == "__main__":
    data = rows(HERE / "extra.csv")
    robots = sorted({row["robot"] for row in data})
    check(len(robots) == 3, robots)
    for name in robots:
        verify(name, [row for row in data if row["robot"] == name],
               Path(sys.argv[1]) if len(sys.argv) > 1 else None)
