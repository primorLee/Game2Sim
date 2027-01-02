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
    return dict(inspected=len(files), paired_dynamics=pairs, win_min_median_max=stats, sha256=files)


CASES = {"win": "win", "lose": "lose", "lose_rule_off": "lose-dark_decay", "shortcut": "shortcut"}


def inverse_x(quats, delta):
    vec = quats[:, :3]
    return (
        delta - 2 * quats[:, 3:] * np.cross(vec, delta) + 2 * np.cross(vec, np.cross(vec, delta))
    )[:, 0]


def check_hand(d, r, j):
    name = "gate" + str(j + 1)
    events = [e for e in r["events"] if e.get("part") == name]
    require([e["event"] for e in events] == ["hand_contact", "push"], "hand before gate")
    touch, e = events
    n = round(e["t"] * 500)
    require(n % 10 == 0, "gate clock")
    stop = n // 10
    contacts = d["contacts"]
    gate = 1 + 2 * j
    face = 4 + j
    m = contacts[np.isin(contacts[:, 1], (gate, face)) & (contacts[:, 3] > 0.0005)]
    links = np.array([str(d["names"][int(row[2])]) for row in m])
    ok = np.array(
        [x in ("hand","left_finger","right_finger") for x in links], dtype=bool
    )
    before = m[:, 0] <= n
    illegal = m[before & ~ok, 3].sum(dtype=float) * 0.002
    after = m[~before & ~ok, 3].sum(dtype=float) * 0.002
    require(illegal <= 0.100001, "body opened a gate")
    require(abs(after - d["incidental_Ns"][-1, j]) < 0.00001, "later brush impulse")
    panel = m[(m[:, 1] == face) & ok & before]
    require(len(panel) > 0, "evidence on the moving pressure guard")
    first = int(panel[0, 0])
    require(first == round(touch["t"] * 500) and first <= n, "first touch")
    require(str(d["names"][int(panel[0, 2])]) == touch["link"], "first link")
    steps = np.unique(panel[:, 0]).astype(int)
    hold = max(len(a) for a in np.split(steps, np.flatnonzero(np.diff(steps) > 1) + 1))
    peak = int(panel[:, 3].argmax())
    impulse = float(panel[:, 3].sum(dtype=np.float64) * 0.002)
    travel = float(max(panel[:, 4]))
    require(hold >= 3 and len(steps) == e["contact_steps"] and 2 * hold == e["held_ms"], "duration")
    require(impulse >= 0.5 and abs(impulse - e["hand_impulse_Ns"]) < 0.00006, "hand impulse")
    require(2.0 <= travel <= 26.5 and abs(travel - e["mm"]) < 0.0006, "slider stroke")
    require(abs(panel[peak, 3] - e["peak_N"]) < 0.001, "peak hand force")
    require(str(d["names"][int(panel[peak, 2])]) == e["link"], "loaded link")
    last = (first - 1) // 10
    begin = max(0, last - 25)
    end = min(stop, (first + 120) // 10)
    reach = d["reach_m"]
    advance = float(reach[last + 1 : end + 1].max() - reach[begin : last + 1].min())
    require(advance >= 0.06 and abs(advance - e["hand_advance_m"]) < 0.00006, "wrist extension")
    boom = d["fixtures"][stop, gate]
    angle = np.degrees(2 * np.arctan2(abs(float(boom[5])), abs(float(boom[6]))))
    require(angle > 25 and abs(angle - e["deg"]) < 0.006, "angle from fixture pose")
    frames = d["fixtures"][last + 1 :, gate]
    pad = d["fixtures"][last + 1 :, face]
    measured = 1000 * (0.060 + inverse_x(frames[:, 3:], pad[:, :3] - frames[:, :3]))
    require(
        np.allclose(measured, d["stroke_mm"][last + 1 :, j], atol=0.004),
        "independent slide position",
    )
    return impulse, travel, advance, illegal, after


def inspect(d, r, case):
    q = d["q"]
    t = d["t"]
    p = d["base"]
    start = r["start"]
    frame = d["link_index"]
    idx = list(range(0, len(t), 2))
    if idx[-1] != len(t) - 1:
        idx.append(len(t) - 1)
    require(np.array_equal(frame, idx), "link timetable")
    require(q.shape == (len(t), 9) and d["links"].shape == (len(frame), 16, 7), "Panda topology")
    require(d["fixtures"].shape == (len(t), 6, 7), "moving bodies")
    require(np.allclose(t, np.arange(len(t)) * 0.02, atol=2e-6), "sample rate")
    require(abs(t[-1] - r["seconds"]) < 1e-4, "duration")
    cmd=d["commands"]
    require(cmd.shape==(len(t),11) and np.all(np.abs(cmd[:,2]) <=1.0001),"velocity request")
    require(np.all(np.linalg.norm(cmd[:,:2],axis=1)<=1.21001),"speed cap")
    require(np.max(np.abs(d["actions"]))<=11.5001 and d["actions"].shape==(len(t),4),"wheel torques")
    require(np.max(np.abs(d["requested_speed"]))<=17.001,"wheel target")
    require(d["rotor"].shape==(len(t),4) and d["hub_velocity"].shape==(len(t),4,6),"roller measurements")
    links = list(d["names"])
    require(
        np.allclose(d["links"][:, links.index("chassis")], p[frame], atol=1e-5), "root frame"
    )
    w = d["links"][:, links.index("hand"), :3]
    distance = inverse_x(p[frame, 3:], w - p[frame, :3])
    require(np.allclose(distance, d["reach_m"][frame], atol=1.0e-6), "wrist position")
    require(np.min(p[:, 2]) >= 0.035 and np.max(np.sum(p[:, 3:5] ** 2, axis=1)) <= 0.20, "balance")
    require(start["version"] == 2 and start["wall_m"] == 0.0012, "generator and boom")
    require(r["events"][0]["dt_s"] == 0.002, "scored step")
    require(json.loads(str(d["off"])) == (["dark_decay"] if case == "lose_rule_off" else []), "off")
    x, y = start["uv"]
    zone = np.hypot(p[:, 0].astype(float) - x, p[:, 1].astype(float) - y) <= start["radius"]
    reserve, health = 13.4, 1.0
    for i in range(1, len(t)):
        if zone[i]:
            reserve = min(13.4, reserve + 0.14)
        elif case != "lose_rule_off":
            spent = max(0.0, 0.02 - reserve)
            health = max(0.0, health - spent)
            reserve = max(0.0, reserve - 0.02)
        require(
            abs(reserve - float(d["immunity"][i])) < 2e-5
            and abs(health - float(d["health"][i])) < 2e-5,
            "reserve integration",
        )
    require(abs(r["source_score"] - reserve) < 0.00051, "HUD reserve")
    require(d["benchmark_score"][-1]==r["benchmark_score"],"recorded score")
    touched = set()
    pushes = []
    feet = {"wheel"+str(i) for i in range(4)}
    signals = d["contacts"]
    require(signals.shape[1] == 5 and np.all(np.diff(signals[:, 0]) >= 0), "contact time order")
    require(np.all((signals[:, 0] > 0) & (signals[:, 0] <= 10 * (len(t) - 1))), "contact range")
    for e in r["events"]:
        if e["event"] not in ("press", "push"):
            continue
        key = e["part"]
        require(key not in touched, "duplicate credit")
        touched.add(key)
        j = int(key[-1]) - 1
        n = round(500 * e["t"])
        if e["event"] == "push":
            pushes.append(check_hand(d, r, j))
            continue
        logs = signals[(signals[:, 1] == 2 * j) & (signals[:, 0] <= n) & (signals[:, 3] > 0.0005)]
        require(len(logs) > 0, "contact before movement")
        active = logs[logs[:, 0] == n]
        dominant = active[active[:, 3].argmax()]
        require(str(d["names"][int(dominant[2])]) == e["link"] and e["link"] in feet, "wheel link")
        require(e["mm"] > 1.2 and min(abs(active[:, 4] - e["mm"])) < 0.0006, "tread stroke")
        streak = np.unique(logs[:, 0])
        streak = np.split(streak, np.flatnonzero(np.diff(streak) > 1) + 1)[-1]
        require(len(streak) >= 3 and len(streak) == e["contact_steps"], "held foot contact")
        load = np.asarray([logs[logs[:, 0] == step, 3].sum(dtype=np.float64) for step in streak])
        require(load.max() > 25.0 and abs(load.max() - e["peak_N"]) < 0.002, "foot load")
        impulse = load.sum() * 0.002
        require(impulse >= 0.05 and abs(impulse - e["impulse_Ns"]) < 0.00002, "foot impulse")
    if case == "lose":
        require(not zone.any() and health < 0.0001 and r["timed_out"], "unlit depletion")
    else:
        require(np.all(p[-12:, 0] >= 12.7) and np.max(abs(p[-12:, 1])) < 0.70, "landing")
        require(np.max(np.linalg.norm(d["velocity"][-12:, :2], axis=1)) < 0.16, "braking")
        require(np.min(d["feet"][-12:].sum(axis=1)) > 120.0, "support at rest")
    won = health > 0 and len(touched) == 4 and t[-1] < 46.0 and p[-1, 0] >= 12.7
    require(bool(won) == r["completed"], "finish")
    require((100 if won else 20 * len(touched)) == r["benchmark_score"], "score")
    if case == "shortcut":
        require(touched == {"pad1", "gate1", "gate2"}, "unexpected shortcut")
    return dict(
        seconds=r["seconds"],
        minimum_axle_m=min(p[:, 2]),
        travel_m=np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1).sum(),
        uv_s=int(zone.sum()) * 0.02,
        ending_reserve_s=r["source_score"],
        min_hand_impulse_Ns=min(e[0] for e in pushes),
        min_guard_mm=min(e[1] for e in pushes),
        min_wrist_advance_mm=1000 * min(e[2] for e in pushes),
        body_impulse_Ns=sum(e[3] + e[4] for e in pushes),
        max_gate_contact_N=max(e["peak_N"] for e in r["events"] if e["event"] == "push"),
        mean_floor_load_N=d["feet"].sum(axis=1).mean(),
        max_lateral_m=max(abs(p[:, 1])),
    )


def compare(losing, control):
    for k in "t base velocity q dq actions fixtures feet commands contacts hand_N reach_m stroke_mm incidental_Ns rotor spin requested_speed hub_velocity".split():
        a = losing[k]
        require(np.array_equal(a, control[k][: len(a)]), "counterfactual mismatch in " + k)
    # The last, off-cadence frame may exist only in the shorter recording.
    idx, ia, ib = np.intersect1d(losing["link_index"], control["link_index"], return_indices=True)
    require(len(idx) >= len(losing["links"]) - 1, "common link cadence")
    require(np.array_equal(losing["links"][ia], control["links"][ib]), "link pose mismatch")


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
        require(result["win_min_median_max"] == ref["win_min_median_max"], "summary does not match")
    print(
        "Audited",
        result["inspected"],
        "recordings. Paired motion checks",
        result["paired_dynamics"],
    )
    print(json.dumps(result["win_min_median_max"], indent=2))
