"""Check the fresh replay ledger against the committed trials, traces and digests."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import sys

from collect import digest, receipts

HERE = Path(__file__).resolve().parent
ROBOTS = {"g1": "", "panda": "-panda", "gen3": "-gen3"}
SEEDS = set(range(40000, 40016))
CONTROLS = {"idle", "probe-short_board", "probe-short_bail", "probe-save_trip",
            "probe-wrong_side", "probe-outside", "probe-late", "probe-repeat",
            "probe-repeat_dry", "probe-empty", "probe-empty_dry"}


def lines(p):
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def validate(robot, records):
    first = HERE.parents[1]
    root = first.with_name(first.name + ROBOTS[robot])
    results = root / "results"
    trials = lines(results / "trials.csv")
    cold = json.loads((results / "repeat.json").read_text())["files"]
    other = {(r["condition"], r["seed"]): r for r in lines(results / "portability.csv")
             if int(r["seed"]) in SEEDS}
    assert len(records) == 131 and len(trials) == len(other) == len(cold) == 64
    staged = {p.name: p for p in (results / "states").glob("*.npz")}
    assert len(staged) == 18 and set(staged) <= set(cold)
    for key, path in staged.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == cold[key]["first"], path
    delivered = set()
    for r in trials:
        suffix = "-inflow" if r["condition"] == "lose_rule_off" else ""
        name = r["plan"] + suffix + "-" + r["seed"] + ".npz"
        assert name not in delivered
        delivered.add(name)
        events = [json.loads(s) for s in (root / r["trace_ref"]).read_text().splitlines()]
        fixed, tips, balls, order = receipts(events)
        if r["condition"] == "win":
            assert fixed == 2 and tips == 4 and balls == 36
            assert Counter(order) == Counter("NFBBBB")
        previous = other[r["condition"], r["seed"]]
        rows = [a for a in records if a["file"] == name]
        assert sum(a["call"].startswith("part") for a in rows) == 1
        assert sum(a["call"] == "single" + r["seed"] for a in rows) == int(int(r["seed"]) < 40002)
        for a in rows:
            assert a["seed"] == r["seed"] and int(a["seed"]) == events[0]["seed"]
            assert cold[name]["first"] == cold[name]["replay"] == previous["sha256"] == a["sha256"], name
            assert a["events_sha256"] == digest(events), name
            assert a["end"] == events[-1]["event"] == r["notes"] == previous["end"]
            assert (a["end"] == "safe") == bool(int(r["completed"])) == bool(int(r["source_score"]))
            assert (a["end"] == "bell") == bool(int(r["timed_out"]))
            assert a["points"] == r["benchmark_score"] == str(events[-1]["points"])
            assert float(a["seconds"]) == float(r["seconds"]) == events[-1]["t"]
            assert float(a["water"]) == events[-1]["water"]
            assert (int(a["seals"]), int(a["tips"]), int(a["caught"]), a["releases"]) == (fixed, tips, balls, order)
    assert set(cold) == delivered
    print(robot, "64 full replays plus 8 separate replays match. 18 local states match.")
    for grid in ("grid05", "grid10", "grid20"):
        cases = [a for a in records if a["call"].startswith("probe-" + grid + "-")]
        assert len(cases) == 16 and {int(a["seed"]) for a in cases} == SEEDS
        print(grid, dict(Counter(a["end"] for a in cases)))
    probes = [r for r in records if r["call"] in CONTROLS]
    assert len(probes) == len(CONTROLS) and {a["call"] for a in probes} == CONTROLS
    for a in probes:
        assert a["seed"] == "40000"
        if a["call"] == "idle":
            assert a["end"] == "sank" and a["points"] == "0" and a["seconds"] == "11.112"
    for a in records:
        assert 0 <= int(a["seals"]) <= 2 and 0 <= int(a["caught"]) <= 9 * int(a["tips"]) <= 36
        points = 20 * int(a["seals"]) + 40 * int(a["caught"]) // 36
        assert int(a["points"]) == (100 if a["end"] == "safe" else points)
    print("controls", dict(Counter(a["end"] for a in probes)))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O so the consistency checks are active")
    data = lines(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "replays.csv")
    assert len(data) == len({(r["robot"], r["call"], r["file"]) for r in data}) == 393
    for key in ROBOTS:
        validate(key, [r for r in data if r["robot"] == key])

    axes = lines(Path(sys.argv[2]) if len(sys.argv) > 2 else HERE / "axes.csv")
    seeds = {40000, 40001, 40008, 40009}
    assert len(axes) == 24
    for key in ROBOTS:
        for mode in ("depth20", "along20"):
            cases = [a for a in axes if a["robot"] == key and a["call"].startswith("probe-" + mode + "-")]
            assert len(cases) == 4 and {int(a["seed"]) for a in cases} == seeds
            print(key, mode, dict(Counter(a["end"] for a in cases)))
            for row in cases:
                if mode == "depth20" and key != "g1":
                    assert max(float(row["near_mm"]), float(row["far_mm"])) < 55
                    assert int(row["seals"]) == 0
                points = 20 * int(row["seals"]) + 40 * int(row["caught"]) // 36
                assert int(row["points"]) == (100 if row["end"] == "safe" else points)
    print("Checked 393 replay and control records plus 24 selected axis probes.")
