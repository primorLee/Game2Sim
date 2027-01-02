"""Hold one part of Stretch's command after the first panel scan.

This pilot separates the wheel commands from the pan and tilt commands.
It does not immobilize bodies. All runs let the faults expire naturally,
so the matched baseline is interventions/no_repair.csv, not the winning film.
"""

import argparse
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TASK = HERE.parents[3] / "tasks/bombanana-04-direction-mixed"
sys.path.insert(0, str(TASK))


def run(seed, mode, *, collect=None):
    from env.relay import SignalError, Team
    from env.runtime import End, Run
    from policies.plans import no_repair

    s = Run("mixed", seed, "viewpoint", record=False, manual_seed=seed)
    robot = s.arm["B"]
    tracking = robot.track
    initial = None
    start_distance = 0.0
    start_t = 0.0
    edge = ""

    def altered(target, phase, origin):
        nonlocal initial, start_distance, start_t
        u = tracking(target, phase, origin)
        if initial is None and target == "signal":
            initial = s.d.ctrl[robot.ids[2:]].copy()
            start_distance = s.distance
            start_t = s.game.seconds
        if initial is not None:
            if mode == "head_only":
                u[:2] = 0.0
            elif mode == "wheels_only":
                u[2:] = initial
        return u

    robot.track = altered

    class EnoughFrames(Exception):
        pass

    if collect is not None:
        take = s.camera

        def record(name):
            image = take(name)
            if name == "relay":
                collect.append((round(s.game.seconds, 4), image.copy()))
                if len(collect) >= 17:
                    raise EnoughFrames
            return image

        s.camera = record
    try:
        no_repair(Team(s))
    except (End, EnoughFrames):
        pass
    except SignalError as exc:
        edge = str(exc)
    finally:
        s.finish()
    g = s.game
    events = g.events
    assert initial is not None
    return dict(
        seed=seed,
        mode=mode,
        complete=int(g.completed),
        seconds=g.seconds,
        end=edge or events[-1]["event"],
        steps=g.state()["score"],
        start_s=start_t,
        approach_m=round(start_distance, 5),
        after_m=round(s.distance - start_distance, 5),
        gestures=sum(e["event"] == "seen" for e in events),
        unclear=sum(e["event"] == "unclear" for e in events),
        obstruction=sum(e["event"] == "occlusion" for e in events),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("head_only", "wheels_only"))
    p.add_argument("--seeds", type=int, nargs="+", default=list(range(1, 17)))
    a = p.parse_args()
    path = HERE / "observations" / (a.mode + ".csv")
    with path.open("w", newline="") as output:
        for i, seed in enumerate(a.seeds):
            data = run(seed, a.mode)
            if i == 0:
                writer = csv.DictWriter(output, fieldnames=data)
                writer.writeheader()
            writer.writerow(data)
            output.flush()
            print(a.mode, seed, data["steps"], data["end"], data["after_m"], flush=True)


if __name__ == "__main__":
    main()
