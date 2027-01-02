"""Run fixed reference plans without writing to the review table."""

from argparse import ArgumentParser
from pathlib import Path
import json
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from env.kit import stop
from env.trial import run


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("plans", nargs="+")
    p.add_argument("--seed", type=int, default=16000)
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--record", type=Path)
    p.add_argument("--invert", action="store_true")
    p.add_argument("--fine", action="store_true")
    p.add_argument(
        "--profile", choices=("standard", "heavy", "light", "miss_bin"), default="standard"
    )
    p.add_argument("--verbose", action="store_true")
    args = p.parse_args()
    try:
        for seed in range(args.seed, args.seed + args.count):
            for c in args.plans:
                plan, _, rule = c.partition(":")
                tic = time.monotonic()
                tag = (
                    ("+" + rule if rule else "")
                    + ("-invert" if args.invert else "")
                    + ("-fine" if args.fine else "")
                    + ("-" + args.profile if args.profile != "standard" else "")
                )
                path = (
                    args.record / (plan + tag + "-" + str(seed) + ".npz") if args.record else None
                )
                out = run(
                    plan,
                    seed,
                    [rule] if rule else [],
                    dt=0.001 if args.fine else 0.002,
                    profile=args.profile,
                    record=path,
                    invert=args.invert,
                )
                if args.verbose:
                    print(json.dumps(out, indent=2))
                print(
                    seed,
                    c,
                    out["notes"],
                    out["seconds"],
                    out["events"][-1]["water"],
                    out["benchmark_score"],
                    "elapsed_s",
                    round(time.monotonic() - tic, 2),
                    flush=True,
                )
    finally:
        stop()


if __name__ == "__main__":
    main()
