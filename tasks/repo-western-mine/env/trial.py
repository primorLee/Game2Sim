"""Plays one trial in a process of its own and reports it to run_trials.py."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

TASK = Path(__file__).resolve().parents[1]
RECORDS = TASK / "recordings"  # git leaves this folder out
LONGEST_S = 3600  # seconds on the clock on the wall, after which something must be wrong
STARTS_S = 900  # and so many until the game begins. Isaac Sim is slow when it starts for the first time
TRIES = 3  # it sometimes fails to start, or hangs, when many copies begin at once


def run(plan, seed, rules_off=()):
    name = RECORDS / "-".join([plan, str(seed), *(f"no_{rule}" for rule in rules_off)])
    RECORDS.mkdir(exist_ok=True)
    command = [sys.executable, "-m", "env.play", plan, "--seed", str(seed), "--out", str(name)]
    if rules_off:
        command += ["--off", *rules_off]
    record, log = name.with_suffix(".json"), name.with_suffix(".log")
    before = record.stat().st_mtime_ns if record.exists() else 0
    for _ in range(TRIES):
        play(command, log)
        if record.exists() and record.stat().st_mtime_ns != before:
            break
    else:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
        raise RuntimeError(f"the game left no record, see {log}: " + " | ".join(lines[-3:]))
    return report(json.loads(record.read_text(encoding="utf-8")))


def play(command, log):
    """Runs the game to its end. A process that hangs is stopped, and then there is no record."""
    with log.open("w", encoding="utf-8") as out:
        game, begun = subprocess.Popen(command, cwd=TASK, stdout=out, stderr=subprocess.STDOUT, env={**os.environ, "PYTHONUNBUFFERED": "1"}), time.time()
        try:
            while game.poll() is None:
                time.sleep(0.5)
                past = time.time() - begun
                if past > LONGEST_S or past > STARTS_S and "things worth $" not in log.read_text(encoding="utf-8", errors="replace"):
                    break
        finally:
            if game.poll() is None:
                game.kill()
                game.wait()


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
