"""Enumerate allocations from recorded panels alone, without the policy or solver."""

import csv
from itertools import combinations
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parent
DAYS = dict(berries=6, meat=6, monster=6, carrot=10, pumpkin=10)


def certify(report):
    panel = report["start"]["percent"]
    names = list(panel)
    centres = [report["start"]["positions"][food] for food in names]
    values = list(panel.values())
    if centres != sorted(centres):
        raise ValueError("rack order")
    possible = set()
    for chosen in combinations(range(5), 2):
        good = []
        for elapsed in (0, 75):
            # Work in hundredths of a second so cutoff values remain exact.
            remaining = [
                480 * DAYS[name] * values[i]
                - 100 * elapsed
                - (25 if i in chosen else 50) * (1920 - elapsed)
                for i, name in enumerate(names)
            ]
            good.append(min(remaining) > 0)
        if good[0] != good[1]:
            raise ValueError("ambiguous timing bound")
        if good[0]:
            possible.add(chosen)
    if len(possible) != 1:
        raise ValueError("expected one viable pair")
    answer = possible.pop()
    actual = {e["item"] for e in report["events"] if e["event"] == "stored" and e["slot"] < 2}
    if actual != {names[i] for i in answer} or not report["completed"]:
        raise ValueError("physical assignment")
    return names, values, centres, answer


def proof():
    rows = []
    seeds = json.loads((ROOT / "task.json").read_text())["seeds"]
    for i in range(0, len(seeds), 2):
        pair = []
        for seed in seeds[i : i + 2]:
            with np.load(ROOT / "results" / "states" / f"win-{seed}.npz", allow_pickle=False) as d:
                report = json.loads(str(d["report"]))
            if report["events"][0]["seed"] != seed:
                raise ValueError("wrong reset")
            names, values, xyz, answer = certify(report)
            pair.append((names, values, xyz, answer))
            rows.append(
                dict(
                    seed=seed,
                    foods=" ".join(names),
                    freshness=" ".join(map(str, values)),
                    salt_cells=" ".join(str(j + 1) for j in answer),
                    feasible_pairs=1,
                    checked_pairs=10,
                )
            )
        a, b = pair
        if a[1:3] != b[1:3] or set(a[3]).intersection(b[3]):
            raise ValueError("unmatched pair")
        if sum(x != y for x, y in zip(a[0], b[0])) != 4:
            raise ValueError("identity exchange")
    return rows


if __name__ == "__main__":
    rows = proof()
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
