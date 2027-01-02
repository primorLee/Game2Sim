"""Measures the robot before the level is designed around it. Not part of the trial table.

python -m pilot.measure grasp     every crop: lift, drive six legs with turns, four hard stops, put into the bin
python -m pilot.measure day       whole days without a clock, for every plan
python -m pilot.measure clock     whole days that end after 420 s, on seeds that were not used to choose this limit
"""

import json
import math
import statistics
import sys
from concurrent.futures import ProcessPoolExecutor

SEEDS = range(100, 116)  # for building only. The table will use 0 to 15


def grasp(job):
    seed, error = job
    from env.world import DayOver, World
    w, rows = World(seed, day_seconds=0, aim_error=error), []
    try:
        for slot, crop in enumerate(w.lay["ripe"]):
            held = w.harvest(crop)
            before, worst = w.in_hand(crop), 0.0
            x, y = w.at()
            for k, (gx, gy) in enumerate(((-2.1, y), (-2.1, -1.2), (2.1, -1.2), (2.1, 2.1), (-2.1, 2.1), (-2.1, y))):
                w.go(gx, gy)
                if k < 4:  # a hard stop: the reference jumps back to where the robot is now while it drives
                    hard_stop(w)
                worst = max(worst, math.dist(before, w.in_hand(crop)))
            kept = w.held[crop].on
            w.ship(slot)
            rows.append([held, kept, crop not in w.game.ripe, round(worst * 1000, 2)])
    except DayOver:
        pass
    return seed, error, rows, w.bumps + w.own


def hard_stop(w):
    """Drives off at full speed and brakes within 0.15 s, which is 4 m/s2."""
    from env.world import DT, SPEED
    yaw, v = w.ref["yaw"] + math.pi, 0.0
    w.turn(yaw)
    for k in range(140):
        v = min(SPEED, v + .6 * DT) if k < 125 else max(0.0, v - 4.0 * DT)
        w.ref["x"] += v * DT * math.cos(yaw)
        w.ref["y"] += v * DT * math.sin(yaw)
        w.step()
    w.wait(0.3)


def day(job):
    plan, seed, off, end = job
    from env.world import DayOver, World
    from policies import plans
    w = World(seed, off=off, day_seconds=end)
    try:
        getattr(plans, plan)(w)
    except DayOver:
        pass
    return plan, seed, list(off), w.game.completed, round(w.game.seconds, 1), w.game.score, w.bumps + w.own, [e["event"] for e in w.game.events]


if __name__ == "__main__":
    with ProcessPoolExecutor(int(sys.argv[2]) if len(sys.argv) > 2 else 8) as pool:
        if sys.argv[1] == "grasp":
            out = list(pool.map(grasp, [(s, e) for e in (0.0, 0.005, 0.01, 0.015) for s in SEEDS]))
            for e in (0.0, 0.005, 0.01, 0.015):
                rows = [r for _, err, rs, _ in out if err == e for r in rs]
                print(f"aim error {e*1000:4.0f} mm: {len(rows)} crops, lifted {sum(r[0] for r in rows)}, kept {sum(r[1] for r in rows)}, "
                      f"in the bin {sum(r[2] for r in rows)}, largest slip {max(r[3] for r in rows)} mm, bumps {sum(b for _, err, _, b in out if err == e)}")
        else:
            clock = sys.argv[1] == "clock"
            cases = (("win", ()), ("lose", ()), ("lose", ("day_end",)), ("shortcut", ())) if clock else \
                (("win", ()), ("lose", ()), ("shortcut", ()), ("shortcut", ("can_runs_dry",)))
            out = list(pool.map(day, [(p, s, o, 420.0 if clock else 0) for p, o in cases for s in (range(400, 416) if clock else SEEDS)]))
            for p, o in cases:
                rows = [r for r in out if r[0] == p and r[2] == list(o)]
                t = [r[4] for r in rows]
                print(f"{p:9} off={list(o)}: completed {sum(r[3] for r in rows)}/{len(rows)}, time {min(t)} to {max(t)} s, median {statistics.median(t)}, "
                      f"score {min(r[5] for r in rows)} to {max(r[5] for r in rows)}, bumps {sum(r[6] for r in rows)}")
    with open(f"pilot/{sys.argv[1]}.json", "w") as f:
        json.dump(out, f)
