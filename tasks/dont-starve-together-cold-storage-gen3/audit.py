"""Offline audit from raw telemetry. No simulator, task code or network imports."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
SEEDS = json.loads((ROOT / "task.json").read_text())["seeds"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    with np.load(path, allow_pickle=False) as z:
        data = {k: z[k] for k in z.files}
    for k, v in data.items():
        if v.dtype.kind in "if":
            require(np.isfinite(v).all(), "non-finite " + k)
    return data, json.loads(str(data["report"]))


def identity(r, row):
    events = r["events"]
    require(events[0]["seed"] == int(row["seed"]), "seed")
    serial = json.dumps(r["start"], sort_keys=True)
    digest = hashlib.sha256(re.sub(r"-0\.0\b", "0.0", serial).encode()).hexdigest()[:10]
    require(digest == row["start"], "start")
    for k in ("completed", "timed_out", "source_score", "benchmark_score", "seconds"):
        require(abs(float(row[k]) - float(r[k])) < 1e-5, k)
    require(r["notes"] == row["notes"] == events[-1]["event"], "ending")
    trace = ROOT / "results/traces" / f"{row['condition']}-{row['seed']}-0.jsonl"
    require([json.loads(l) for l in trace.read_text().splitlines()] == events, "trace")


def span(values):
    v = np.asarray(values, dtype=float)
    return [round(float(np.min(v)), 5), round(float(np.median(v)), 5), round(float(np.max(v)), 5)]


def verify(folder, all_cases):
    with (ROOT / "results/trials.csv").open(encoding="utf-8-sig") as f:
        table = {(r["condition"], int(r["seed"])): r for r in csv.DictReader(f)}
    require(len(table) == 64, "trial count")
    files = {}
    measurements = []
    pairs = 0
    for seed in SEEDS:
        data = {}
        for case, stem in CASES.items():
            if not all_cases and not (
                case == "win"
                or (seed == SEEDS[0] and case in ("lose", "lose_rule_off"))
                or (folder / f"{stem}-{seed}.npz").is_file()
            ):
                continue
            path = folder / f"{stem}-{seed}.npz"
            d, r = load(path)
            identity(r, table[case, seed])
            checks = inspect(d, r, case)
            data[case] = d
            if case == "win":
                measurements.append(checks)
            files[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        if {"lose", "lose_rule_off"} <= set(data):
            compare(data["lose"], data["lose_rule_off"])
            pairs += 1
    stats = {k: span([m[k] for m in measurements]) for k in measurements[0]}
    return dict(
        inspected=len(files), paired_dynamics=pairs, win_min_median_max=stats, sha256=files
    )


CASES = {"win": "win", "lose": "lose", "lose_rule_off": "lose-ice_penalty", "shortcut": "shortcut"}
SLOTS = np.array(
    [(0.368, -0.025), (0.368, 0.090), (0.502, -0.083), (0.502, 0.032), (0.502, 0.147)]
)


def inspect(d, r, case):
    t = d["sample_step"].astype(int)
    sample = d["samples"].astype(float)
    food = tuple(map(str, d["food_names"]))
    require(sample.shape == (len(t), 5, 11), "measurements")
    require(
        d["joints"].shape == (len(d["step"]), 9) and d["links"].shape == (len(d["step"]), 16, 7),
        "arm and carrier topology",
    )
    require(
        len(d["all_q"]) == len(d["step"]) and d["benchmark_score"][-1] == r["benchmark_score"],
        "full record",
    )
    n = len(d["button"])
    require(abs(n * 0.002 - r["seconds"]) < 1e-5 and d["step"][-1] == n, "duration")
    require(np.max(np.diff(d["step"])) <= 25 and set(range(5, n + 1, 5)) <= set(t), "record gaps")
    stroke, force = d["button"].T
    down = (stroke > 0.007) & (force > 0.05)
    indices = np.flatnonzero(down[2:] & down[1:-1] & down[:-2]) + 3
    require(len(indices) > 0, "three consecutive pressed steps")
    press = int(indices[0])
    release = (
        np.flatnonzero((stroke < 0.001) & (force < 0.01) & (np.arange(1, n + 1) >= press + 75)) + 1
    )
    require(len(release) > 0 and release[0] == n, "release criterion")
    events = r["events"]
    rail = d["rail"].astype(float)
    require(rail.shape == (n, 4), "rail samples")
    slide, f0, f1, gap = rail.T
    dy = np.diff(slide, prepend=0.0)
    pull = np.cumsum(dy * (np.minimum(f0, f1) > 0.10))
    opens = np.flatnonzero((slide >= 0.255) & (pull >= 0.16))
    require(len(opens) > 0, "no loaded opening")
    start = int(opens[0])
    push = np.cumsum(-dy * (np.maximum(f0, f1) > 0.05) * (gap < 0.012) * (np.arange(n) > start))
    closes = np.flatnonzero((slide < 0.008) & (push >= 0.16))
    require(len(closes) > 0, "no closed-finger return")
    stop = int(closes[0])
    require(slide[stop:].max() <= 0.014 and slide[-1] <= 0.008, "broken seal")
    require(0 < start < stop < press - 1, "sequence")
    for tag, idx, m in [("opened", start, pull), ("sealed", stop, push)]:
        rec = [e for e in events if e["event"] == tag]
        require(len(rec) == 1 and round(rec[0]["t"] * 500) == idx + 1, tag + " time")
        require(
            abs(rec[0]["mm"] - 1000 * slide[idx]) < 0.002
            and abs(rec[0]["loaded_mm"] - 1000 * m[idx]) < 0.01,
            tag + " stroke",
        )
    require(
        all(
            start + 1 < round(e["t"] * 500) < stop + 1
            for e in events
            if e["event"] in ("lift", "stored")
        ),
        "unprotected transfer",
    )
    require(not any(e["event"] == "displaced" for e in events), "displaced load")
    press_event = next(e for e in events if e["event"] == "press")
    require(round(press_event["t"] * 500) == press and t[-1] == n, "press time")
    require(force.max() < 5.0, "impact exceeds calibration")
    commands = json.loads(str(d["commands"]))
    require(
        set(p["op"] for p in commands) <= {"home", "grip", "move_to", "wait", "drive_to"},
        "private command",
    )
    base = d["links"][:, list(d["link_names"]).index("chassis")]
    n0 = next(i for i, x in enumerate(commands) if x["op"] == "move_to")
    j = np.searchsorted(d["step"] * 0.002, commands[n0]["t"])
    require(abs(base[0, 1] + 0.82) < 0.001 and abs(base[j, 1]) < 0.004, "physical docking")
    # PhysX wraps these revolute coordinates. At 20 Hz the speed bound
    # leaves ample room to unwrap a sample without losing a full turn.
    index = [list(d["dof_names"]).index("drive" + str(i)) for i in range(4)]
    theta = np.unwrap(d["all_q"][:, index].astype(float), axis=0)
    omega = d["all_dq"][:, index].astype(float)
    h = np.diff(d["step"] * 0.002)[:, None]
    integral = (0.5 * (omega[1:] + omega[:-1]) * h).sum(axis=0)
    angle = theta[-1] - theta[0]
    require(np.max(np.abs(np.diff(theta, axis=0))) < 0.4, "wheel sampling")
    require(np.all(angle < -9.0), "four active wheels")
    require(np.max(np.abs(integral - angle)) < 0.12, "angle and measured velocity")
    wheel_error = np.max(np.abs(-angle * 0.0759 - (base[-1, 1] - base[0, 1])))
    require(wheel_error < 0.01, "wheel and chassis displacement")
    # Recover the stored items from measured geometry, forces and velocity.
    # samples includes the exact latch and release even between 100 Hz scans.
    lifted = (sample[:, :, 2] > 0.115) & (sample[:, :, 9:11].min(axis=2) > 0.01)
    held = sample[:, :, 9:11].sum(axis=2) > 0.001
    pos = sample[:, :, :3]
    distance = np.linalg.norm(pos[:, :, None, :2] - SLOTS[None, None, :, :], axis=3)
    nearest = np.argmin(distance, axis=2)
    support = np.where(nearest < 2, sample[:, :, 7], sample[:, :, 8])
    stable = (
        (distance.min(axis=2) <= 0.022)
        & (abs(pos[:, :, 2] - 0.062) <= 0.005)
        & (sample[:, :, 3] > 0.985)
        & (sample[:, :, 4] < 0.012)
        & (sample[:, :, 5] < 0.18)
        & (support > 0.02)
        & ~held
        & np.maximum.accumulate(lifted, axis=0)
    )

    def slots_at(step):
        j = int(np.searchsorted(t, step))
        i = int(np.searchsorted(t, step - 50, side="right")) - 1
        require(i >= 0 and t[j] == step, "sample at edge")
        valid = stable[i : j + 1].all(axis=0) & (nearest[i : j + 1] == nearest[j]).all(axis=0)
        return {item: int(nearest[j, k]) if valid[k] else None for k, item in enumerate(food)}

    slots = slots_at(n)
    require(slots_at(press) == slots, "movement across departure")
    stored = {e["item"]: e["slot"] for e in events if e["event"] == "stored"}
    require({k: v for k, v in slots.items() if v is not None} == stored, "dwell evidence")
    require(len(set(stored.values())) == len(stored), "stacking")
    require(len(stored) == (4 if case == "shortcut" else 5), "load count")
    gains = []
    for k, name in enumerate(food):
        if name not in stored:
            continue
        first = np.flatnonzero(lifted[:, k])[0]
        gains.append(float(sample[first, k, 9:11].min()))
        e = next(e for e in events if e["event"] == "lift" and e["item"] == name)
        require(round(e["t"] * 500) == t[first], "lift time")
    margins = {}
    if len(stored) == 5:
        for name, slot in slots.items():
            start_secs = (
                (4800 if name in ("carrot", "pumpkin") else 2880)
                * r["start"]["percent"][name]
                / 100
            )
            factor = 4 if slot < 2 or case == "lose_rule_off" else 2
            remaining = start_secs - r["seconds"] - (1920 - r["seconds"]) / factor
            margins[name] = remaining / 480
        e = next(e for e in events if e["event"] == "day_four")
        # Converting seconds and subtracting days can round opposite ways at
        # a half unit in the seventh decimal place. Check unrounded SI amounts.
        require(e["slots"] == slots and set(e["margin_days"]) == set(margins), "slot names")
        require(
            all(abs(e["margin_days"][f] - v) < 5.0001e-8 for f, v in margins.items()),
            "remaining days",
        )
    count = sum(x > 0 for x in margins.values())
    require(r["source_score"] == count and r["benchmark_score"] == count * 20, "score")
    require((count == 5) == r["completed"], "completion")
    return dict(
        odometry_residual_mm=1000 * float(wheel_error),
        dock_error_mm=abs(float(base[j, 1])) * 1000,
        seconds=r["seconds"],
        button_peak_mm=1000.0 * float(stroke.max()),
        open_mm=slide.max() * 1000.0,
        seal_mm=slide[-1] * 1000.0,
        loaded_pull_mm=pull[start] * 1000.0,
        loaded_push_mm=push[stop] * 1000.0,
        rail_peak_per_pad_N=float(rail[:, 1:3].max()),
        peak_press_N=float(force.max()),
        rest_mm=1000.0 * float(stroke[-1]),
        max_error_mm=max(e["error_mm"] for e in events if e["event"] == "stored"),
        weakest_lift_N=min(gains),
        least_margin_days=min(margins.values(), default=0.0),
    )


def compare(losing, control):
    for k in "step joints velocity target links food motion touch support stroke action samples sample_step rail button commands all_q all_dq effort drive_vel credited".split():
        require(np.array_equal(losing[k], control[k]), "counterfactual mismatch in " + k)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder", type=Path, default=ROOT / "results/states")
    parser.add_argument(
        "--all",
        action="store_true",
        help="Require all 64 original states and compare physical trajectories",
    )
    parser.add_argument("--write", type=Path, help="Write a fresh audit manifest")
    args = parser.parse_args()
    result = verify(args.folder, args.all)
    if args.write:
        args.write.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    else:
        ref = json.loads((ROOT / "results/audit.json").read_text())
        for name, h in result["sha256"].items():
            require(ref["sha256"].get(name) == h, "unexpected bytes in " + name)
        require(
            result["win_min_median_max"] == ref["win_min_median_max"], "summary does not match"
        )
    print(
        "Audited",
        result["inspected"],
        "recordings. Paired motion checks",
        result["paired_dynamics"],
    )
    print(json.dumps(result["win_min_median_max"], indent=2))
