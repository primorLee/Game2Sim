"""Compare all 64 regenerated trajectories without conflating outcomes with trace equality."""

import argparse
import csv
import hashlib
from pathlib import Path
import numpy as np
from audit import scan
from playback import read

ROOT = Path(__file__).resolve().parent / "results"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def first_difference(left, right):
    for i in range(max(len(left), len(right))):
        if i >= len(left) or i >= len(right) or left[i] != right[i]:
            return i + 1
    return 0


def compare(source, target, official_hash):
    expected = read(source)
    actual = read(target)
    original, repeat = expected["report"], actual["report"]
    if digest(source) != official_hash:
        raise ValueError(f"original hash mismatch: {source.name}")
    for field in ("seed", "start", "actual"):
        if original[field] != repeat[field]:
            raise ValueError(f"{field} mismatch: {target.name}")
    if expected["off"] != actual["off"] or list(expected["dofs"]) != list(
        actual["dofs"]
    ):
        raise ValueError(f"condition or model mismatch: {target.name}")
    check = scan(actual)
    foreign_hash = digest(target)
    outcome = all(
        original[key] == repeat[key] for key in ("notes", "completed", "timed_out")
    )
    reward = all(
        original[key] == repeat[key]
        for key in ("goals", "benchmark_score", "source_score")
    )
    first = first_difference(original["events"], repeat["events"])
    # At shared absolute times only. Each archive ends with a possibly shorter interval.
    shared, l, r = np.intersect1d(expected["step"], actual["step"], return_indices=True)
    cart = (
        np.linalg.norm(expected["items"][l, 0, :3] - actual["items"][r, 0, :3], axis=1)
        * 1000
    )

    def opened(events):
        return {e["station"]: e["t"] for e in events if e["event"] == "gate_open"}

    a, b = opened(original["events"]), opened(repeat["events"])
    delta = round(1000 * (repeat["seconds"] - original["seconds"]))
    return dict(
        file=source.name,
        seed=original["seed"],
        end=repeat["notes"],
        goals=repeat["goals"],
        same_outcome=int(outcome),
        same_score=int(reward),
        same_trace=int(first == 0),
        first_changed_event=first,
        duration_delta_ms=delta,
        opened_same_bins=int(set(a) == set(b)),
        max_gate_delta_ms=max(
            (round(abs(a[key] - b[key]) * 1000) for key in set(a) & set(b)), default=""
        ),
        matched_samples=len(shared),
        max_cart_difference_mm=round(float(cart.max()), 3),
        ticks=check["ticks"],
        carry_samples=check["carry_samples"],
        both_samples=check["both_samples"],
        same_file=int(official_hash == foreign_hash),
        sha256=foreign_hash,
    )


def inventory(folders):
    new = {}
    for folder in folders:
        for path in folder.glob("*.npz"):
            if path.name in new:
                raise ValueError(f"duplicate archive: {path.name}")
            new[path.name] = path
    with (ROOT / "audit.csv").open() as src:
        official = {r["file"]: r["sha256"] for r in csv.DictReader(src)}
    if set(official) != set(new) or len(new) != 64:
        raise ValueError(
            f"expected 64 files, missing or extra: {sorted(set(official) ^ set(new))}"
        )
    return [
        compare(ROOT / "states" / name, new[name], official[name])
        for name in sorted(new)
    ]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "runs",
        nargs="+",
        type=Path,
        help="One states folder, or several disjoint shards",
    )
    p.add_argument("--out", type=Path, help="CSV destination for a new comparison")
    p.add_argument(
        "--exact", action="store_true", help="Additionally require identical NPZ files"
    )
    args = p.parse_args()
    rows = inventory(args.runs)
    if args.out:
        with args.out.open("x", newline="") as dest:
            writer = csv.DictWriter(
                dest, fieldnames=rows[0].keys(), lineterminator="\n"
            )
            writer.writeheader()
            writer.writerows(rows)
    for field in (
        "same_outcome",
        "same_score",
        "same_trace",
        "same_file",
        "opened_same_bins",
    ):
        print(field, sum(r[field] for r in rows), "/", len(rows))
    print("Max end time shift (ms)", max(abs(r["duration_delta_ms"]) for r in rows))
    print("Max centre difference (mm)", max(r["max_cart_difference_mm"] for r in rows))
    if not all(
        r["same_outcome"] and r["same_score"] and (not args.exact or r["same_file"])
        for r in rows
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
