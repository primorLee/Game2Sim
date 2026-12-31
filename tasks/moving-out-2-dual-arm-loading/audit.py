"""Audit the paired trials and print effect sizes, using only the checked-in evidence."""

import csv
import itertools
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, stdev

ROOT = Path(__file__).resolve().parent


def main():
    task = json.loads((ROOT / "task.json").read_text())
    seeds = task["seeds"]
    with (ROOT / "results/trials.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    pairs = defaultdict(dict)
    by_seed = defaultdict(dict)
    shares = []
    gates = []
    for r in rows:
        s = int(r["seed"])
        plan = r["condition"]
        trace = [
            json.loads(line)
            for line in (ROOT / r["trace_ref"]).read_text().splitlines()
        ]
        assert trace[0]["event"] == "reset" and trace[0]["seed"] == s
        assert trace[-1]["t"] == float(r["seconds"])
        assert trace[-1]["event"] == (
            "complete" if r["completed"] == "1" else "deadline"
        )
        assert all(a["t"] <= b["t"] for a, b in itertools.pairwise(trace))
        assert not r["prohibited_action"]
        assert not any(e["event"] in task["prohibited_events"] for e in trace)
        assert plan not in pairs[s]
        pairs[s][plan] = r
        by_seed[s][plan] = trace
        counts = Counter(e["event"] for e in trace)
        delivered = set()
        for e in trace:
            if e["event"] == "credit":
                assert e["item"] not in delivered
                delivered.add(e["item"])
            elif e["event"] == "revoke":
                delivered.remove(e["item"])
        assert 20 * len(delivered) == float(r["benchmark_score"])
        assert int(r["source_score"]) == int(len(delivered) == 5)
        assert (
            counts["incidental"] == 0 and not json.loads(r["notes"])["incidental_ticks"]
        )
        if plan == "shortcut":
            assert any(e["event"] == "entered" and e["item"] == "R2" for e in trace)
            assert "R2" not in delivered and trace[-1]["missing"] == ["R2"]
            assert [
                e["event"]
                for e in trace
                if e.get("item") == "R2" and e["event"] in ("contact", "clear")
            ][-1] == "contact"
        if plan == "win":
            passages = [e for e in trace if e["event"] == "gate"]
            assert sorted(e["item"] for e in passages) == ["L1", "L2", "R1", "R2"]
            gates.extend(e["height_mm"] for e in passages)
            transfer = next(e for e in trace if e["event"] == "rail_transfer")
            assert transfer["deck_ticks"] == 0 and min(transfer["support_N"]) > 0
            shares.append(100 * transfer["support_N"][0] / sum(transfer["support_N"]))
    assert len({r["start"] for r in rows}) == len(pairs)
    diffs = []
    pct = []
    for s in seeds:
        block = pairs[s]
        assert {r["start"] for r in block.values()} == {block["win"]["start"]}
        t = by_seed[s]
        serial = t["lose"][1:-1]
        assert serial == t["lose_rule_off"][1 : 1 + len(serial)]
        assert t["lose_rule_off"][1 + len(serial)]["t"] > t["lose"][-1]["t"]
        start = next(i for i, e in enumerate(t["win"]) if e.get("item") == "L1")
        assert t["win"][1:start] == t["lose"][1:start]
        fast = float(block["win"]["seconds"])
        slow = float(block["lose_rule_off"]["seconds"])
        diffs.append(slow - fast)
        pct.append(100 * (slow - fast) / slow)
    print(
        f"{len(rows)} traces, {len(seeds)} matched sets, {len(shares)} complete staggered transfers"
    )
    for key in ("win", "lose_rule_off"):
        times = [float(pairs[s][key]["seconds"]) for s in seeds]
        print(key, "mean, min, max (s)", mean(times), min(times), max(times))
    print(
        "paired saving (s): mean, SD, min, max",
        mean(diffs),
        stdev(diffs),
        min(diffs),
        max(diffs),
    )
    print("mean within-layout saving (%)", mean(pct))
    print("range of left rail support shares (%)", min(shares), max(shares))
    print("carton center heights on gap entry (mm)", min(gates), max(gates))
    print(
        "peak joint speed (rad/s)",
        max(json.loads(r["notes"])["peak_rad_s"] for r in rows),
    )
    print(
        "maximum contact depth (mm)",
        max(json.loads(r["notes"])["depth_mm"] for r in rows),
    )


if __name__ == "__main__":
    main()
