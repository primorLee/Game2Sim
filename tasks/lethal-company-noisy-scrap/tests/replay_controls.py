"""Replay supplementary controls without replacing the recorded evidence."""

import argparse
from collections import Counter
import csv
import os
from pathlib import Path
import sys

TASK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(TASK), str(TASK.parents[1] / "skills/game2sim/scripts")]

import trials
from env.rules import Game
from env.sim import Simulation
from env.trial import run, layout

PAIRED = ("vision_baseline", "fixed4", "fixed5", "both")
SWITCHES = {
    "slow_open": ("both", ("departure",)),
    "dup_open": ("shortcut", ("manifest",)),
    "idle": ("nothing", ()),
}
DOOR = ("front", "side", "miss", "early", "skip")
DEV_SEED = 106


def door(name, seed):
    """Use the ordinary delivery skills, changing only the indicated intervention."""
    spec = layout(seed)
    blocked = name in ("front", "side")
    if blocked:
        spec["obstruction"] = name
    game = Game()
    s = Simulation(spec, game)
    try:
        for i, y in enumerate(s.pickups):
            s.drive(0, y)
            s.pick()
            s.deliver(i, bool(s.cue().any()))
            if name == "early" or game.over:
                break
        if name != "skip":
            s.drive(-0.09 if name == "miss" else 0, 4.22)
            s.press()
        s.depart()
        if not game.over:
            s.wait()
        stop = False
        if blocked:
            panel = "hatch_panel" if name == "front" else "side_panel"
            pair = {s.m.geom("test_stop").id, s.m.geom(panel).id}
            stop = any(set(p) == pair for p in s.d.contact.geom)
        return dict(
            start=s.start,
            completed=game.completed,
            timed_out=game.timed_out,
            seconds=round(game.seconds, 3),
            source_score=game.score,
            benchmark_score=16 * game.score + 20 * int(game.completed),
            events=game.events,
            notes=game.events[-1]["event"],
            travel_m=round(float(s.hatch[0]), 6),
            stop_contact=int(stop),
        )
    finally:
        s.close()


def result(name, seed):
    if name in DOOR:
        r = door(name, seed)
    else:
        plan, off = SWITCHES.get(name, (name, ()))
        r = run(plan, seed, off)
    count = Counter(e["event"] for e in r["events"])
    return dict(
        plan=name,
        seed=seed,
        start=trials.digest(r["start"]),
        completed=int(r["completed"]),
        timed_out=int(r["timed_out"]),
        seconds=r["seconds"],
        source_score=r["source_score"],
        benchmark_score=r["benchmark_score"],
        notes=r["notes"],
        press=count["pressed"],
        closed=count["closed"],
        pull=count["pull"],
        travel_m=r.get("travel_m", ""),
        stop_contact=r.get("stop_contact", ""),
        duplicate_credit=count["duplicate_credit"],
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=(*PAIRED, *SWITCHES, *DOOR))
    parser.add_argument("--seed", type=int)
    asked = parser.parse_args()
    os.environ.pop("RECORD_TRIALS", None)
    with (TASK / "results/controls.csv").open() as f:
        table = list(csv.DictReader(f))
    expected = {(n, s) for n in PAIRED for s in trials.load_task(TASK)["seeds"]}
    expected.update((n, DEV_SEED) for n in (*SWITCHES, *DOOR))
    if (
        len(table) != len(expected)
        or {(r["plan"], int(r["seed"])) for r in table} != expected
    ):
        raise SystemExit("Missing, repeated or unexpected control rows")
    attempted = 0
    for row in table:
        name, seed = row["plan"], int(row["seed"])
        if asked.only and asked.only != name:
            continue
        if asked.seed is not None and asked.seed != seed:
            continue
        actual = {key: str(value) for key, value in result(name, seed).items()}
        if actual != row:
            diff = {
                k: (row.get(k), actual.get(k))
                for k in row.keys() | actual.keys()
                if row.get(k) != actual.get(k)
            }
            raise SystemExit(f"{name} {seed} changed: {diff}")
        print(f"{name} {seed} matched", flush=True)
        attempted += 1
    if not attempted:
        parser.error("No matching control")
    print(f"{attempted} controls matched")


if __name__ == "__main__":
    main()
