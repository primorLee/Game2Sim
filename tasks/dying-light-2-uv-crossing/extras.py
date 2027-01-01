"""Additional physical trials, always outside results/trials.csv."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from audit import load  # noqa: E402


def schedule():
    # Each request consists of a group, seed, plan, omitted rule, reflection,
    # boom profile and substep duration. Never select or replace seeds by outcome.
    for i in range(400, 464):
        yield "holdout", i, "win", "", False, "nominal", 0.002
    # A separate post-freeze challenge, both UV signs on the same 64 new maps.
    for i in range(4096, 4160):
        yield "paired_map", i, "win", "", False, "nominal", 0.002
        yield "paired_reflection", i, "win", "", True, "nominal", 0.002
    for i in range(16):
        yield "mirror", i, "win", "", True, "nominal", 0.002
        yield "skip_allowed", i, "shortcut", "second_plate", False, "nominal", 0.002
        for action in ("sprint", "bump"):
            yield action, i, action, "", False, "nominal", 0.002
        for mass in ("light", "heavy"):
            yield mass, i, "win", "", False, mass, 0.002
        for kind, plan, off in (
            ("win", "win", ""),
            ("lose", "lose", ""),
            ("off", "lose", "dark_decay"),
            ("shortcut", "shortcut", ""),
        ):
            yield "fine_" + kind, i, plan, off, False, "nominal", 0.001


def filename(i, plan, off, mirror, profile, dt):
    suffix = ("-" + off if off else "") + ("-mirror" if mirror else "")
    if profile != "nominal":
        suffix += "-" + profile
    if dt == 0.001:
        suffix += "-fine"
    return f"{plan}{suffix}-{i}.npz"


def simulate(folder):
    from env.trial import run
    from env.kit import stop

    try:
        for name, *spec in schedule():
            dest = folder / filename(*spec)
            if dest.exists():
                raise FileExistsError("Choose an empty output folder")
            seed, plan, off, mirror, profile, dt = spec
            r = run(
                plan,
                seed,
                [off] if off else [],
                record=dest,
                mirror=mirror,
                profile=profile,
                dt=dt,
            )
            print(name, seed, r["notes"], flush=True)
    finally:
        stop()


def collect(folder, out):
    rows = []
    from env.rules import layout

    for name, *spec in schedule():
        seed, plan, off, mirror, profile, dt = spec
        path = folder / filename(*spec)
        d, r = load(path)
        event = r["events"][0]
        if (
            event["seed"] != seed
            or event["mirror"] != mirror
            or event["dt_s"] != dt
            or json.loads(str(d["off"])) != ([off] if off else [])
            or r["start"] != layout(seed, mirror, profile)
        ):
            raise ValueError("wrong settings " + str(path))
        pushes = [e for e in r["events"] if e["event"] == "push"]
        press = sum(e["event"] == "press" for e in r["events"])
        rows.append(
            dict(
                group=name,
                seed=seed,
                plan=plan,
                end=r["notes"],
                ok=int(r["completed"]),
                timeout=int(r["timed_out"]),
                seconds=r["seconds"],
                score=r["benchmark_score"],
                foot_plates=press,
                pad2_s=next(
                    (
                        e["t"]
                        for e in r["events"]
                        if e["event"] == "press" and e["part"] == "pad2"
                    ),
                    "",
                ),
                gates=len(pushes),
                reserve_s=r["source_score"],
                wall_mm=round(1000 * r["start"]["wall_m"], 3),
                step_ms=round(dt * 1000),
                peak_stroke_mm=max([e["mm"] for e in pushes], default=0.0),
                hand_Ns=round(sum(e["hand_impulse_Ns"] for e in pushes), 5),
                later_brush_Ns=round(float(d["incidental_Ns"][-1].sum()), 5),
                final_x=round(float(d["base"][-1, 0]), 4),
                minimum_height=round(float(d["base"][:, 2].min()), 4),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            )
        )
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for group in sorted(set(v["group"] for v in rows)):
        block = [v for v in rows if v["group"] == group]
        print(group, sum(v["ok"] for v in block), "/", len(block))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["run", "summarize"])
    parser.add_argument("--folder", type=Path, default=ROOT / "recordings/extra")
    parser.add_argument("--csv", type=Path, default=ROOT / "recordings/robustness.csv")
    args = parser.parse_args()
    if args.mode == "run":
        simulate(args.folder)
    else:
        collect(args.folder, args.csv)
