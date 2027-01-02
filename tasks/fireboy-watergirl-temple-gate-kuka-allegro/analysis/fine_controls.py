"""Repeat the gate and sump interventions at 400 Hz with the same 100 Hz servos."""

import argparse
import csv
import hashlib
import json
import re
from concurrent.futures import ThreadPoolExecutor

from analysis.audit import (
    OUT,
    ROOT,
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
from env.rules import PROHIBITED, value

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


def compare(trials):
    """Compare the published 400 Hz ledger with the 200 Hz event streams."""
    with (OUT / "controls.jsonl").open(encoding="utf-8") as f:
        baseline = [*trials, *(json.loads(line) for line in f)]
    reference = {(int(r["seed"]), r["condition"]): r for r in baseline}
    with TABLE.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    pairs = [(s, k) for s in TASK["seeds"] for k in KEYS]
    check([(int(r["seed"]), r["condition"]) for r in rows] == pairs, "missing controls")
    check(len({r["sha256"] for r in rows}) == len(pairs), "duplicate controls")
    starts, drift = {}, []
    for row, pair in zip(rows, pairs):
        seed, key = pair
        base = reference[pair]
        if "trace_ref" in base:
            events = [
                json.loads(line)
                for line in (ROOT / base["trace_ref"]).read_text().splitlines()
            ]
        else:
            events = base["events"]
        verify_events(base, events)
        policy, mask = plan(key)
        count = len(sequence(events, "gem_deposited"))
        elapsed = float(row["seconds"])
        check(
            row["commit"] == base["commit"]
            and row["start"] == starts.setdefault(seed, row["start"])
            and re.fullmatch("[0-9a-f]{10}", row["start"])
            and re.fullmatch("[0-9a-f]{64}", row["sha256"])
            and row["plan"] == policy
            and row["rule_off"] == "".join(mask)
            and float(row["physics_dt"]) == DT
            and 0 < elapsed <= value("time_limit")
            and (elapsed == value("time_limit")) == (key == "lose")
            and row["result"] == base["notes"]
            and float(row["source_score"]) == float(base["source_score"])
            and float(row["benchmark_score"]) == float(base["benchmark_score"])
            and int(row["milestones"]) == events[-1]["milestones"]
            and int(row["prohibited"]) == 0
            and int(row["delivered"]) == count
            and (
                0 <= float(row["max_error_mm"]) < 3
                if count
                else row["max_error_mm"] == ""
            )
            and (
                0.60 < float(row["gate_a_close_s"]) < 0.80
                if key == "lose"
                else row["gate_a_close_s"] == ""
            ),
            f"different outcome at 400 Hz for {key}/{seed}",
        )
        drift.append(abs(elapsed - float(base["seconds"])))
    check(len(set(starts.values())) == len(TASK["seeds"]), "duplicate starts")
    print(
        f"Matched {len(rows)} outcomes at both rates. Largest time change {max(drift):.4f} s."
    )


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
    mode.add_argument(
        "--table-only",
        action="store_true",
        help="check the two published rates without recordings",
    )
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 9))
    args = parser.parse_args()
    with (OUT / "trials.csv").open(encoding="utf-8") as f:
        trials = list(csv.DictReader(f))
    if args.table_only:
        compare(trials)
        return
    commit = revision()
    check(bool(commit), "the simulation revision must be committed")
    if args.run or args.resume:
        FILES.mkdir(parents=True, exist_ok=True)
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
    compare(trials)


if __name__ == "__main__":
    main()
