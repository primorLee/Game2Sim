import json
import argparse
from .house import width_for

import numpy as np

from .move import Move
from policies.plans import play


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("plan", nargs="?", choices=["parallel", "serial"], default="parallel")
    doors = parser.add_mutually_exclusive_group()
    doors.add_argument("--seed", type=int, default=0)
    doors.add_argument("--width", type=float)
    args = parser.parse_args()
    parallel = args.plan == "parallel"
    width = width_for(args.seed) if args.width is None else args.width
    env = Move(record=True, width=width)
    events, duration = play(env, "parallel" if parallel else "serial")
    env.frames = [
        (np.r_[f[0], env.folded] if len(f[0]) < env.m.nq else f[0], *f[1:])
        for f in env.frames
    ]
    prefix = "parallel" if parallel else "serial"
    np.savez_compressed(
        prefix + ".npz",
        width=width,
        **dict(
            zip(
                ["q", "pos", "quat", "phase", "count", "time"],
                map(np.asarray, zip(*env.frames)),
            )
        ),
    )
    json.dump(
        dict(
            width=width,
            turns=env.turns,
            events=events,
            seconds=duration,
            before=env.before,
            after=env.after,
            grip_error=env.cloth.gap,
        ),
        open(prefix + ".json", "w"),
        indent=2,
    )
