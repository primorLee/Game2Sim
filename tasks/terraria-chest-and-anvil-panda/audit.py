"""Check downloaded or local state records against the independent trial table and logs."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from env.pipeline.tape import Tape

ROOT = Path(__file__).resolve().parent


def require(yes, message):
    if not yes:
        raise ValueError(message)


def start_hash(start):
    wire = re.sub(r"-0\.0\b", "0.0", json.dumps(start, sort_keys=True))
    return hashlib.sha256(wire.encode()).hexdigest()[:10]


def actions(tape, condition):
    meta = tape.meta
    log = meta["events"]
    kinds = [e["event"] for e in log]
    for name, n in (("pull", 1), ("push", 3), ("press", 2), ("smelt", 3), ("chest", 1)):
        require(kinds.count(name) == n, f"{name} count")
    for e in log:
        if e["event"] == "push":
            require(e["travel"] >= 0.093, "unmeasured push")
        if e["event"] in ("press", "pull"):
            require(e["stroke"] >= {"press": 0.016, "pull": 0.10}[e["event"]], "short stroke")
    expected = {
        "win": "complete",
        "lose": "mixed_metals",
        "lose_rule_off": "complete",
        "shortcut": "four_distinct",
    }
    require(expected[condition] == meta["notes"], "unintended failure or success")
    require(
        meta["off"] == (["uniform_anvil"] if condition == "lose_rule_off" else []),
        "rule mismatch",
    )
    plates = next(e for e in log if e["event"] == "chest")
    require(
        sorted(plates["inputs"])
        == sorted(["wood1", "wood2", "Pb1", "Fe1" if condition.startswith("lose") else "Pb2"]),
        "chest allocation",
    )
    require(kinds.count("lift") == 16 + int(meta["completed"]), "transfer count")
    if meta["completed"]:
        bars = next(e for e in log if e["event"] == "anvil")["inputs"]
        require(len(set(bars)) == 5, "duplicate anvil bar")
        require(set(log[-1]["on_output"]) == {"chest", "anvil"}, "delivery")
    if condition == "shortcut":
        require([e for e in log if e["event"] == "staged"][-1]["distinct"] == 4, "shortcut")
    require(meta["source_score"] == 4 + int(meta["completed"]), "craft count")
    require(meta["benchmark_score"] == 20 * meta["source_score"], "final score")
    require(kinds.count("fault") == kinds.count("lost_grip") == 0, "transport failure")
    # A stock body may disappear at a recipe boundary. Its physical path
    # above the work surface must be continuous between adjacent camera ticks.
    positions = tape.data("xpos", slice(None))
    for name in meta["objects"]:
        p = positions[:, meta["body"].index(name)]
        active = p[:, 2] > 0
        movement = np.linalg.norm(np.diff(p, axis=0), axis=1)
        require(np.all(movement[active[:-1] & active[1:]] < 0.06), name + " discontinuity")
    return kinds.count("lift")


def verify(path, row, model):
    t = Tape(path)
    m = t.meta
    f = t.frames
    require(
        m["robot"] == model and m["plan"] == row["plan"] and str(m["seed"]) == row["seed"],
        "identity",
    )
    require(
        m["start"] == m["events"][0]["layout"] and start_hash(m["start"]) == row["start"],
        "layout",
    )
    events = [
        json.loads(line) for line in (ROOT / row["trace_ref"]).read_text().splitlines() if line
    ]
    require(m["events"] == events, "event log")
    require(m["completed"] == (row["completed"] == "1") and not m["timed_out"], "ending")
    require(events[-1]["t"] == float(row["seconds"]) == m["seconds"], "duration")
    require(events[-1]["score"] == f["score"][-1] == float(row["source_score"]), "game result")
    require(f["benchmark"][-1] == float(row["benchmark_score"]), "benchmark result")
    require(not row["prohibited_action"], "prohibited action")
    end = round(float(row["seconds"]) * 100)
    require(t.ticks.tolist() == [*range(0, end, 5), end], "missing camera frame")
    require(
        np.all(np.diff(f["offset"]) >= 0) and len(f["offset"]) == len(t.ticks) + 1,
        "contact offsets",
    )
    require(f["offset"][-1] == len(f["pair"]) == len(f["contact"]), "contact arrays")
    for key in (
        "qpos",
        "qvel",
        "ctrl",
        "cam_xpos",
        "cam_xmat",
        "xpos",
        "xquat",
        "action",
        "score",
        "benchmark",
        "held",
    ):
        require(len(f[key]) == len(t.ticks), key + " sample count")
    bounds = np.asarray(m["bounds"])
    u = t.data("ctrl", slice(None))
    require(
        (u >= bounds[:, 0] - 1e-6).all() and (u <= bounds[:, 1] + 1e-6).all(), "actuator bound"
    )
    cams = t.data("cam_xmat", slice(None)).reshape(-1, 3, 3)
    require(np.max(abs(cams @ cams.transpose(0, 2, 1) - np.eye(3))) < 5e-6, "camera basis")
    require(len(t.hud) == len(t.ticks), "HUD duration")
    for i, h in enumerate(t.hud):
        require(abs(h["clock"] - t.ticks[i] / 100) < 1e-6, "HUD timing")
        require(
            h["score"] == f["score"][i] and h["benchmark"] == f["benchmark"][i], "HUD score"
        )
    # Cross-check held flags against independently saved contact pairs.
    body = np.asarray(m["geom_body"])
    pads = tuple(map(set, m["pads"]))
    pairs = f["pair"]
    counts = 0
    for i, mask in enumerate(f["held"]):
        if not mask:
            continue
        row_pairs = pairs[f["offset"][i] : f["offset"][i + 1]]
        for bit, name in enumerate(m["objects"]):
            if mask & (1 << bit):
                owner = m["body"].index(name)
                other = set()
                for a, b in row_pairs:
                    if a >= 0 and body[a] == owner:
                        other.add(int(b))
                    if b >= 0 and body[b] == owner:
                        other.add(int(a))
                require(all(other.intersection(pad) for pad in pads), "held without both pads")
                counts += 1
    require(counts > 0, "no loaded transport")
    return {"samples": len(t.ticks), "held": counts, "transfers": actions(t, row["condition"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=ROOT / "recordings")
    parser.add_argument(
        "--all", action="store_true", help="require every row, including challenge resets"
    )
    args = parser.parse_args()
    rows = list(csv.DictReader((ROOT / "results/trials.csv").open()))
    model = json.loads((ROOT / "env/variant.json").read_text())["model"]
    reports = []
    covered = set()
    for r in rows:
        file = args.folder / (r["condition"] + "-" + r["seed"] + ".npz")
        if not file.exists() and not args.all:
            continue
        try:
            reports.append(verify(file, r, model))
            covered.add(r["seed"])
        except Exception as exc:
            raise ValueError(f"{file.name}: {exc}") from exc
    require(covered == {r["seed"] for r in rows}, "not every reset has a recording")
    print(
        json.dumps(
            {
                "model": model,
                "trials": len(reports),
                "seeds": len(covered),
                **{key: sum(report[key] for report in reports) for key in reports[0]},
            }
        )
    )


if __name__ == "__main__":
    main()
