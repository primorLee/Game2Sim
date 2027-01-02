"""One new Kit process per game. Use env.trial.run for the public runner."""

import argparse
from pathlib import Path

from env.recording import save
from policies import plans


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--off", nargs="*", default=[])
    parser.add_argument("--dt", type=float, default=0.005)
    parser.add_argument("--render", action="store_true")
    args = parser.parse_args()
    from env.temple_env import TempleEnv

    env = TempleEnv(args.seed, args.off, render=args.render, dt=args.dt)
    try:
        getattr(plans, args.plan)(env)
    except Exception:
        save(args.out.with_suffix(".partial.gz"), env.record(args.plan, args.seed))
        raise
    record = env.record(args.plan, args.seed)
    save(args.out, record)
    for e in record["report"]["events"]:
        print(e)


if __name__ == "__main__":
    main()
