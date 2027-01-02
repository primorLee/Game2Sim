"""Play every plan of a task on every seed and record one row per trial.

    python run_trials.py tasks/<task-id>                       all conditions, all seeds of task.json
    python run_trials.py tasks/<task-id> --only win --seeds 0-3
    python run_trials.py tasks/<task-id> --again               after a change of the code: play the trials of older code again
    python run_trials.py tasks/<task-id> --replay --seeds 0-2  play again and compare with the table
    python run_trials.py tasks/<task-id> --replay --endings    the same on another computer: numbers may differ, endings may not
    python run_trials.py tasks/<task-id> --try nothing         play any function of policies/plans.py and write nothing
    python run_trials.py tasks/<task-id> --part 2/8            one share of the work, for one of 8 machines
    python run_trials.py tasks/<task-id> --merge               put the shares together

The task provides `run(plan, seed, rules_off)` at the place named in task.json under "trial".
It plays one trial and returns a dictionary:

    completed        True or False
    timed_out        True if the clock ended the trial
    seconds          time that passed in the simulation
    source_score     the score by the rules of the game
    benchmark_score  your own score, or leave it out
    start            anything that describes the start, such as the poses of all objects after the reset
    events           a list of dictionaries, each with "t" (seconds) and "event" (a name)
    notes            anything worth knowing, or leave it out

Trials that are already in the table are skipped, so a run that was stopped goes on with the same command.
Seeds that task.json does not list, such as new layouts, get lines of their own in the summary, and the
three checks leave them out. Runs side by side need --part, because every trial rewrites the whole table.
Needs Python 3.9 or later and nothing else.
"""

import argparse
import importlib
import json
import os
import re
import sys
import traceback
from contextlib import ExitStack
from pathlib import Path

import trials

SAME = ["start", "completed", "timed_out", "seconds", "source_score", "benchmark_score", "prohibited_action"]
ENDING = ["completed", "timed_out", "prohibited_action"]


def numbers(text):
    """'0-3,7' becomes [0, 1, 2, 3, 7]."""
    out = []
    for piece in text.split(","):
        first, _, last = piece.partition("-")
        seeds = range(int(first), int(last or first) + 1)
        if not seeds:
            raise ValueError(f"{piece} counts down")
        out += seeds
    return out


def play(run, task, job, version):
    """One trial. Returns its row and its trace. A trial that crashes has no result, so it is played again later."""
    condition, plan, off, seed, trial = job
    row = dict.fromkeys(trials.FIELDS, "")
    row.update(version, task_id=task["id"], simulator_build=task.get("simulator", ""),
               condition=condition, plan=plan, seed=seed, trial=trial)
    try:
        told = run(plan, seed, off)
        events, start = told.get("events", []), told.get("start")
        forbidden = [e["event"] for e in events if e["event"] in task.get("prohibited_events", [])]
        trace = "".join(json.dumps(e, default=trials.plain) + "\n" for e in events)
        bare = lambda value: value.item() if hasattr(value, "item") else value  # one number of numpy or torch, also in an array
        row.update(
            start="" if start is None else trials.digest(start),
            completed=int(bool(told["completed"])), timed_out=int(bool(told["timed_out"])),
            seconds=round(bare(told["seconds"]), 3),
            source_score=round(bare(told["source_score"]), 6),
            benchmark_score="" if told.get("benchmark_score") is None else round(bare(told["benchmark_score"]), 6),
            prohibited_action=forbidden[0] if forbidden else "",
            trace_ref=f"results/traces/{condition}-{seed}-{trial}.jsonl", notes=told.get("notes") or "",
        )
        return {name: str(value) for name, value in row.items()}, trace
    except (Exception, SystemExit) as wrong:  # a simulator or a parser of the command line may want to end the process
        traceback.print_exc()
        row["notes"] = " ".join(f"error: {type(wrong).__name__}: {wrong}".split())  # in one line
        return {name: str(value) for name, value in row.items()}, ""


def outcome(row):
    word = "crashed" if trials.crashed(row) else ("completed" if trials.yes(row["completed"]) else "not completed")
    return f"{word:14} score {trials.score(row):g}"


def hold(path):
    """Keeps a second run away from one table. The system lets go of the file when this run ends, also when it is killed."""
    file = path.open("a")
    try:
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (BlockingIOError, PermissionError):
        file.close()
        sys.exit(f"Another run is writing {path.stem}.csv. Runs side by side need --part. Wait for all runs to finish before --merge.")
    except OSError:
        print("note     this file system has no locks, so make sure that no second run writes the same table")
    return file


