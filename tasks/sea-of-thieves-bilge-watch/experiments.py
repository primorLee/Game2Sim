"""Reproduce the commissioning, route alternatives and robustness runs."""

from argparse import ArgumentParser
from pathlib import Path
import csv
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
SEEDS = json.loads((ROOT / "task.json").read_text())["seeds"]


def schedule(suite):
    if suite == "build":
        # No 64 second cutoff in these reference and rejected-order probes.
        for i in range(16000, 16016):
            yield "calibration", i, "win", "", 0.002, "standard", 90
            yield "rejected", i, "lose", "", 0.002, "standard", 90
            yield "same_path", i, "lose", "inflow", 0.002, "standard", 90
            yield "backtrack", i, "backtrack", "", 0.002, "standard", 64
    elif suite == "bench":
        for i in range(15100, 15108):
            for p in ("board", "bail", "short_board", "short_bail", "idle"):
                yield (
                    p,
                    i,
                    p,
                    ("inflow" if p in ("bail", "short_bail") else ""),
                    0.002,
                    "standard",
                    64,
                )
            yield "spill", i, "bail", "inflow", 0.002, "miss_bin", 64
    elif suite == "alternatives":
        for i in SEEDS:
            for p in ("backtrack", "detour", "save_trip", "first_far"):
                yield p, i, p, "", 0.002, "standard", 64
            yield "one_patch", i, "shortcut", "both_patches", 0.002, "standard", 64
    elif suite == "boundary":
        # After the route follow-up, compare both assignments of the one pair
        # on which the two mobile arms disagreed. Keep all other settings fixed.
        for i in (41110, 41111):
            for name, dt in (("baseline", 0.002), ("refined", 0.001)):
                yield name, i, "backtrack", "", dt, "standard", 64
    elif suite == "dynamics":
        for i in SEEDS:
            for p in ("light", "heavy"):
                yield p, i, "win", "", 0.002, p, 64
            for p in ("win", "lose"):
                yield "fine_" + p, i, p, "", 0.001, "standard", 64
    elif suite == "guard":
        for i in range(16000, 16016):
            yield "chart_only", i, "chart_only", "", 0.002, "standard", 64
            if i < 16004:
                yield "dry", i, "dry", "inflow", 0.002, "standard", 64
                yield "late", i, "long_cut", "", 0.002, "standard", 90
            if i < 16008:
                yield "detour", i, "detour", "", 0.002, "standard", 64
    elif suite == "portability":
        yield "chart_only", 16000, "chart_only", "", 0.002, "standard", 64
        for i in SEEDS:
            for name, plan, off in (
                ("win", "win", ""),
                ("lose", "lose", ""),
                ("lose_rule_off", "lose", "inflow"),
                ("shortcut", "shortcut", ""),
            ):
                yield name, i, plan, off, 0.002, "standard", 64
    elif suite == "routes":
        # Fully crossed comparison on the reserve panel, including both
        # inlet assignments of every layout. Never select seeds by outcome.
        for i in range(41000, 41120):
            for p in ("backtrack", "detour"):
                yield p, i, p, "", 0.002, "standard", 64
    elif suite == "reserve":
        for i in range(41000, 41120):
            yield "reserve", i, "win", "", 0.002, "standard", 64
    else:
        raise ValueError(suite)


def summary(job, path):
    import numpy as np

    name, i, p, rule, dt, profile, limit = job
    with np.load(path, allow_pickle=False) as d:
        r = json.loads(str(d["report"]))
        off = json.loads(str(d["off"]))
        z = d["base"][:, 2]
        rack = d["rack"]
        hits = d["contacts"]
        ctrl = d["commands"]
    ev = r["events"]
    start = r["start"]
    if (ev[0]["seed"], ev[0]["dt_s"], start["profile"], off) != (
        i,
        dt,
        profile,
        [rule] if rule else [],
    ):
        raise ValueError(f"wrong run in {path}")

    def at(key, station=None):
        return next(
            (
                e["t"]
                for e in ev
                if e["event"] == key and (not station or e.get("station") == station)
            ),
            "",
        )

    def count(key):
        return sum(e["event"] == key for e in ev)

    retained = sum(len(e["ids"]) for e in ev if e["event"] == "outboard")
    full = sum(e["retained"] == 9 for e in ev if e["event"] == "bail")
    return dict(
        condition=name,
        seed=i,
        plan=p,
        dt_s=dt,
        profile=profile,
        off=rule,
        limit_s=limit,
        near=start["leaks"][0],
        far=start["leaks"][1],
        side_m=start["bay"],
        order="".join(
            ("B" if e["event"] == "bail" else e["station"][0].upper())
            for e in ev
            if e["event"] in ("sealed", "bail")
        ),
        ok=int(r["completed"]),
        end=r["notes"],
        points=r["benchmark_score"],
        seconds=r["seconds"],
        water=ev[-1]["water"],
        near_s=at("sealed", "near"),
        far_s=at("sealed", "far"),
        first_drop_s=at("outboard"),
        tipped=count("tipped"),
        bails=count("bail"),
        full=full,
        retained=retained,
        releases=count("released"),
        peak_mm=round(float(rack[:, :2].max() * 1000), 3),
        peak_deg=round(float(rack[:, 2].max()), 3),
        hand_Ns=round(float(hits[:, 2:5].sum()), 5),
        wrist_Ns=round(float(hits[:, 5].sum()), 5),
        body_Ns=round(float(hits[:, 6].sum()), 5),
        min_base_m=round(float(z.min()), 5),
        actions=hashlib.sha256(ctrl.tobytes()).hexdigest(),
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument(
        "suite",
        choices=(
            "build",
            "bench",
            "alternatives",
            "dynamics",
            "guard",
            "reserve",
            "routes",
            "boundary",
            "portability",
        ),
    )
    p.add_argument("--part", default="1/1")
    p.add_argument(
        "--collect", type=Path, help="verify a completed suite and write the CSV"
    )
    a = p.parse_args()
    jobs = list(schedule(a.suite))
    folder = a.root / a.suite
    folder.mkdir(exist_ok=True, parents=True)

    def target(job):
        return folder / (job[0] + "-" + str(job[1]) + ".npz")

    if a.collect:
        rows = [summary(j, target(j)) for j in jobs]
        with a.collect.open("w", newline="") as f:
            report = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            report.writeheader()
            report.writerows(rows)
        from collections import Counter

        for group in sorted({r["condition"] for r in rows}):
            part = [r for r in rows if r["condition"] == group]
            print(
                group,
                len(part),
                dict(Counter(r["end"] for r in part)),
                "repaired",
                sum(r["near_s"] != "" for r in part),
                "retained",
                sum(r["retained"] for r in part),
            )
        return
    idx, n = map(int, a.part.split("/"))
    if not 1 <= idx <= n:
        p.error("invalid share")
    from env.kit import stop
    from env.trial import run

    try:
        for job in jobs[idx - 1 :: n]:
            name, seed, plan, rule, dt, profile, limit = job
            path = target(job)
            if path.exists():
                summary(job, path)
                continue
            tmp = path.with_suffix(".part.npz")
            report = run(
                plan,
                seed,
                [rule] if rule else [],
                dt=dt,
                record=tmp,
                profile=profile,
                limit=limit,
            )
            tmp.replace(path)
            print(
                "RUN",
                name,
                seed,
                report["notes"],
                report["seconds"],
                report["events"][-1]["water"],
                flush=True,
            )
    finally:
        stop()


if __name__ == "__main__":
    main()
