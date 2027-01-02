"""Repeat the three comparison conditions and the nonlethal shortcut at 400 Hz.

The matched winning recordings are generated separately by analysis.rates.
Leave the official trial table and all its recordings untouched.
"""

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
FINE = RECORDS / "fine"
TABLE = OUT / "fine-controls.csv"
DT = 0.0025


def measure(key, seed, mode, commit):
    policy, off = plan(key)
    name = f"{key}-{seed}"
    path = FINE / (name + ".json.gz")
    if mode == "run" or (mode == "resume" and not path.exists()):
        invoke(
            "fine-" + name,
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
    row = dict(
        report,
        seed=seed,
        plan=policy,
        condition=key,
        commit=commit,
        start=digest(report["start"]),
    )
    events = report["events"]
    verify_events(row, events)
    deliveries = verify_game(game, row, events, dt=DT)
    closure = ""
    if key == "lose":
        released = sequence(events, "button_released")[0]["t"]
        closure = round(sequence(events, "gate_closed")[0]["t"] - released, 5)
    return dict(
        commit=commit[:7],
        condition=key,
        plan=policy,
        rule_off="".join(off),
        seed=seed,
        start=row["start"],
        physics_dt=DT,
        seconds=report["seconds"],
        result=events[-1]["event"],
        source_score=report["source_score"],
        milestones=events[-1]["milestones"],
        benchmark_score=report["benchmark_score"],
        prohibited=sum(e["event"] in PROHIBITED for e in events),
        delivered=len(deliveries),
        max_error_mm=max((d["error_mm"] for d in deliveries), default=""),
        gate_a_close_s=closure,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", dest="mode", action="store_const", const="run")
    mode.add_argument("--resume", dest="mode", action="store_const", const="resume")
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 9))
    args = parser.parse_args()
    commit = revision()
    check(commit, "commit the environment before running")
    FINE.mkdir(parents=True, exist_ok=True)
    data = {}
    with ThreadPoolExecutor(args.workers) as pool:
        tasks = {
            (key, seed): pool.submit(measure, key, seed, args.mode, commit)
            for key in ("lose", "lose_rule_off", "bypass", "shortcut")
            for seed in TASK["seeds"]
        }
        for pair, job in tasks.items():
            data[pair] = job.result()
    for seed in TASK["seeds"]:
        check(
            len({data[key, seed]["start"] for key in KEYS}) == 1,
            f"unmatched reset {seed}",
        )
    records = [data[key, s] for s in TASK["seeds"] for key in KEYS]
    if args.mode:
        with TABLE.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(
                stream, fieldnames=list(records[0]), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(records)
    with TABLE.open(encoding="utf-8") as stream:
        check(
            list(csv.DictReader(stream))
            == [{k: str(v) for k, v in r.items()} for r in records],
            "fine control table differs",
        )
    print(f"Verified {len(records)} matched 400 Hz controls.")


if __name__ == "__main__":
    main()