def other(names, old, row):
    """The columns that differ between two rows."""
    number = lambda value: float(value) if re.fullmatch(r"-?\d+(\.\d*)?", value) else value  # a spreadsheet writes 38 for 38.0
    return [name for name in names if number(old[name]) != number(row[name])]


def compare(folder, old, row, trace):
    """What differs between a recorded trial and the same trial played again."""
    if trials.crashed(row):
        return [f"crashed, {row['notes']}"]
    differ = [f"{name} was {old[name] or 'empty'}, is {row[name] or 'empty'}" for name in other(SAME, old, row)]
    path = folder / old["trace_ref"]
    if path.is_file():
        before, now = path.read_text(encoding="utf-8").splitlines(), trace.splitlines()
        for at in range(max(len(before), len(now))):
            pair = [lines[at] if at < len(lines) else "nothing" for lines in (before, now)]
            if pair[0] != pair[1]:
                differ.append(f"the traces differ from event {at + 1} on: was {pair[0]}, is {pair[1]}")
                break
    return differ


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("task", type=Path)
    parser.add_argument("--only", help="conditions to run, separated by commas: " + ", ".join(trials.CONDITIONS))
    parser.add_argument("--seeds", type=numbers, help="for example 0-15 or 3,8")
    parser.add_argument("--repeats", type=int, help="trials per seed, for simulators that do not repeat exactly (default: as many as in the table, or 1)")
    parser.add_argument("--again", action="store_true", help="play trials again whose code has changed since")
    parser.add_argument("--replay", action="store_true", help="play trials of the table again, compare, and write nothing")
    parser.add_argument("--endings", action="store_true", help="with --replay: other numbers are no fault as long as a trial ends the same way, because physics may not repeat to the last digit on another processor")
    parser.add_argument("--try", dest="tried", metavar="PLAN", help="play any plan on --seeds (default: the first one), print how it ended, and write nothing")
    parser.add_argument("--off", metavar="RULE", help="with --try: switch this rule off")
    parser.add_argument("--part", help="K/N runs one of N shares")
    parser.add_argument("--merge", action="store_true", help="put the shares together and stop")
    asked = parser.parse_args()
    if asked.off and not asked.tried:
        parser.error("--off needs --try. The runs for the table switch the tested rule off by themselves, as the condition lose_rule_off")
    if asked.endings and not asked.replay:
        parser.error("--endings needs --replay")

    del sys.argv[1:]  # a scene with a parser of its own, as in the examples of Isaac Lab, would stumble over them
    trials.write_any_letter()
    folder = asked.task.resolve()
    task = trials.load_task(folder)
    results = folder / "results"
    table = results / "trials.csv"
    loose = trials.not_committed(folder)
    version = {"commit": (trials.commit_of(folder) or "no-git") + ("-changed" if loose else ""), "code": trials.code_of(folder, task)}
    current = lambda row: row.get("code") == version["code"]
    if asked.merge:
        results.mkdir(parents=True, exist_ok=True)
        with ExitStack() as locks:
            locks.enter_context(hold(table.with_suffix(".lock")))
            parts = sorted(results.glob("trials.part-*.csv"))
            for path in parts:  # keep each share from changing between reading it and removing it
                locks.enter_context(hold(path.with_suffix(".lock")))
            rows = {}
            for row in sorted((row for path in [table, *parts] for row in trials.read_rows(path)), key=current):
                trials.add(rows, row)  # rows of the present code come last, so an old share does not replace them
            trials.write_rows(table, rows.values())
            for path in parts:
                path.unlink()
        print(f"{len(parts)} shares, {len(rows)} trials in {table.name}\n\n{trials.summary(task, list(rows.values()))}")
        return

    sys.path.insert(0, str(folder))
    place, _, name = task["trial"].partition(":")
    run = getattr(importlib.import_module(place), name)
    if asked.tried:  # for seeds that are not reported, and for policies that are not in task.json
        broken = 0
        for seed in asked.seeds or task["seeds"][:1]:
            row, trace = play(run, task, ("try", asked.tried, (asked.off,) if asked.off else (), seed, 0), version)
            broken += trials.crashed(row)
            last = json.loads(trace.splitlines()[-1])["event"] if trace else "none"
            ending = row["notes"] if trials.crashed(row) else f"{row['seconds']} s, last event: {last}"
            print(f"  {asked.tried:14} seed {seed:<4} {outcome(row)}, {ending}", flush=True)
        sys.exit(1 if broken else 0)

    wanted = trials.conditions_of(task)
    if asked.only:
        unknown = set(asked.only.split(",")) - set(wanted)
        if unknown:
            sys.exit(f"task.json has no plan for {', '.join(sorted(unknown))}. It has {', '.join(wanted)}.")
        wanted = {name: wanted[name] for name in asked.only.split(",")}
    rows = trials.read_rows(table)
    seeds = asked.seeds if asked.seeds is not None else task["seeds"]
    repeats = asked.repeats or 1 + max((int(r["trial"]) for r in rows if int(r["seed"]) in seeds), default=0)
    todo = [(c, plan, off, s, t) for s in seeds for t in range(repeats) for c, (plan, off) in wanted.items()]
    if asked.seeds is None:  # new layouts that are in the table already
        todo += [(r["condition"], *wanted[r["condition"]], *trials.key(r)) for r in trials.split(task, rows)[1] if r["condition"] in wanted]
    played = lambda r: not trials.crashed(r) and r["plan"] == trials.conditions_of(task).get(r["condition"], [None])[0]
    finished = {(r["condition"], *trials.key(r)): r for r in rows if played(r)}
    place_of = lambda job: (job[0], job[3], job[4])
    if asked.part:
        share, _, shares = asked.part.partition("/")
        if not (share.isdecimal() and shares.isdecimal() and 1 <= int(share) <= int(shares)):
            sys.exit("--part counts from 1, for example 1/8 to 8/8.")
        todo = todo[int(share) - 1 :: int(shares)]
        table = results / f"trials.part-{share}-of-{shares}.csv"
        finished.update({(r["condition"], *trials.key(r)): r for r in trials.read_rows(table) if played(r)})
    if asked.replay:
        todo = [job for job in todo if place_of(job) in finished]
    else:  # a run that was stopped goes on, also with --again
        todo = [job for job in todo if place_of(job) not in finished or asked.again and not current(finished[place_of(job)])]

    print(f"{task['id']}: {len(todo)} trials to play, code {version['commit']}")
    if loose and todo and not asked.replay:
        print(f"note     not committed: {trials.few(loose)}. Commit it, or let git ignore it, before you play the trials you report")
    shares = [path.name for path in sorted(results.glob("trials.part-*.csv"))]
    if shares and not asked.part and not asked.replay:
        print(f"note     not in the table yet: {trials.few(shares)}. Put them in with --merge first, or their trials are played twice")
    older = sorted({r["commit"] for r in finished.values() if not current(r)})
    if older and not asked.again and not asked.replay:
        print(f"note     trials from code {', '.join(older)} are kept, and the code has changed since. Play them again with --again")
    elif not todo and not asked.replay:
        print("note     nothing was played, because the table holds these trials already. --replay repeats them and compares")

    if asked.replay:
        changed = ended = 0
        for job in todo:
            row, trace = play(run, task, job, version)
            differ = compare(folder, finished[place_of(job)], row, trace)
            changed += bool(differ)
            ended += bool(other(ENDING, finished[place_of(job)], row))
            print(f"  {job[0]:14} seed {job[3]:<4} " + ("\n" + " " * 27).join(differ or ["the same"]), flush=True)
        if not todo:
            sys.exit("\nThe table holds none of these trials.")
        told = f"\n{changed} of {len(todo)} trials differ, and {ended or 'none'} of them ended in another way."
        if ended or changed and not asked.endings:
            sys.exit(told)
        print(told if changed else f"\nAll {len(todo)} trials came out the same.")
        return

    broken = 0
    (results / "traces").mkdir(parents=True, exist_ok=True)
    lock = hold(table.with_suffix(".lock"))  # every trial rewrites the whole table, so two runs on one table lose rows
    try:
        for job in todo:
            row, trace = play(run, task, job, version)
            if row["trace_ref"]:
                (folder / row["trace_ref"]).write_bytes(trace.encode("utf-8"))
            rows = {(r["condition"], *trials.key(r)): r for r in trials.read_rows(table)}
            trials.add(rows, row)
            trials.write_rows(table, rows.values())
            broken += trials.crashed(row)
            print(f"  {job[0]:14} seed {job[3]:<4} {outcome(row)}", flush=True)
    finally:
        lock.close()
    print("\n" + trials.summary(task, trials.read_rows(table)))
    if broken:
        sys.exit(f"\n{broken} trials crashed. Results that were in the table before are still there. Fix the cause and start this again with the same options.")


if __name__ == "__main__":
    main()
