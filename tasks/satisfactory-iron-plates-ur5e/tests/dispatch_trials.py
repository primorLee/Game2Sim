"""Run the optional timed orders, or audit their saved PhysX recordings."""

import argparse
import csv
import gzip
import json
import sys
from pathlib import Path


def summarize(path, plan, seed):
    with gzip.open(path, "rt") as f:
        trial = json.load(f)
    result = trial["result"]
    frames = trial["frames"]
    panel = frames[0]["panel"]
    events = result["events"]
    presses = [e for e in events if e["event"] == "button_pressed"]
    deliveries = [e["ore_id"] for e in events if e["event"] == "ore_deposited"]
    end = events[-1]
    if (
        trial["plan"] != plan
        or trial["seed"] != seed
        or trial["difficulty"] != "dispatch"
        or trial["rule_off"]
        or sorted(deliveries) != list(range(6))
        or [e["machine"] for e in presses] != ["smelter", "constructor"]
        or end["event"] not in ("completed", "power_trip", "order_expired")
        or result["completed"] != (end["event"] == "completed")
        or result["source_score"] != frames[-1]["panel"]["plates"]
    ):
        raise ValueError(f"Unexpected trace in {path}")
    return {
        "seed": seed,
        "plan": plan,
        "capacity_mw": panel["capacity"],
        "deadline_s": panel["deadline_seconds"],
        "constructor_after_smelter_s": round(presses[1]["t"] - presses[0]["t"], 4),
        "finish_after_smelter_s": round(end["t"] - presses[0]["t"], 4),
        "end": end["event"],
        "plates": result["source_score"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--read", type=Path, help="Audit existing recordings only")
    args = parser.parse_args()
    directory = args.read or Path("recordings")
    if args.read is None:
        from env.trial import run

    rows = []
    for seed in range(16):
        for plan in ("adaptive", "win", "lose"):
            if args.read is None:
                run(plan, seed, difficulty="dispatch")
            path = directory / f"dispatch-{plan}-normal-{seed}.json.gz"
            rows.append(summarize(path, plan, seed))
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)


if __name__ == "__main__":
    main()
