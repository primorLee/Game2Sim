"""Audit archived trajectories against the official traces. Run in the task directory."""

import csv
import gzip
import json
import sys
from pathlib import Path


def verify(directory, full=False):
    with open("results/trials.csv", newline="") as stream:
        trials = list(csv.DictReader(stream))
    checked = 0
    samples = 0
    for trial in trials:
        seed = trial["seed"]
        name = trial["condition"]
        log = directory / f"{name}-{seed}.jsonl.gz"
        n = (
            9
            if "Panda" in json.loads(Path("task.json").read_text())["robot"]["model"]
            else 8
        )
        if not (full or name == "win" or seed == "400" or log.exists()):
            continue
        events = []
        previous = None
        with gzip.open(log, "rt") as stream:
            for line in stream:
                item = json.loads(line)
                stamp = item["t"]
                if not (
                    stamp == 0 if previous is None else 0 < stamp - previous <= 0.050001
                ):
                    raise ValueError(f"{log} bad sample time {stamp}")
                if (len(item["q"]), len(item["dq"]), len(item["act"])) != (
                    n + 45,
                    n + 39,
                    n,
                ):
                    raise ValueError(f"{log} state dimensions at {stamp}")
                events.extend(item["events"])
                previous = stamp
                samples += 1
        trace = Path(trial["trace_ref"])
        if events != [json.loads(s) for s in trace.read_text().splitlines()]:
            raise ValueError(f"{log} differs from {trace}")
        if previous != float(trial["seconds"]) or item["score"] != float(
            trial["source_score"]
        ):
            raise ValueError(f"{log} differs from trial table")
        controls = [
            e["event"]
            for e in events
            if e["event"] in ("opened", "closed", "selected", "press")
        ]
        if (
            controls != ["opened", "selected", "press"]
            or next(e["product"] for e in events if e["event"] == "selected")
            != events[0]["product"]
        ):
            raise ValueError(f"{log} incorrect control sequence")
        if name == "win":
            grasps = [e["portion"] for e in events if e["event"] == "grasp"]
            releases = [
                e
                for e in events
                if e["event"] == "place_attempt" and e["bench_release"]
            ]
            if (
                len(set(grasps)) != 4
                or len(releases) != 4
                or events[-1]["event"] != "batch_completed"
            ):
                raise ValueError(f"{log} incomplete winning plan")
        checked += 1
    print(f"Checked {checked} recordings and {samples} state samples")


if __name__ == "__main__":
    verify(Path(sys.argv[1]), "--full" in sys.argv[2:])
