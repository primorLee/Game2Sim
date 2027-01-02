"""Separate layouts used only after freezing the policies, plus a rule knockout."""

import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from env.sim import play
from policies import plans


def trial(job):
    seed, policy, off = job
    row = play(getattr(plans, policy), seed, off, record=False)
    events = row["events"]
    return {
        "seed": seed,
        "policy": policy,
        "off": "+".join(off),
        "end": events[-1]["event"],
        "seconds": round(row["seconds"], 4),
        "likes": events[-1]["likes"],
        "qualified": events[-1]["score"],
        "score": row["benchmark_score"],
        "routes": "".join(str(e["lane"]) for e in events if e["event"] == "route"),
        "opened": sum(e["event"] == "opened" for e in events),
        "presses": sum(e["event"] == "press" for e in events),
        "returned": sum(e["event"] == "delivered" for e in events),
    }


def audit():
    with open("results/trials.csv") as f:
        trials = list(csv.DictReader(f))
    assert len(trials) == 64
    by_seed = {}
    for row in trials:
        trace = [
            json.loads(line) for line in Path(row["trace_ref"]).read_text().splitlines()
        ]
        final = trace[-1]
        assert float(row["source_score"]) == final["score"]
        assert final["likes"] == sum(
            e["earned"] for e in trace if e["event"] == "delivered"
        )
        by_seed[int(row["seed"]), row["condition"]] = trace
        if row["condition"] == "win":
            action = [e["event"] for e in trace]
            assert (
                action.index("push_gate")
                < action.index("opened")
                < action.index("passed")
            )
            phases = [
                "two_hand_lift",
                "opened",
                "detected",
                "escaped",
                "timefall",
                "shelter",
                "push_ladder",
                "spanned",
                "crossing_contact",
                "press",
                "awaiting_network",
                "network_online",
                "order_complete",
            ]
            positions = [action.index(e) for e in phases]
            assert positions == sorted(positions)
            assert len(trace[0]["pads"]) == 6
            assert max(trace[0]["open_deg"]) < 2
            assert min(trace[0]["closed_deg"]) > 18
            assert next(e for e in trace if e["event"] == "escaped")["region"] == "MULE"
            assert next(e for e in trace if e["event"] == "shelter")["shell_pct"] < 100
            assert action.count("passed") == 5 and action.count("press") == 1
            assert action.count("delivered") == 6 and action.count("dock") == 1
            assert [e["case"] for e in trace if e["event"] == "delivered"] == [
                5,
                4,
                3,
                2,
                1,
                0,
            ]
            assert final["score"] == 6 and final["event"] == "order_complete"
    for seed in range(16):
        direct = by_seed[seed, "lose"]
        assert direct[:-1] == by_seed[seed, "lose_rule_off"][: len(direct) - 1]
        assert direct[-1]["event"] == "intercepted"
        assert by_seed[seed, "shortcut"][-1]["event"] == "unconfirmed"

        def route(condition, seed=seed):
            return [
                e["lane"] for e in by_seed[seed, condition] if e["event"] == "route"
            ]

        assert route("win")[1] != route("lose")[1]
    print("Verified all formal traces")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--audit-only", action="store_true")
    args = parser.parse_args()
    if not args.audit_only:
        jobs = [
            (s, p, ()) for s in range(11800, 11816) for p in ("win", "lose", "shortcut")
        ]
        jobs.extend((s, "shortcut", ("terminal",)) for s in range(16))
        with ProcessPoolExecutor(args.workers) as pool:
            rows = list(pool.map(trial, jobs))
        with open("results/extra.csv", "w", newline="") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=list(rows[0]), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(rows)
        for row in rows:
            if (
                row["end"]
                != {
                    "win": "order_complete",
                    "lose": "intercepted",
                    "shortcut": "order_complete" if row["off"] else "unconfirmed",
                }[row["policy"]]
            ):
                raise AssertionError(row)
    audit()
