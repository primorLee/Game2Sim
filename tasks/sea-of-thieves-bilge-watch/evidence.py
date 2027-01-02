"""Generate the publication evidence from two complete runs and the task table."""

from pathlib import Path
import argparse
import csv
import hashlib
import json
from statistics import median

import numpy as np

from audit import check, compare, require
from playback import read
from sweep import sweep

HERE = Path(__file__).resolve().parent
DEST = HERE / "results"
SEEDS = json.loads((HERE / "task.json").read_text())["seeds"]


def write_table(path, rows):
    with path.open("w", newline="") as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def speed(d, t, start, end):
    take = (d["t"] >= t + start) & (d["t"] < t + end)
    return float(d["velocity"][take, 0].mean()) if take.any() else 0.0


def mechanics(d, r):
    s = r["start"]
    events = r["events"]
    seed = events[0]["seed"]
    times = d["t"]
    xyz = d["base"][:, :3].astype("f8")
    path = np.linalg.norm(np.diff(xyz[:, :2], axis=0), axis=1).sum()
    impulse = d["foot_Ns"].astype("f8")
    mobile = "rotor" in d
    active = impulse[:, : 4 if mobile else 2] > 0.001

    def total(x):
        return round(float(x), 6)

    def step(t):
        return round(t / events[0]["dt_s"])

    by_station = dict(near=0, far=1, pail=2)
    rows = []
    began = 0.0
    first = None
    stroke = None
    for e in events:
        kind = e["event"]
        if kind == "contact":
            first = e
        elif kind in ("tipped", "sealed"):
            stroke = e
        if kind != "released":
            continue
        station = e["station"]
        i = by_station[station]
        require(first and first["station"] == station and stroke, "incomplete service")
        t = first["t"]
        a, b = step(t) - 1, step(e["t"])
        interval = (times >= began) & (times <= e["t"])
        h = d["contacts"]
        J = h[(h[:, 1] == i) & (h[:, 0] > a) & (h[:, 0] <= b)]
        root = xyz[interval]
        rows.append(
            dict(
                seed=seed,
                job=len(rows) + 1,
                station=station,
                contact_s=t,
                credit_s=stroke["t"],
                clear_s=e["t"],
                approach_s=total(t - began),
                after_contact_s=total(e["t"] - t),
                held_ms=stroke.get("held_ms", ""),
                max_stroke=total(e["peak"]),
                signed_at_trigger=total(stroke["loaded"]),
                raw_at_trigger=total(stroke["same_tick"]),
                hand_ms=e["hand_ms"],
                hand_Ns=total(sum(e["impulse_Ns"][:3])),
                body_Ns=e["impulse_Ns"][4],
                peak_tick_hand_Ns=total(J[:, 2:5].sum(axis=1).max()),
                retreat_m=e["back_m"],
                base_distance_m=total(np.linalg.norm(np.diff(root[:, :2], axis=0), axis=1).sum()),
                vx_before_m_s=total(speed(d, t, -0.12, 0)),
                vx_during_m_s=total(speed(d, t, 0.06, 0.18)),
                actors="+".join(e["actors"]),
            )
        )
        began = e["t"]
        first = stroke = None
    names = [e for e in events if e["event"] == "outboard"]
    fixed = [e for e in events if e["event"] == "sealed"]
    feeds = [e for e in events if e["event"] == "feed"]
    refill = [e for e in events if e["event"] == "filled" and e["batch"] > 1]
    body = dict(
        seed=seed,
        path_m=total(path),
        min_z_m=total(xyz[:, 2].min()),
        max_z_m=total(xyz[:, 2].max()),
        single_support_s=total(np.diff(times)[active[1:].sum(axis=1) == 1].sum()),
        support_Ns=total(impulse.sum()),
        latched_both_s=total(max(e["t"] for e in fixed)),
        first_catch_s=names[0]["t"],
        last_catch_s=names[-1]["t"],
        max_reload_s=total(max(x["t"] - y["t"] for x, y in zip(refill, feeds))),
        water_in=total(sum(s["leaks"][by_station[e["station"]]] * e["t"] for e in fixed)),
        water_out=total(sum(e["removed"] for e in names)),
        final_water=events[-1]["water"],
        points=r["benchmark_score"],
        strokes=len(rows),
        seconds=r["seconds"],
    )
    require(
        abs(s["water"] + body["water_in"] - body["water_out"] - body["final_water"]) < 1e-5,
        "net flood",
    )
    if mobile:
        body.update(
            peak_motor_Nm=total(abs(d["motor_Nm"]).max()),
            encoder_turns=total(abs(np.diff(d["rotor"], axis=0)).sum() / 8 / np.pi),
        )
    return body, rows


