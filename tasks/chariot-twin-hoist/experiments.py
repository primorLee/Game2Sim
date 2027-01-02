"""Extra checks outside the official table. One body and one hand per process."""

from pathlib import Path
import argparse
import csv
import json
import sys
from env import model

ALL = range(52000, 52016)
FIRST = range(52000, 52002)


def cases(suite):
    if suite == "hand":
        if model.LABEL != "Gen3":
            raise ValueError("only the Gen3 has the tool change")
        for seed in ALL:
            yield "unfiltered", seed
            if not model.DEX3:
                yield "win", seed
        if model.DEX3:
            for seed in FIRST:
                yield "open_thumb", seed
        return
    if suite == "holdout":
        for seed in range(53000, 53016):
            yield "win", seed
        return
    if suite != "stress":
        raise ValueError(suite)
    for seed in FIRST:
        for label in (
            "fine",
            "weak",
            "single",
            "left",
            "right",
            "swap_lr",
            "swap_rl",
            "peg",
            "flash",
            "reversed_split",
            "idle",
        ):
            yield label, seed


def play(label, seed, dest):
    from env.trial import run

    plan = dict(
        left="win",
        right="win",
        fine="win",
        weak="slack",
        swap_lr="exchange",
        swap_rl="exchange",
        flash="shortcut",
    ).get(label, label)
    ids = dict(left=(0,), right=(1,), swap_lr=(0,), swap_rl=(1,)).get(label, (0, 1))
    dt = 0.001 if label == "fine" else 0.002
    off = ["dwell"] if label == "flash" else []
    path = dest / f"{label}-{seed}.npz"
    result = run(plan, seed, off, record=path, ids=ids, dt=dt)
    row = dict(
        case=label,
        seed=seed,
        completed=int(result["completed"]),
        goals=result["goals"],
        reason=result["notes"],
        seconds=result["seconds"],
    )
    stats = result["diagnostics"]
    for key in [
        "best_ms",
        "best_error_mm",
        "rms_mm",
        "sway_mm",
        "peak_N",
        "max_excess_mm",
    ]:
        for i in (0, 1):
            values = stats[key]
            row[f"{key}_{i}"] = values[i] if i < len(values) else None
    for key in ["carry_ticks", "both_ticks", "max_axle_delta_mm", "cart_fork_peak_N"]:
        row[key] = stats[key]
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=["hand", "holdout", "stress"])
    parser.add_argument("--parallel-hand", action="store_true")
    parser.add_argument("--part", default="1/1")
    parser.add_argument("--out", type=Path, default=Path("recordings"))
    parser.add_argument("--merge", action="store_true")
    args = parser.parse_args()
    del sys.argv[1:]
    if args.parallel_hand:
        if model.LABEL != "Gen3":
            parser.error("The hand comparison uses only Gen3")
        model.use_parallel()
    prefix = args.suite + ("_parallel" if args.parallel_hand else "")
    items = list(cases(args.suite))
    i, n = map(int, args.part.split("/"))
    if not 1 <= i <= n <= len(items):
        parser.error("part must be K/N")
    folder = args.out / prefix
    folder.mkdir(exist_ok=True, parents=True)
    if args.merge:
        rows = []
        for file in sorted(folder.glob("part-*.csv")):
            with file.open() as src:
                rows += list(csv.DictReader(src))
        if sorted((r["case"], int(r["seed"])) for r in rows) != sorted(items):
            raise ValueError("duplicate or missing run")
        path = Path(__file__).resolve().parent / "results" / (prefix + ".csv")
        with path.open("w", newline="") as out:
            w = csv.DictWriter(out, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(sorted(rows, key=lambda r: (r["case"], int(r["seed"]))))
        print(len(rows), path.name)
        return
    with (folder / f"part-{i}-of-{n}.csv").open("w", newline="") as stream:
        w = None
        for case, seed in items[i - 1 :: n]:
            row = play(case, seed, folder)
            if w is None:
                w = csv.DictWriter(stream, fieldnames=list(row))
                w.writeheader()
            w.writerow(row)
            stream.flush()
            print("MEASURED", case, seed, row["reason"], row["goals"], flush=True)
    print("EXPERIMENT_DONE", flush=True)


if __name__ == "__main__":
    main()
