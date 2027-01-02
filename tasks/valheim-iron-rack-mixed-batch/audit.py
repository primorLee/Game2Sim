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


def thermal_trace(tape, condition):
    """Recompute every displayed exposure from sampled contacts and 100 Hz events."""
    from env.layout import PORTIONS
    from env.rules import RECIPES

    f = tape.frames
    length = len(tape.ticks)
    contacts = f["pair"]
    flex = f["flex"][:, :2]
    indices = np.repeat(np.arange(length), np.diff(f["offset"]))
    grades = np.zeros((length, len(PORTIONS)), dtype=np.int64)
    grills = np.array([tape.meta["geom"].index("grill" + str(j)) for j in range(5)])
    for side in (0, 1):
        face = flex[:, side]
        other = contacts[:, 1 - side]
        keep = (face >= 0) & np.isin(other, grills)
        np.bitwise_or.at(
            grades, (indices[keep], face[keep]), 1 << np.searchsorted(grills, other[keep])
        )
    require(grills.tolist() == sorted(grills.tolist()), "grate order")
    for column, name in enumerate(PORTIONS):
        active = np.zeros(length, dtype=np.int32)
        for e in tape.meta["events"]:
            if e.get("item") != name:
                continue
            pos = np.searchsorted(tape.ticks, round(e["t"] * 100))
            if e["event"] == "on_heat":
                active[pos:] = 1 + e["bay"]
            elif e["event"] == "off_heat":
                active[pos:] = 0
        measured = np.array([h["bays"].get(name, -1) + 1 for h in tape.hud])
        require(np.array_equal(active, measured), "heat event disagrees with HUD")
        hot = active > 0
        require(
            np.array_equal(grades[hot, column], 1 << (active[hot] - 1)), "missing grate contact"
        )
        cook, burn = RECIPES[name[0]]
        # Delta from every opening to its paired closing, end-exclusive.
        count = np.zeros(length, dtype=int)
        start = None
        for e in tape.meta["events"]:
            if e.get("item") != name:
                continue
            tick = round(e["t"] * 100)
            if e["event"] == "on_heat":
                require(start is None, "duplicate heat start")
                start = tick
            elif e["event"] == "off_heat":
                require(start is not None and start < tick, "invalid heat segment")
                count += np.clip(tape.ticks - start + 1, 0, tick - start)
                start = None
        require(start is None, "cut still on the grill")
        if condition != "lose_rule_off":
            count = np.minimum(burn, count)
        require(
            np.array_equal(np.rint(100 * np.array([h["heat"][name] for h in tape.hud])), count),
            "exposure",
        )
        phase = np.where(count >= cook, "cooked", "raw").astype("<U6")
        if condition != "lose_rule_off":
            phase[count >= burn] = "coal"
        require(np.array_equal(phase, [h["state"][name] for h in tape.hud]), "cooking state")
        require(int(count[-1]) == tape.meta["events"][-1]["exposure"][name], "final heat")
    # Rebuild the displayed scores from the current, unique serving set.
    for h in tape.hud:
        plate = {n for n in h["plated"] if h["state"][n] == "cooked"}
        require(sorted(plate) == h["delivered"] and len(plate) == h["score"], "edible yield")
        require(h["benchmark"] == 20 * len(plate), "delivery points")


def actions(tape, condition):
    from env.layout import PORTIONS

    meta = tape.meta
    log = meta["events"]
    kinds = [e["event"] for e in log]
    for name in ("pull", "push", "press", "lit"):
        require(kinds.count(name) == 1, f"{name} count")
    require(
        kinds.index("pull") < kinds.index("push") < kinds.index("press") < kinds.index("lit"),
        "startup order",
    )
    for e in log:
        if e["event"] == "push":
            require(e["travel"] >= 0.093 and e["samples"] >= 5, "unmeasured push")
        if e["event"] in ("press", "pull"):
            require(e["stroke"] >= {"press": 0.016, "pull": 0.10}[e["event"]], "short stroke")
    result, score = {
        "win": ("complete", 5),
        "lose": ("coal", 4),
        "lose_rule_off": ("complete", 5),
        "shortcut": ("shortcut", 0),
    }[condition]
    require(
        (meta["notes"], meta["source_score"], meta["benchmark_score"])
        == (result, score, 20 * score),
        "ending or points",
    )
    require(meta["off"] == (["burn"] if condition == "lose_rule_off" else []), "rule mismatch")
    require(kinds.count("lift") == (6 if condition == "shortcut" else 11), "transfer count")
    require(kinds.count("cooked") == (0 if condition == "shortcut" else 5), "cook count")
    require(
        [e["item"] for e in log if e["event"] == "burn"]
        == (["B1"] if condition == "lose" else []),
        "coal",
    )
    require(sorted(log[-1]["on_tray"]) == sorted(PORTIONS), "platter")
    require(kinds.count("fault") == kinds.count("lost_grip") == 0, "transport failure")
    positions = tape.data("xpos", slice(None))[:, meta["body"].index("wood")]
    require(
        np.max(np.linalg.norm(np.diff(positions, axis=0), axis=1)) < 0.06, "log discontinuity"
    )
    v = tape.data("vertices", slice(None)).reshape(-1, 5, 27, 3)
    require(np.isfinite(v).all() and v[:, :, :, 2].min() > 0.7, "flex position")
    require(np.linalg.norm(np.diff(v, axis=0), axis=-1).max() < 0.06, "flex discontinuity")
    # Width from opposing face centres. Physical skin radius added twice.
    from env.cuts import RADIUS, SIZES

    widths = np.linalg.norm(v[:, :, 22] - v[:, :, 4], axis=-1) + 2 * RADIUS
    for k, n in enumerate(PORTIONS):
        if condition != "shortcut":
            held = (tape.frames["held"] & (2 << k)) != 0
            require(
                held.any() and widths[held, k].min() < 0.98 * SIZES[n[0]][0],
                "no flex under grip",
            )
    thermal_trace(tape, condition)
    return kinds.count("lift")


def grasp_samples(t):
    """Decode flex contacts separately from rigid body contacts. Test both sides."""
    m = t.meta
    f = t.frames
    n = len(t.ticks)
    counts = np.diff(f["offset"])
    ix = np.repeat(np.arange(n), counts)
    require(len(ix) == len(f["flex"]) and f["flex"].shape[1] == 6, "flex contact count")
    pads = m["pads"]
    fingers = [np.isin(f["pair"], side) for side in pads]
    contacts = f["flex"][:, :2]
    log = m["geom"].index("wood")
    acquired = np.zeros(n, dtype=np.int32)
    for k, name in enumerate(m["objects"]):
        own = f["pair"] == log if k == 0 else contacts == k - 1
        result = np.zeros((2, n), dtype=bool)
        for side in (0, 1):
            touching = (fingers[side] & own[:, ::-1]).any(axis=1)
            result[side, ix[touching]] = True
        confirmed = result.all(axis=0)
        held = (f["held"] & (1 << k)) != 0
        require(np.all(~held | confirmed), "both pads required for " + name)
        require(held.any(), "never carried " + name)
        acquired += held
    require(acquired.max() == 1, "two objects at once")
    return int(acquired.sum())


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
    counts = grasp_samples(t)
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
