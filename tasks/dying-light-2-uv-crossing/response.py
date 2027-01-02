"""Counterfactual motor replay for each gate separately. Never used for scoring."""

import argparse
import csv
import json
from math import ceil
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def paired(path, seed, profile, number):
    # Disable collision on only this boom and its slider. The first gate
    # remains interactive in the counterfactual for the second gate.
    from pxr import UsdPhysics
    from env import course
    from env.trial import Crossing

    with np.load(path, allow_pickle=False) as f:
        ref = {k: f[k] for k in f.files}
    report = json.loads(str(ref["report"]))
    if report["events"][0]["seed"] != seed or report["events"][0]["dt_s"] != 0.002:
        raise ValueError("Incorrect reference")
    gate = f"gate{number}"
    mark = next(
        e
        for e in report["events"]
        if e.get("part") == gate and e["event"] == "hand_contact"
    )
    pressed = next(
        e for e in report["events"] if e.get("part") == gate and e["event"] == "push"
    )
    t0 = mark["t"]
    # PhysX can construct a contact manifold inside the contact offset
    # before the first loaded hand sample. Removing that pair can already
    # change solver order. Require bitwise equality up to that boundary.
    log = ref["contacts"]
    pair = log[np.isin(log[:, 1], (2 * number - 1, 3 + number))]
    if len(pair) == 0:
        raise ValueError("No recorded gate pair")
    onset_tick = int(pair[:, 0].min())
    pre_ms = round(t0 * 1000) - 2 * onset_tick
    if pre_ms < 0:
        raise ValueError("Hand load precedes contact report")
    # Change exactly these two shapes in the last control interval
    # immediately before the first recorded contact manifold.
    world = Crossing(seed, profile=profile)
    world.record = True  # Retain substep reports to verify removal.
    try:
        if world.start != report["start"]:
            raise ValueError("Map mismatch")
        gait = world.gait

        class Fixed:
            def update(self, *args):
                self.a = ref["actions"][world.robot.n // 10 + 1]
                return gait.home + 0.25 * self.a[np.argsort(gait.idx)]

        # Keep the 500 Hz torque loop, gravity compensation and floor contacts.
        # Hold 50 Hz gait outputs fixed so an adaptive speed request cannot
        # be mistaken for the physical effect of the obstacle.
        world.gait = Fixed()
        k = ceil(round(t0 * 50, 6))
        rows = []
        for i in range(k + 26):
            if i == (onset_tick - 1) // 10 + 1:
                for item in (gate + "/panel", f"face{number}/pad"):
                    collider = world.robot.stage.GetPrimAtPath("/World/" + item)
                    UsdPhysics.CollisionAPI(collider).CreateCollisionEnabledAttr(False)
            if i:
                world.step(ref["commands"][i])
            if 10 * i < onset_tick:
                checks = (
                    (world.p, "base"),
                    (world.v, "velocity"),
                    (world.robot.q, "q"),
                    (world.robot.dq, "dq"),
                )
                for a, key in checks:
                    if not np.array_equal(a, ref[key][i]):
                        raise ValueError(f"Prior {key} mismatch at step {i}")
            if i < k - 10:
                continue
            x = float(ref["base"][i, 0])
            vx = float(ref["velocity"][i, 0])
            x_free = float(world.p[0])
            v_free = float(world.v[0])
            rows.append(
                dict(
                    seed=seed,
                    profile=profile,
                    gate=number,
                    time_s=round(0.02 * i, 3),
                    offset_ms=round(20 * i - t0 * 1000),
                    manifold_lead_ms=pre_ms,
                    vx=round(vx, 7),
                    vx_free=round(v_free, 7),
                    dv=round(vx - v_free, 7),
                    dx_mm=round(1000 * (x - x_free), 6),
                    hand_N=round(float(ref["hand_N"][i]), 4),
                    stroke_mm=round(float(ref["stroke_mm"][i, number - 1]), 4),
                    hand_impulse_Ns=pressed["hand_impulse_Ns"],
                    mass_kg=round(course.mass(world.start["wall_m"]), 6),
                )
            )
        if any(
            int(j) in (2 * number - 1, 3 + number) for _, j, *_ in world.contact_log
        ):
            raise ValueError("Removed gate made contact")
        return rows
    finally:
        world.obstacles = None
        world.robot.close()


def run(args):
    from env.kit import boot, stop

    boot()
    try:
        share,total=map(int,args.part.split("/"))
        if not 1<=share<=total:raise ValueError("bad share")
        for profile in args.profiles:
            for seed in list(range(args.start, args.start + args.count))[share-1::total]:
                source = (
                    args.records / f"win-{seed}.npz"
                    if profile == "nominal"
                    else args.extra / f"win-{profile}-{seed}.npz"
                )
                for g in (1, 2):
                    out = args.out / f"{profile}-{seed}-{g}.csv"
                    if out.exists():
                        continue
                    arr = paired(source, seed, profile, g)
                    write(out, arr)
                    print(
                        "MATCH",
                        profile,
                        seed,
                        g,
                        "dv at 100 ms",
                        arr[15]["dv"],
                        "dx at 200 ms",
                        arr[20]["dx_mm"],
                        flush=True,
                    )
    finally:
        stop()


def write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def summarize(folder):
    rows = []
    samples = []
    seen = set()
    for p in sorted(folder.glob("*-*-*.csv")):
        with p.open() as f:
            data = list(csv.DictReader(f))
        if len(data) != 36:
            raise ValueError(f"Incomplete contact window in {p.name}")
        idx = data[10]
        key = tuple(idx[k] for k in ("seed", "profile", "gate"))
        if key in seen or any(
            tuple(row[k] for k in ("seed", "profile", "gate")) != key for row in data
        ):
            raise ValueError(f"Inconsistent or duplicate trial in {p.name}")
        seen.add(key)
        first = int(idx["offset_ms"])
        if not 0 <= first < 20 or any(
            int(r["offset_ms"]) != first + 20 * (i - 10) for i, r in enumerate(data)
        ):
            raise ValueError(f"Invalid timestamps in {p.name}")
        lead = int(idx["manifold_lead_ms"])
        if lead not in range(0, 101, 2) or any(
            int(row["manifold_lead_ms"]) != lead for row in data
        ):
            raise ValueError(f"Bad contact timing in {p.name}")
        if any(
            float(r["dv"]) or float(r["dx_mm"])
            for r in data
            if int(r["offset_ms"]) < -lead
        ):
            raise ValueError(f"Prior motion differs in {p.name}")
        # Keep the original tolerance and every observation. The sensitivity
        # summary excludes flagged windows and prints their identifiers.
        # A mismatch before a manifold still aborts above.
        drift = any(
            abs(float(r["dv"])) > 0.0001 or abs(float(r["dx_mm"])) > 0.01
            for r in data[:10]
        )
        if drift:
            print("FLAG pre-load drift", p.name)
        samples.extend(data)
        pick = {
            k: idx[k] for k in ("seed", "profile", "gate", "hand_impulse_Ns", "mass_kg")
        }
        after = data[12:17]

        def mean(k):
            return round(float(np.mean([float(r[k]) for r in after])), 6)

        rows.append(
            dict(
                **pick,
                collision_s=round(
                    float(idx["time_s"]) - float(idx["offset_ms"]) * 0.001, 3
                ),
                manifold_lead_ms=lead,
                pre_load_flag=int(drift),
                pre_load_max_dv=max(abs(float(r["dv"])) for r in data[:10]),
                pre_load_max_dx_mm=max(abs(float(r["dx_mm"])) for r in data[:10]),
                mean_vx=mean("vx"),
                mean_vx_free=mean("vx_free"),
                mean_dv=mean("dv"),
                dx_200_ms=data[20]["dx_mm"],
                dx_500_ms=data[35]["dx_mm"],
            )
        )
    if not rows:
        raise ValueError("No contact windows")
    write(folder / "summary.csv", rows)
    write(folder / "samples.csv", samples)
    for profile in sorted({r["profile"] for r in rows}):
        batch = [r for r in rows if r["profile"] == profile]
        clean = [r for r in batch if not r["pre_load_flag"]]
        print(profile, "clean", len(clean), "median dv", np.median([r["mean_dv"] for r in clean]) if clean else None)
        print(
            profile,
            len(batch),
            "negative",
            sum(r["mean_dv"] < 0 for r in batch),
            "median dv",
            np.median([r["mean_dv"] for r in batch]),
            "median dx mm",
            np.median([float(r["dx_200_ms"]) for r in batch]),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--records", type=Path, default=ROOT / "results/states")
    p.add_argument("--extra", type=Path, default=ROOT / "recordings/extra")
    p.add_argument(
        "--profiles",
        nargs="+",
        default=["nominal"],
        choices=["light", "nominal", "heavy"],
    )
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--start", type=int, default=12000)
    p.add_argument("--part",default="1/1")
    p.add_argument("--count", type=int, default=1)
    p.add_argument("--summarize", action="store_true")
    a = p.parse_args()
    if a.summarize:
        summarize(a.out)
    else:
        run(a)
