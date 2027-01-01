"""Plays one trial in a process of its own and reports it to run_trials.py."""

import json
import os
import subprocess
import sys
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
RECORDS = TASK / "recordings"  # git leaves this folder out
LONGEST_S = 3600  # seconds on the clock on the wall, after which something must be wrong
TRIES = 3  # Isaac Sim sometimes fails to start when many copies begin at once


def run(plan, seed, rules_off=()):
    name = RECORDS / "-".join([plan, str(seed), *(f"no_{rule}" for rule in rules_off)])
    RECORDS.mkdir(exist_ok=True)
    command = [sys.executable, "-m", "env.play", plan, "--seed", str(seed), "--out", str(name)]
    if rules_off:
        command += ["--off", *rules_off]
    record, log = name.with_suffix(".json"), name.with_suffix(".log")
    before = record.stat().st_mtime_ns if record.exists() else 0
    for _ in range(TRIES):
        with log.open("w", encoding="utf-8") as out:
            subprocess.run(command, cwd=TASK, stdout=out, stderr=subprocess.STDOUT, timeout=LONGEST_S, env={**os.environ, "PYTHONUNBUFFERED": "1"})
        if record.exists() and record.stat().st_mtime_ns != before:
            break
    else:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        raise RuntimeError(f"the game left no record, see {log}: " + " | ".join(lines[-3:]))
    return report(json.loads(record.read_text(encoding="utf-8")))


def describe(seed):
    """What the seed decides, for scan_layouts.py. It needs numpy and scipy, and no simulator."""
    import env as _  # noqa: F401  it tells Python where haul is
    from haul.places import house_of
    from haul.scan import faults, numbers

    house = house_of(seed)
    goods = [[thing.kind.name, int(thing.worth), *(round(float(x), 3) for x in thing.at)] for thing in house.valuables]
    return {**numbers(house), "problems": faults(house), "layout": {"goods": goods, "docks": [list(map(int, cell)) for cell in house.exits]}}


def report(record):
    """What run_trials.py wants to know about a recorded game."""
    names = [thing["name"] for thing in record["valuables"]]
    events = []
    for e in record["events"]:
        event = {"t": e["time"], "event": e["what"]}
        if e["row"] >= 0:
            event["thing"] = f"{names[e['row']]} {e['row']}"
        if e["dollars"]:
            event["health" if e["what"] == "hurt" else "dollars"] = e["dollars"]
        if e["note"]:
            event["note"] = e["note"]
        if e["note"] == "through a wall":  # haul.game.OUTSIDE
            event["event"] = "through_a_wall"
        events.append(event)
    outcome = record["outcome"]
    return {
        "completed": outcome == "won",
        "timed_out": outcome == "late",
        "seconds": record["seconds"],
        "source_score": record["delivered"],
        "benchmark_score": record["score"],
        "start": record["start"],
        "events": events,
        "notes": f"{outcome}: {record['problem']}" if record["problem"] else outcome,
    }
