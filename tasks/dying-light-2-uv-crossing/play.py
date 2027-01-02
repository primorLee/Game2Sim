import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from env.kit import stop
from env.trial import run

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("cases", nargs="+")
    p.add_argument("--start", type=int, default=100)
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--mirror", action="store_true")
    p.add_argument("--profile", choices=["light", "nominal", "heavy"], default="nominal")
    p.add_argument("--fine", action="store_true", help="Use the 1 ms diagnostic step")
    p.add_argument("--verbose", action="store_true")
    a = p.parse_args()
    try:
        for seed in range(a.start, a.start + a.count):
            for case in a.cases:
                name, _, off = case.partition(":")
                r = run(
                    name,
                    seed,
                    [off] if off else [],
                    mirror=a.mirror,
                    profile=a.profile,
                    dt=0.001 if a.fine else 0.002,
                )
                if a.verbose:
                    print(json.dumps(r), flush=True)
                print(
                    "GAIT",
                    case,
                    seed,
                    r["notes"],
                    r["seconds"],
                    r["benchmark_score"],
                    [(e["event"], e["t"], e["y"]) for e in r["events"]],
                    flush=True,
                )
        print("GAIT_DONE", flush=True)
    finally:
        stop()
