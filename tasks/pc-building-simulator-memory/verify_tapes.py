"""Check the public evidence against the CSV, the trace and both-finger samples.

No simulator, encoder, GPU, personal paths, or downloaded assets are needed.
Run this file from any working directory. The check only reads the public files.
"""

import csv
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def verify(tape, row, card):
    events = []
    previous = -1
    held = {}
    expected_count = {"warehouse": 5, "study": 5, "plant": 4, "bench": 2}[
        card["scenario"]
    ]
    with gzip.open(tape, "rt", encoding="utf-8") as stream:
        header = json.loads(next(stream))
        require(header["layout"]["seed"] == int(row["seed"]), "seed mismatch")
        require(header["hz"] == 20, "expected 20 Hz")
        indices = {n: i for i, n in enumerate(header["bodies"])}
        for line in stream:
            frame = json.loads(line)
            tick = frame["tick"]
            require(0 <= tick - previous <= 5, "recording gap")
            if previous < 0:
                require(tick == 0, "missing reset")
            previous = tick
            require(len(frame["body"]) == len(header["bodies"]), "body count")
            require(len(frame["camera"]) == len(header["cameras"]), "camera count")
            require(
                len(frame["axes"]) == len(header["cameras"]),
                "missing camera orientation",
            )
            events.extend(frame["events"])
            for item in frame["held"]:
                if item.startswith("item") and frame["body"][indices[item]][2] > 0.103:
                    held[item] = held.get(item, 0) + 1
    require(previous == round(float(row["seconds"]) * 100), "duration mismatch")
    require(frame["score"] == float(row["source_score"]), "source score mismatch")
    require(
        frame["progress"] == float(row["benchmark_score"]), "benchmark score mismatch"
    )
    require(
        (frame["status"] == "complete") == (row["completed"] == "1"), "wrong ending"
    )
    ref = (ROOT / row["trace_ref"]).resolve()
    require(ref.is_relative_to(ROOT / "results" / "traces"), "outside trace folder")
    require(
        events
        == [json.loads(line) for line in ref.read_text(encoding="utf8").splitlines()],
        "event mismatch",
    )
    if row["condition"] == "win":
        seen = {event["event"] for event in events}
        require(
            {"stroke", "push", "pull", "lift", "seated", "complete"} <= seen,
            "missing physical event",
        )
        require(
            len(held) == expected_count and min(held.values()) >= 2,
            "missing two-finger samples",
        )
        if card["scenario"] == "warehouse":
            require("drive" in seen, "missing drive")


def main():
    card = json.loads((ROOT / "task.json").read_text(encoding="utf8"))
    with (ROOT / "results/trials.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    checked = set()
    for row in rows:
        seed = int(row["seed"])
        if seed not in card["seeds"] or (
            row["condition"] != "win" and seed != card["seeds"][0]
        ):
            continue
        suffix = (
            "-" + card["tested_rule"] if row["condition"] == "lose_rule_off" else ""
        )
        tape = (
            ROOT
            / "results/games"
            / (row["plan"] + "-" + str(seed) + suffix + ".jsonl.gz")
        )
        require(tape.resolve().parent == ROOT / "results/games", "bad path")
        verify(tape, row, card)
        checked.add((seed, row["condition"]))
    required = {(seed, "win") for seed in card["seeds"]}
    required.update(
        (card["seeds"][0], condition)
        for condition in ("lose", "lose_rule_off", "shortcut")
    )
    require(required == checked, "incomplete set")
    print(card["id"], len(checked), "recordings agree with the table and traces")


if __name__ == "__main__":
    main()
