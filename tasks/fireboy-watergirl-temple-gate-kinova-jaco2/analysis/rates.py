"""Measure the six carries on every formal winning layout at both solver rates."""

import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor

from analysis.audit import OUT, TASK, check
from analysis.rerun import RECORDS, invoke
from env.layout import build
from env.rules import GEMS, ROBOTS, value

SEEDS = [*TASK["seeds"], *range(100, 104)]
RATES = (200, 400)
TABLE = OUT / "rates.csv"
LOADS = OUT / "relay-loads.csv"


def rows(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def job(key):
    seed, hz = key
    invoke(
        f"substeps-{seed}-{hz}hz",
        "-m",
        "analysis.substeps",
        "--trial-seed",
        str(seed),
        "--dt",
        str(1 / hz),
    )


def collect(loads):
    revision = rows(OUT / "trials.csv")[0]["commit"]
    for seed in SEEDS:
        for hz in RATES:
            r = json.loads((RECORDS / f"substeps-{seed}-{hz}hz.json").read_text())
            check(
                r["revision"].startswith(revision)
                and r["seed"] == seed
                and r["physics_dt"] == 1 / hz
                and r["steps"] == round(r["seconds"] * hz)
                and r["max_hand_frame_disagreement_m"] < 0.000005,
                "invalid sensor run",
            )
            loads.append(
                {
                    "seed": seed,
                    "hz": hz,
                    "seconds": r["seconds"],
                    **r["relay"],
                    "sha256": r["sha256"],
                }
            )
            for gem in GEMS:
                yield {
                    "seed": seed,
                    "hz": hz,
                    "gem": gem,
                    "seconds": r["seconds"],
                    **r["carries"][gem],
                }


def validate(data, loads):
    wins = {
        int(r["seed"]): r for r in rows(OUT / "trials.csv") if r["condition"] == "win"
    }
    deposits = {
        (int(r["seed"]), r["gem"]): r
        for r in rows(OUT / "deliveries.csv")
        if r["condition"] == "win"
    }
    expected = [(s, h, g) for s in SEEDS for h in RATES for g in GEMS]
    check(
        [(int(r["seed"]), int(r["hz"]), r["gem"]) for r in data] == expected,
        "incomplete rate comparison",
    )
    times = {}
    for (seed, hz, gem), r in zip(expected, data):
        t, start, stop, settled = (
            float(r[k]) for k in ("seconds", "from_s", "until_s", "deposit_s")
        )
        peak = float(r["peak_at_s"])
        check(
            0 < start <= peak < stop
            and settled - stop >= value("settle_s") - 1e-7
            and settled < t < value("time_limit")
            and t == times.setdefault((seed, hz), t)
            and int(r["three_finger_steps"]) == round((stop - start) * hz)
            and float(r["min_pad_N"]) > value("finger_contact")
            and 0 <= float(r["max_slip_mm"]) < 3
            and 0 <= float(r["error_mm"]) < 3,
            f"carry at {seed} {hz} {gem}",
        )
        if hz == 200:
            ref = deposits[seed, gem]
            check(
                t == float(wins[seed]["seconds"])
                and (start, stop, settled, float(r["error_mm"]))
                == tuple(
                    float(ref[k])
                    for k in ("lift_s", "release_s", "deposit_s", "error_mm")
                ),
                "observer changed the declared run",
            )
    for hz in RATES:
        group = [r for r in data if int(r["hz"]) == hz]
        steps = sum(int(r["three_finger_steps"]) for r in group)
        slip = max(float(r["max_slip_mm"]) for r in group)
        error = max(float(r["error_mm"]) for r in group)
        print(
            f"{hz} Hz, {len(group)} carries, {steps:,} three_finger samples. Maximum slip {slip:.6f} mm, placement error {error:.3f} mm."
        )
    hashes = {
        int(r["seed"]): r["sha256"]
        for r in rows(OUT / "replay.csv")
        if r["condition"] == "win"
    }
    check(len(loads) == len(SEEDS) * len(RATES), "relay coverage")
    for row, (seed, hz) in zip(loads, [(s, h) for s in SEEDS for h in RATES]):
        check(
            int(row["seed"]) == seed
            and int(row["hz"]) == hz
            and row["holder"] == ROBOTS[build(seed)["holder"]]
            and float(row["seconds"]) == times[seed, hz]
            and int(row["transit_steps"]) > 0
            and int(row["overlap_steps"]) > int(row["single_contact_steps"]) >= 0
            and float(row["spring_N"]) >= value("plate_force")
            and min(
                float(row[k])
                for k in ("reaction_N", "min_stronger_contact_N", "clearance_m")
            )
            > 0
            and float(row["grip_N"]) > value("finger_contact")
            and (hz != 200 or row["sha256"] == hashes[seed]),
            f"relay {seed} {hz}",
        )
    print(
        f"{len(loads)} two-robot handovers, including byte comparison for each 200 Hz run."
    )
    drift = max(abs(times[s, 400] - times[s, 200]) for s in SEEDS)
    print(f"Maximum finish difference {drift:.4f} s.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--run",
        action="store_true",
        help="run in fresh processes, then write the table",
    )
    mode.add_argument(
        "--collect", action="store_true", help="write from existing substep records"
    )
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 9))
    args = parser.parse_args()
    if args.run:
        RECORDS.mkdir(exist_ok=True)
        with ThreadPoolExecutor(args.workers) as pool:
            list(pool.map(job, [(s, h) for h in reversed(RATES) for s in SEEDS]))
    if args.run or args.collect:
        loads = []
        results = list(collect(loads))
        validate(results, loads)
        for path, records in ((TABLE, results), (LOADS, loads)):
            with path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(
                    f, fieldnames=list(records[0]), lineterminator="\n"
                )
                writer.writeheader()
                writer.writerows(records)
    else:
        validate(rows(TABLE), rows(LOADS))
