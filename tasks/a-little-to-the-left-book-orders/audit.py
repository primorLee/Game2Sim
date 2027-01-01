"""Audit sampled physical evidence and secondary successes after collecting recordings."""

import csv
import gzip
import json
from pathlib import Path
from env.rules import layout, by, X, TARGET, N


def rows(name, seed):
    suffix = "-off-order" if name.endswith("-off-order") else ""
    name = name.removesuffix(suffix)
    with gzip.open(Path("recordings") / f"{name}-{seed}{suffix}.jsonl.gz", "rt") as f:
        return [json.loads(line) for line in f]


def audit():
    out = []
    for seed in range(16):
        files = {
            key: rows(key, seed)
            for key in ("win", "alternate", "lose", "lose-off-order", "shortcut")
        }
        assert all(v[0]["q"] == files["win"][0]["q"] for v in files.values())
        assert [r["q"] for r in files["lose"]] == [
            r["q"] for r in files["lose-off-order"]
        ]
        for plan, frames in files.items():
            end = frames[-1]
            ids = [end["slots"].get(str(i)) for i in range(N)]
            held = {
                i
                for r in frames
                for i in r["held"]
                if r["q"][r["book_offset"] + 2 + 7 * i] > 0.10
            }
            assert end["score"] == int(plan in ("win", "alternate", "lose-off-order"))
            if plan == "shortcut":
                assert held == {0} and len(end["slots"]) == 1
                assert (
                    len(
                        {
                            e["slot"]
                            for r in frames
                            for e in r["events"]
                            if e["event"] == "settled"
                        }
                    )
                    == N
                )
                continue
            cue = {"win": "height", "alternate": "thickness"}.get(plan, "light")
            assert ids == by(layout(seed), cue) and held == set(range(N))
            error = max(
                max(
                    abs(end["q"][end["book_offset"] + 7 * i] - X[j]),
                    abs(end["q"][end["book_offset"] + 1 + 7 * i] - TARGET),
                )
                for j, i in enumerate(ids)
            )
            out.append(
                [plan, seed, end["score"], end["t"], len(held), round(error * 1000, 3)]
            )
    with open("results/physical-audit.csv", "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            [
                "plan",
                "seed",
                "solved",
                "seconds",
                "bilateral_lifts_above_100mm",
                "max_center_axis_error_mm",
            ]
        )
        writer.writerows(out)
    print(
        f"80 recordings checked. Worst center error on one axis: {max(r[-1] for r in out)} mm"
    )


if __name__ == "__main__":
    audit()
