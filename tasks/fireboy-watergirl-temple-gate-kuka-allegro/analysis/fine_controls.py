"""Repeat the gate and sump interventions at 400 Hz with the same 100 Hz servos."""

import argparse
import csv
import hashlib
from concurrent.futures import ThreadPoolExecutor

from analysis.audit import (
    OUT,
    TASK,
    check,
    digest,
    plan,
    sequence,
    verify_events,
    verify_game,
)
from analysis.rerun import RECORDS, invoke
from env.recording import read, revision
from env.rules import PROHIBITED

KEYS = ("lose", "lose_rule_off", "shortcut", "bypass")
FILES = RECORDS / "fine"
TABLE = OUT / "fine-controls.csv"
DT = 0.0025


def play(key, seed, commit, run, resume):
    policy, off = plan(key)
    path = FILES / f"{key}-{seed}.json.gz"
    if run or (resume and not path.is_file()):
        invoke(
            f"fine-{key}-{seed}",
            "-m",
            "env.play",
            policy,
            "--seed",
            str(seed),
            "--out",
            path,
            "--dt",
            str(DT),
            "--off",
            *off,
        )
    game = read(path)
    report = game["report"]
    events = report["events"]
    check(events[0]["revision"] == commit, f"stale recording {path.name}")
    start = digest(report["start"])
    row = dict(
        report, seed=seed, plan=policy, condition=key, commit=commit, start=start
    )
    verify_events(row, events)
    landed = verify_game(game, row, events, physics_dt=DT)
    delay = ""
    if key == "lose":
        closed = sequence(events, "gate_closed")[0]
        unloaded = sequence(events, "button_released")[0]
        delay = round(closed["t"] - unloaded["t"], 5)
    return {
        "commit": commit[:7],
        "condition": key,
        "plan": policy,
        "rule_off": "".join(off),
        "seed": seed,
        "start": start,
        "physics_dt": DT,
        "seconds": report["seconds"],
        "result": events[-1]["event"],
        "source_score": report["source_score"],
        "milestones": events[-1]["milestones"],
        "benchmark_score": report["benchmark_score"],
        "prohibited": sum(e["event"] in PROHIBITED for e in events),
        "delivered": len(landed),
        "max_error_mm": max((d["error_mm"] for d in landed), default=""),
        "gate_a_close_s": delay,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--run", action="store_true", help="simulate all controls and write the table"
    )
    mode.add_argument(
        "--resume",
        action="store_true",
        help="simulate missing controls before verifying all",
    )
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 9))
    args = parser.parse_args()
    commit = revision()
    check(bool(commit), "the simulation revision must be committed")
    if args.run or args.resume:
        FILES.mkdir(parents=True, exist_ok=True)
    with (OUT / "trials.csv").open(encoding="utf-8") as f:
        trials = list(csv.DictReader(f))
    check(all(commit.startswith(t["commit"]) for t in trials), "trial code differs")
    seeds = TASK["seeds"]
    with ThreadPoolExecutor(args.workers) as pool:
        # Schedule the long timeouts first.
        jobs = {
            (key, s): pool.submit(play, key, s, commit, args.run, args.resume)
            for key in ("lose", "lose_rule_off", "bypass", "shortcut")
            for s in seeds
        }
        data = {pair: job.result() for pair, job in jobs.items()}
    for seed in seeds:
        # A fresh passive settle can give different encoders at the two rates.
        # verify_game checks the same surveyed layout at both rates.
        check(
            len({data[k, seed]["start"] for k in KEYS}) == 1,
            f"unmatched fine starts {seed}",
        )
    rows = [data[k, s] for s in seeds for k in KEYS]
    if args.run or args.resume:
        with TABLE.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    with TABLE.open(encoding="utf-8") as f:
        check(
            list(csv.DictReader(f))
            == [{k: str(v) for k, v in r.items()} for r in rows],
            "stale fine controls",
        )
    print(f"Verified {len(rows)} fine controls on {len(seeds)} matched layouts.")


if __name__ == "__main__":
    main()
