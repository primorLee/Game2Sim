"""Repeat the three comparison conditions and the nonlethal shortcut at 400 Hz.

The matched winning recordings are generated separately by analysis.rates.
Leave the official trial table and all its recordings untouched.
"""

import argparse
import csv
import re
from concurrent.futures import ThreadPoolExecutor

from analysis.audit import (
    ENDING,
    OUT,
    TASK,
    check,
    digest,
    plan,
    sequence,
    verify_departure,
    verify_events,
    verify_game,
)
from analysis.rates import LOADS, rows
from analysis.release import sha256
from analysis.rerun import RECORDS, invoke
from env.recording import read, revision
from env.rules import GEMS, MILESTONES, PROHIBITED, value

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
        sha256=sha256(path),
    )


def check_table():
    """Check the published comparison on a checkout without the full sensor logs."""
    with TABLE.open(encoding="utf-8") as stream:
        records = list(csv.DictReader(stream))
    with (OUT / "trials.csv").open(encoding="utf-8") as stream:
        expected_commit = next(csv.DictReader(stream))["commit"]
    expected = [(s, key) for s in TASK["seeds"] for key in KEYS]
    check(
        [(int(r["seed"]), r["condition"]) for r in records] == expected,
        "incomplete 400 Hz comparison",
    )
    starts = {}
    for (seed, key), row in zip(expected, records):
        name, off = plan(key)
        completed, timeout, source, score, reason = ENDING[key]
        where = f"400 Hz {seed} {key}"
        check(
            row["commit"] == expected_commit
            and row["plan"] == name
            and row["rule_off"] == "".join(off)
            and row["start"] == starts.setdefault(seed, row["start"])
            and re.fullmatch(r"[a-f0-9]{64}", row["sha256"])
            and float(row["physics_dt"]) == DT,
            where + " configuration",
        )
        seconds = float(row["seconds"])
        check(
            0 < seconds <= value("time_limit")
            and (seconds == value("time_limit")) == bool(timeout)
            and row["result"] == reason
            and int(row["prohibited"]) == 0
            and float(row["source_score"]) == source
            and float(row["benchmark_score"]) == score
            and int(row["milestones"]) == round(MILESTONES * score / 100)
            and int(row["delivered"]) == completed * len(GEMS),
            where + " outcome",
        )
        error, closure = row["max_error_mm"], row["gate_a_close_s"]
        check(0 <= float(error) < 3 if completed else error == "", where + " trays")
        check(
            0 < float(closure) < seconds if key == "lose" else closure == "",
            where + " gate",
        )
    check(len(set(starts.values())) == len(TASK["seeds"]), "duplicate survey")
    check(len({r["sha256"] for r in records}) == len(records), "duplicate recording")
    print(f"Checked {len(records)} published controls at 400 Hz.")
    return records


def check_pairs(controls):
    """Match the physical states before the decision or consequence on each route."""
    winners = {int(r["seed"]): r for r in rows(LOADS) if r["hz"] == "400"}
    table = {(int(r["seed"]), r["condition"]): r for r in controls}

    def load(path, row):
        check(sha256(path) == row["sha256"], f"recording changed at {path.name}")
        game = read(path)
        check(game["physics_dt"] == DT and game["seed"] == int(row["seed"]), path.name)
        return game

    for seed in TASK["seeds"]:
        win = load(RECORDS / f"instrumented-{seed}-400hz.json.gz", winners[seed])
        rush, latch, toxic, bypass = (
            load(FINE / f"{key}-{seed}.json.gz", table[seed, key]) for key in KEYS
        )
        who = f"400 Hz seed {seed}"
        for game in (rush, latch, toxic, bypass):
            check(game["report"]["start"] == win["report"]["start"], who + " reset")
        exchange = verify_departure(
            seed, *(g["report"]["events"] for g in (win, rush, latch)), records=None
        )
        for game, end in ((win, "decision_s"), (latch, "rush_release_s")):
            n = sum(f["t"] <= exchange[end] for f in rush["frames"])
            check(game["frames"][:n] == rush["frames"][:n], who + " " + end)
        # The toxic round includes one terminal sample exactly at entry.
        prefix = toxic["frames"][:-1]
        check(prefix == bypass["frames"][: len(prefix)], who + " shortcut motion")
        check(bypass["report"]["seconds"] < win["report"]["seconds"], who + " speed")
        print(seed, exchange)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--run", dest="mode", action="store_const", const="run")
    mode.add_argument("--resume", dest="mode", action="store_const", const="resume")
    mode.add_argument(
        "--table",
        dest="mode",
        action="store_const",
        const="table",
        help="check only the published rows, without local recordings",
    )
    mode.add_argument(
        "--pairs",
        dest="mode",
        action="store_const",
        const="pairs",
        help="compare local controls with 400 Hz winners from analysis.rates",
    )
    parser.add_argument("--workers", type=int, default=1, choices=range(1, 9))
    args = parser.parse_args()
    if args.mode in ("table", "pairs"):
        controls = check_table()
        if args.mode == "pairs":
            check_pairs(controls)
        return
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
    check_table()
    print(f"Verified {len(records)} matched 400 Hz controls.")


if __name__ == "__main__":
    main()
