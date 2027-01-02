"""Set the clock using 16 winning runs on build layouts, with the deadline disabled."""

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from math import ceil
from pathlib import Path

from env.rules import value
from env.trial import run

BUILD = range(20, 36)


def measure(seed):
    result = run("cooperate_and_hold", seed, ("deadline",))
    if not result["completed"] or result["benchmark_score"] != 100:
        raise RuntimeError(f"unresolved build seed {seed}: {result['notes']}")
    events = result["events"]
    return (
        seed,
        result["seconds"],
        *(
            next(e["t"] for e in events if e["event"] == target)
            for target in ("lever_flipped", "plate_latched")
        ),
    )


def limit(times):
    return 5 * ceil(1.5 * max(times) / 5)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", default=1, type=int, choices=range(1, 13))
    p.add_argument("--out", type=Path, default=Path("results/build.csv"))
    args = p.parse_args()
    with ThreadPoolExecutor(args.workers) as threads:
        rows = []
        for row in threads.map(measure, BUILD):
            print(*row, flush=True)
            rows.append(row)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("seed", "seconds", "lever_s", "ballast_s"))
        writer.writerows(rows)
    proposed = limit([r[1] for r in rows])
    print(f"Recommended {proposed} s. Configured {value('time_limit'):g} s.")


if __name__ == "__main__":
    main()
