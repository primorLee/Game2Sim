"""Conditional flood calculation on two unmodified, measured service schedules.

Only the game's inlet split varies. The motions, hit times and ball IDs
stay fixed. This is a sensitivity analysis, not a new simulation.
"""

import argparse
import json
from pathlib import Path


def schedule(r):
    start = r["start"]
    table = []
    action = []
    for e in r["events"]:
        t = round(e["t"] * 1000)
        if e["event"] == "sealed":
            k = e["station"]
            action.append(k[0].upper())
            table.append([t, k, 0])
        elif e["event"] == "outboard":
            table.append([t, "catch", len(e["ids"])])
        elif e["event"] == "bail":
            action.append("B")
    return dict(
        seed=r["events"][0]["seed"],
        near=round(1000 * start["leaks"][0]),
        order="".join(action),
        round_ms=round(r["seconds"] * 1000),
        events=table,
    )


def replay(line, near):
    """Inlet rates in milliunits/s, clock in ms, water in millionths."""
    if not isinstance(near, int) or not 0 <= near <= 540:
        raise ValueError("near rate outside sweep")
    rate = {"near": near, "far": 540 - near}
    now = 0
    water = high = 30000000
    for t, what, n in line["events"]:
        water += (t - now) * sum(rate.values())
        now = t
        high = max(high, water)
        if water >= 36000000:
            return "sank", water, high
        if what == "catch":
            water = max(0, water - n * 1000000)
        else:
            del rate[what]
    if rate or line["round_ms"] > 64000:
        raise ValueError("expected a full six-job schedule")
    return ("safe" if water <= 8000000 else "wet"), water, high


def spans(a, b):
    sections = []
    for x in range(541):
        flags = (replay(a, x)[0] == "safe", replay(b, x)[0] == "safe")
        tag = ("near first" if flags[0] else "bail first") if any(flags) else "neither"
        if all(flags):
            tag = "both"
        if not sections or sections[-1][2] != tag:
            sections.append([x, x, tag])
        else:
            sections[-1][1] = x
    return sections


def sweep(root, seeds):
    import numpy as np

    rows = []
    for i in seeds[::2]:
        plans = []
        scenes = []
        for seed in (i, i + 1):
            with np.load(root / f"win-{seed}.npz", allow_pickle=False) as state:
                r = json.loads(str(state["report"]))
            s = r["start"]
            if not r["completed"] or r["events"][0]["disabled"]:
                raise ValueError("need a normal recorded win")
            q = schedule(r)
            outcome, final, peak = replay(q, q["near"])
            if outcome != "safe" or final != round(1e6 * r["events"][-1]["water"]):
                raise ValueError("flood reconstruction mismatch")
            q.update(end=final / 1e6, peak=peak / 1e6)
            plans.append(q)
            scenes.append(s)
        if scenes[0] != dict(scenes[1], leaks=scenes[1]["leaks"][::-1]):
            raise ValueError("unmatched start")
        a, b = sorted(plans, key=lambda p: p["order"], reverse=True)
        if (a["order"], b["order"]) != ("NBBBBF", "BFBBBN"):
            raise ValueError("expected the two reference schedules")
        if replay(b, a["near"])[0] == "safe" or replay(a, b["near"])[0] == "safe":
            raise ValueError("leak swap did not separate plans")
        rows.append(dict(pair=i // 2, near_first=a, bail_first=b, intervals=spans(a, b)))
    return rows


if __name__ == "__main__":
    here = Path(__file__).resolve().parent
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=here / "results/states")
    p.add_argument("--save", type=Path)
    a = p.parse_args()
    seeds = json.loads((here / "task.json").read_text())["seeds"]
    rows = sweep(a.root, seeds)
    for r in rows:
        print(r["pair"], r["intervals"])
    if a.save:
        a.save.write_text(json.dumps(rows, indent=2) + "\n")
