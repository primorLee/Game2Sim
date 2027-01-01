"""Check public or complete recordings against logged evidence, using only Python."""

import argparse
import csv
import gzip
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TIPS = ["rubber_tip_left", "rubber_tip_right"]
BOUNDS = [
    (-6, 6),
    (-6, 6),
    (0, 1.1),
    (0, 0.52),
    (-1.39, 4.42),
    (-1.57, 0.56),
    (-3.14, 3.14),
    (-0.02, 0.04),
    (-4.04, 1.73),
    (-1.53, 0.79),
]


def read(folder, row):
    with gzip.open(folder / f"{row['condition']}-{row['seed']}.json.gz", "rt") as f:
        return json.load(f)


def audit(folder, row):
    data = read(folder, row)
    frames = data["frames"]
    event_file = ROOT / row["trace_ref"]
    events = [json.loads(line) for line in event_file.read_text().splitlines() if line]
    assert int(row["seed"]) == data["seed"]
    assert events == data["events"] and events[0]["layout"] == data["start"]
    assert all(
        e["event"] not in {"lost_grip", "miss", "misplaced", "timeout"} for e in events
    )
    assert all(a["t"] <= b["t"] for a, b in itertools.pairwise(events))
    assert events[-1]["t"] == float(row["seconds"])
    assert events[-1]["score"] == frames[-1]["score"] == float(row["source_score"])
    assert frames[-1]["benchmark_score"] == float(row["benchmark_score"])
    assert len(frames) == math.floor(float(row["seconds"]) * 20 + 1e-6)
    assert row["timed_out"] == "0" and not row["prohibited_action"]
    assert (row["completed"] == "1") == (row["condition"] in {"win", "lose_rule_off"})
    carried = 0
    labels = {}
    for index, f in enumerate(frames):
        labels[f["phase"]] = index
        assert f["t"] == (index + 1) / 20
        assert len(f["camera"]) == 12 and len(f["qpos"]) == 125
        assert all(map(math.isfinite, f["qpos"] + f["camera"]))
        assert len(f["ctrl"]) == len(BOUNDS)
        assert all(
            lo - 1e-9 <= v <= hi + 1e-9 for v, (lo, hi) in zip(f["ctrl"], BOUNDS)
        )
        assert f["contact_pairs"] and all(len(pair) == 2 for pair in f["contact_pairs"])
        if f["phase"].endswith("_carry"):
            name = f["phase"].split("_")[0]
            assert f["contacts"][name] == TIPS
            carried += 1
        check_frame(f, row)
    assert labels == data["labels"]
    assert carried > 0
    lifts = sum(e["event"] == "lift" for e in events)
    check_end(row, events, frames[-1], lifts)
    return {
        "condition": row["condition"],
        "seed": int(row["seed"]),
        "frames": len(frames),
        "events": len(events),
        "carry_samples": carried,
        "transports": lifts,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recordings", type=Path, nargs="?", default=ROOT / "recordings")
    parser.add_argument(
        "--all",
        action="store_true",
        help="include every locally recorded condition and compare rule-off pairs",
    )
    args = parser.parse_args()
    if not __debug__:
        raise RuntimeError("Run without -O so the checks are active")
    with (ROOT / "results/trials.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows
    selected = (
        rows
        if args.all
        else [
            r
            for r in rows
            if r["condition"] == "win"
            or (r["condition"] == "lose" and int(r["seed"]) == 0)
        ]
    )
    readings = []
    for row in selected:
        try:
            readings.append(audit(args.recordings, row))
        except Exception as error:
            raise RuntimeError(
                f"Check failed on {row['condition']} seed {row['seed']}"
            ) from error
    pairs = []
    if args.all:
        for row in rows:
            if row["condition"] != "lose":
                continue
            loss = read(args.recordings, row)
            relaxed = read(args.recordings, {**row, "condition": "lose_rule_off"})
            pairs.append(
                {"seed": int(row["seed"]), "identical_samples": compare(loss, relaxed)}
            )
    print(
        json.dumps(
            {
                "trials": len(readings),
                "frames": sum(x["frames"] for x in readings),
                "carry_samples": sum(x["carry_samples"] for x in readings),
                "transports": sum(x["transports"] for x in readings),
                "loss_and_rule_off": pairs,
                "records": readings,
            },
            indent=2,
        )
    )


def check_frame(f, row):
    assert len(f["outputs"]) == f["score"]
    assert f["benchmark_score"] == 20 * (min(3, f["score"]) + len(f["delivered"]))
    assert set(f["desk"]) <= set(f["live"])
    assert set(f["delivered"]) <= set(f["live"]) & {"chest", "anvil"}


def check_end(row, events, final, lifts):
    condition = row["condition"]
    assert lifts == (17 if condition in ("win", "lose_rule_off") else 16)
    recipes = [e for e in events if e["event"] in ("smelt", "chest", "anvil")]
    assert [e["product"] for e in recipes[:4]] == ["Fe3", "Fe4", "Fe5", "chest"]
    assert [e["inputs"] for e in recipes[:3]] == [["ore1"], ["ore2"], ["ore3"]]
    metal = {"Fe1", "Pb1"} if condition in ("lose", "lose_rule_off") else {"Pb1", "Pb2"}
    assert set(recipes[3]["inputs"]) == metal | {"wood1", "wood2"}
    consumed = [name for e in recipes for name in e["inputs"]]
    assert len(consumed) == len(set(consumed))
    if condition == "lose":
        assert events[-1]["event"] == "mixed_metals"
        assert final["desk"] == ["Fe2", "Fe3", "Fe4", "Fe5", "Pb2"]
    elif condition == "shortcut":
        assert events[-1]["event"] == "four_distinct"
        assert len(set(final["desk"])) == 4
        assert sum(e["event"] == "staged" for e in events) == 5
    else:
        assert events[-1]["event"] == "complete"
        assert set(final["delivered"]) == {"chest", "anvil"}
        assert len(recipes) == 5
        assert (
            set(recipes[-1]["inputs"])
            == {"Fe1", "Fe2", "Fe3", "Fe4", "Fe5", "Pb1", "Pb2"} - metal
        )


def compare(loss, relaxed):
    # At rejection, the intervention creates an anvil, changing the free bodies.
    a, b = loss["frames"], relaxed["frames"]
    assert a[:-1] == b[: len(a) - 1]
    assert a[-1]["ctrl"] == b[len(a) - 1]["ctrl"]
    assert a[-1]["t"] == b[len(a) - 1]["t"]
    assert loss["events"][-2]["event"] == "rejected"
    assert loss["events"][-2]["inputs"] == next(
        e["inputs"] for e in relaxed["events"] if e["event"] == "anvil"
    )
    return len(a) - 1


if __name__ == "__main__":
    main()
