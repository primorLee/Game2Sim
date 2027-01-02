"""Audit the contact evidence and events in full standard recordings."""

import argparse
import csv
import gzip
import itertools
import json
from pathlib import Path

EXPECTED = {
    "win": ("win", None, "completed", 4),
    "lose": ("lose", None, "power_trip", 0),
    "lose_rule_off": ("lose", "power_limit", "completed", 4),
    "shortcut": ("shortcut", None, "plan_finished", 0),
}


def audit(task, directory, row):
    plan, off, end, plates = EXPECTED[row["condition"]]
    seed = int(row["seed"])
    path = directory / f"standard-{plan}-{off or 'normal'}-{seed}.json.gz"
    with gzip.open(path, "rt") as f:
        data = json.load(f)

    def require(condition, label):
        if not condition:
            raise ValueError(f"{path.name} failed {label}")

    require(
        (data["seed"], data["plan"], data["rule_off"], data["difficulty"])
        == (seed, plan, off, "standard"),
        "trial identity",
    )
    result, frames = data["result"], data["frames"]
    events = result["events"]
    saved = (task / row["trace_ref"]).read_text().splitlines()
    require(events == [json.loads(e) for e in saved], "event trace")
    require(events[-1]["event"] == end, "ending")
    require(
        result["source_score"]
        == plates
        == int(row["source_score"])
        == frames[-1]["score"]
        == frames[-1]["panel"]["plates"],
        "plate count",
    )
    require(
        result["completed"] == bool(plates) == bool(int(row["completed"])), "success"
    )
    require(
        not result["timed_out"]
        and abs(result["seconds"] - float(row["seconds"])) < 0.001,
        "duration",
    )
    require(
        all(0 < b["t"] - a["t"] < 0.05001 for a, b in itertools.pairwise(frames)),
        "timebase",
    )
    require(
        not frames[0]["panel"]["feed_open"] and not frames[0]["panel"]["connected"],
        "reset",
    )
    names = [e["event"] for e in events]
    require("held_credited" not in names, "prohibited shortcut")
    intake = "held_rejected" if plan == "shortcut" else "ore_deposited"
    require(
        sorted(e["ore_id"] for e in events if e["event"] == intake) == list(range(6)),
        "six distinct pieces",
    )
    require(
        {p for f in frames for p in f["held"]} == {f"/World/Rock{i}" for i in range(6)},
        "six grips",
    )

    def touch(frame, body):
        return len(
            {
                link
                for pair in frame["contacts"]
                if body in pair
                for link in pair
                if link.endswith("finger")
            }
        )

    for n, control, direction, fingers in [
        ("feed_pulled", "/World/FeedLatch", -1, 2),
        ("power_pushed", "/World/PowerSlide", 1, 1),
    ]:
        require(names.count(n) == 1, n)
        event = events[names.index(n)]
        require(
            event["stroke_m"] >= 0.04 and event["contact_travel_m"] >= 0.030,
            n + " travel",
        )
        start = frames[0]["bodies"][control][0]
        require(
            any(
                abs(f["t"] - event["t"]) <= 0.1
                and touch(f, control) >= fingers
                and (f["bodies"][control][0] - start) * direction >= 0.033
                for f in frames
            ),
            n + " contact",
        )
    require(
        [e["machine"] for e in events if e["event"] == "button_pressed"]
        == ["smelter", "constructor"],
        "both buttons",
    )
    for machine in ("smelter", "constructor"):
        body = "/World/" + machine
        require(
            any(touch(f, body) and f["bodies"][body][2] <= 0.038 for f in frames),
            machine + " travel",
        )
    if plates:
        require(
            names.count("plates_produced") == 2 and names.count("ingot_produced") == 6,
            "recipe",
        )
    return [f["bodies"][f"/World/Rock{i}"][:2] for f in frames[:1] for i in range(6)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path("recordings"))
    parser.add_argument("--wins-only", action="store_true")
    args = parser.parse_args()
    task = Path(__file__).resolve().parents[1]
    with (task / "results/trials.csv").open() as f:
        rows = list(csv.DictReader(f))
    selected = ["win"] if args.wins_only else list(EXPECTED)
    index = {(r["condition"], int(r["seed"])): r for r in rows}
    if len(index) != len(rows) or set(index) != {
        (c, i) for c in EXPECTED for i in range(16)
    }:
        raise ValueError("Expected four conditions on each of 16 seeds")
    for seed in range(16):
        layouts = [audit(task, args.directory, index[c, seed]) for c in selected]
        if any(x != layouts[0] for x in layouts):
            raise ValueError(f"Layout mismatch on seed {seed}")
    print(
        "Verified",
        len(selected) * 16,
        "trials including six distinct inputs, pull, push and press",
    )