def pair_rows(files):
    rows = []
    for seed in SEEDS:
        a = files / f"lose-{seed}.npz"
        b = files / f"lose-inflow-{seed}.npz"
        x = compare(a, b)
        d, r = read(b)
        w, u = read(files / f"win-{seed ^ 1}.npz")
        for k in (
            "commands",
            "base",
            "velocity",
            "q",
            "dq",
            "balls",
            "contacts",
            "fixtures",
            "rack",
            "step",
            "sealed",
            "caught",
            "feed",
        ):
            require(np.array_equal(d[k], w[k]), "paired win changed " + k)
        rows.append(
            dict(
                seed=seed,
                matched_seed=seed ^ 1,
                **x,
                paired_steps=len(w["rack"]),
                paired_actions_sha256=hashlib.sha256(d["commands"].tobytes()).hexdigest(),
            )
        )
    return rows


def getfiles(stored):
    with (DEST / "trials.csv").open() as f:
        data = sorted(csv.DictReader(f), key=lambda r: (int(r["seed"]), r["condition"]))
    for item in data:
        tag = "lose-inflow" if item["condition"] == "lose_rule_off" else item["plan"]
        yield item, stored / f"{tag}-{item['seed']}.npz"


def collect(first, second, out):
    checks = {}
    mechanical = []
    work = []
    rows = []
    for item, file in getfiles(first):
        d, r = read(file)
        summary = check(d, r)
        right = second / file.name
        checks[file.name] = dict(
            first=hashlib.sha256(file.read_bytes()).hexdigest(),
            replay=hashlib.sha256(right.read_bytes()).hexdigest(),
        )
        seed = int(item["seed"])
        require(summary["seed"] == seed and item["notes"] == summary["end"], "table / outcome")
        require(
            summary["points"] == int(item["benchmark_score"])
            and summary["seconds"] == float(item["seconds"]),
            "table / score or time",
        )
        require(int(item["completed"]) == int(r["completed"]), "table / completion")
        if item["condition"] == "win":
            body, m = mechanics(d, r)
            mechanical.append(body)
            work += m
        rows.append(
            dict(
                condition=item["condition"],
                **{k: v for k, v in summary.items() if not isinstance(v, list)},
            )
        )
    require(len(checks) == 4 * len(SEEDS), "incomplete run")
    equal = sum(r["first"] == r["replay"] for r in checks.values())
    out.mkdir(parents=True, exist_ok=True)
    report = dict(equal=equal, total=len(checks), files=checks)
    (out / "repeat.json").write_text(json.dumps(report, indent=2) + "\n")
    write_table(out / "audit.csv", rows)
    write_table(out / "actions.csv", work)
    write_table(out / "motion.csv", mechanical)
    write_table(out / "prefix.csv", pair_rows(first))
    (out / "sweep.json").write_text(json.dumps(sweep(first, SEEDS), indent=2) + "\n")
    print("Matching recordings", equal, "of", len(checks))
    for field in ("seconds", "path_m", "water_in", "max_reload_s"):
        values = [r[field] for r in mechanical]
        print(field, min(values), median(values), max(values))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("first", type=Path)
    p.add_argument("second", type=Path)
    p.add_argument("--out", type=Path, default=DEST)
    args = p.parse_args()
    collect(args.first, args.second, args.out)
