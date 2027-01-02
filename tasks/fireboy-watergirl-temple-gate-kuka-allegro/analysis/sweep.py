"""Exercise every geometric survey seed with all rules on, outside the comparison table."""

import argparse
import csv
import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from statistics import mean

from analysis.audit import (
    OUT,
    TASK,
    check,
    digest,
    file_name,
    verify_events,
    verify_game,
)
from env.layout import build
from env.recording import read
from env.rules import GEMS, MILESTONES, ROBOTS, value
from env.trial import RECORDS, run

SEEDS = range(160)
TABLE = OUT / "sweep.csv"


def rows(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def replay_hashes():
    wins = [r for r in rows(OUT / "replay.csv") if r["condition"] == "win"]
    hashes = {int(r["seed"]): r["sha256"] for r in wins}
    check(
        len(wins) == len(hashes)
        and hashes.keys() == set(TASK["seeds"]) | set(range(100, 104))
        and all(r["same_row_and_events"] == r["same_bytes"] == "1" for r in wins),
        "missing or inconsistent winning replays",
    )
    return hashes


def survey_hashes(data, official):
    """Bind the full survey to all 16 declared and four unseen replay receipts."""
    check([int(r["seed"]) for r in data] == list(SEEDS), "survey seed coverage")
    for column in ("start", "sha256"):
        check(len({r[column] for r in data}) == len(SEEDS), "duplicate " + column)
    hashes = {int(r["seed"]): r["sha256"] for r in data}
    check(
        official.keys() == set(TASK["seeds"]) | set(range(100, 104))
        and all(hashes[seed] == digest for seed, digest in official.items()),
        "survey differs from formal wins",
    )
    return hashes


def measure(seed, official, commit, simulate, directory):
    # Keep all 20 published wins untouched. Only run the other 140 here.
    if simulate and seed not in official:
        run(TASK["plans"]["win"], seed)
    path = directory / file_name("win", seed)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if seed in official:
        check(sha == official[seed], f"formal recording changed at {seed}")
    game = read(path)
    report = game["report"]
    row = dict(
        report,
        seed=seed,
        condition="win",
        plan=game["plan"],
        commit=commit,
        start=digest(report["start"]),
    )
    events = report["events"]
    verify_events(row, events)
    carries = verify_game(game, row, events)
    return {
        "seed": seed,
        "holder": ROBOTS[build(seed)["holder"]],
        "start": row["start"],
        "seconds": report["seconds"],
        "ending": events[-1]["event"],
        "milestones": events[-1]["milestones"],
        "source_score": report["source_score"],
        "benchmark_score": report["benchmark_score"],
        "deposits": len(carries),
        "transport_m": round(sum(d["travel_m"] for d in carries), 4),
        "max_error_mm": max(d["error_mm"] for d in carries),
        "min_clearance_m": min(d["clearance_m"] for d in carries),
        "supported_samples": sum(d["supported_samples"] for d in carries),
        "min_bed_N": min(d["min_bed_N"] for d in carries),
        "max_pad_N": max(d["max_pad_N"] for d in carries),
        "sha256": sha,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    operation = p.add_mutually_exclusive_group()
    operation.add_argument(
        "--run", action="store_true", help="run new trials and write the ledger"
    )
    operation.add_argument(
        "--records",
        type=Path,
        nargs="?",
        const=RECORDS,
        help="read and audit 160 full recordings in this directory",
    )
    p.add_argument("--workers", type=int, choices=range(1, 9), default=1)
    args = p.parse_args()
    official = replay_hashes()
    trials = {
        int(r["seed"]): r for r in rows(OUT / "trials.csv") if r["condition"] == "win"
    }
    check(
        official.keys() == trials.keys(),
        "missing formal wins",
    )
    if args.run or args.records:
        with ThreadPoolExecutor(args.workers) as pool:
            jobs = [
                pool.submit(
                    measure,
                    i,
                    official,
                    trials[0]["commit"],
                    args.run,
                    args.records or RECORDS,
                )
                for i in SEEDS
            ]
            measured = []
            for seed, job in zip(SEEDS, jobs):
                if job.exception():
                    print(f"{seed} failed: {job.exception()}", flush=True)
                    continue
                result = job.result()
                measured.append(result)
                print(seed, result["ending"], result["seconds"], flush=True)
        check(len(measured) == len(SEEDS), "survey contains failed trials")
        if args.run:
            with TABLE.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(
                    f, fieldnames=list(measured[0]), lineterminator="\n"
                )
                writer.writeheader()
                writer.writerows(measured)
    data = rows(TABLE)
    if args.run or args.records:
        check(
            data == [{k: str(v) for k, v in r.items()} for r in measured],
            "sweep ledger differs",
        )
    survey_hashes(data, official)
    for i, r in enumerate(data):
        if i in official:
            check(
                r["start"] == trials[i]["start"]
                and r["seconds"] == trials[i]["seconds"],
                f"published run {i} differs",
            )
        check(
            r["holder"] == ROBOTS[build(i)["holder"]]
            and r["ending"] == "completed"
            and int(r["milestones"]) == MILESTONES
            and int(r["deposits"]) == len(GEMS)
            and float(r["benchmark_score"]) == 100
            and int(r["source_score"]) == 8
            and 0 < float(r["seconds"]) < value("time_limit")
            and float(r["transport_m"]) > 2 * len(GEMS)
            and 0 <= float(r["max_error_mm"]) < 3
            and float(r["min_clearance_m"]) > 0
            and int(r["supported_samples"]) > 0
            and float(r["min_bed_N"]) >= value("support_N")
            and float(r["max_pad_N"]) < value("finger_contact"),
            f"survey result {i}",
        )
    times = [float(r["seconds"]) for r in data]
    print(
        f"{len(data)} complete, {len(data) * len(GEMS)} deposits. Mean {mean(times):.3f} s, range {min(times):.3f} to {max(times):.3f} s."
    )
    print(
        f"{sum(int(r['supported_samples']) for r in data):,} post-deposit samples. "
        f"Minimum bed load {min(float(r['min_bed_N']) for r in data):.3f} N. "
        f"Minimum crystal clearance at openings {min(float(r['min_clearance_m']) for r in data):.3f} m."
    )


if __name__ == "__main__":
    main()
