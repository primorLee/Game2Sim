"""Optional Gen3 crossover. The upstream table keeps the Franka Hand.

Run in an isolated process. Each new episode starts from its own reset.
The alternative configuration shares the original physics, score, rules,
layout function, policies and seeds. See HAND.md for the physical changes.
"""

import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
CARD = json.loads((ROOT / "task.json").read_text())
RULE = CARD["tested_rule"]
TRIALS = ("win", "lose", "lose_rule_off", "shortcut")
PROBE = range(16000, 16012)


class HeldThumb:
    """Negative control. Move both long fingers, leave the thumb at the open setting."""

    def __init__(self, motion):
        self.raw = motion
        self.read = motion.read
        self.move_to = motion.move_to
        self.drive_to = motion.drive_to
        self.wait = motion.wait

    def grip(self, width, force=6.0, duration=0.32):
        from env.hand import targets

        return self.raw.fingers(targets(0.080)[:3] + targets(width)[3:], force, duration)


def play(plan, robot, data, spec="paired"):
    """Change the tool controller at the same public interface as other policies."""
    if spec == "open_thumb":
        robot = HeldThumb(robot)
    return plan(robot, data)


def schedule(suite):
    if suite == "matrix":
        for seed in CARD["seeds"]:
            for cond in TRIALS:
                yield "paired", seed, cond
    else:
        for seed in PROBE:
            for mode in ("paired", "open_thumb"):
                yield mode, seed, "win"


def path(folder, job):
    mode, seed, cond = job
    return Path(folder) / f"{mode}-{cond}-{seed}.npz"


def execute(job, output):
    from env.kit import boot

    boot()
    from env.trial import Episode
    from policies import plans

    mode, seed, cond = job
    off = [RULE] if cond == "lose_rule_off" else []
    plan = getattr(plans, CARD["plans"]["lose" if off else cond])
    episode = Episode(seed, off, record=output)
    return episode.play(lambda robot, data: play(plan, robot, data, mode))


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("dest", type=Path)
    p.add_argument("--suite", choices=["matrix", "probe"], default="matrix")
    p.add_argument("--part", default="1/1")
    p.add_argument("--only", type=int)
    p.add_argument("--collect", type=Path, help="audit all expected outputs and write a CSV")
    p.add_argument("--compare", type=Path, help="verify against a second recording directory")
    args = p.parse_args()
    jobs = list(schedule(args.suite))
    if args.collect:
        if args.part != "1/1" or args.only is not None:
            p.error("collect on the whole suite")
        return collect(args, jobs)
    if args.compare:
        p.error("use --compare with --collect")
    i, n = map(int, args.part.split("/"))
    if not 1 <= i <= n <= len(jobs):
        p.error("expected i/n")
    chosen = [
        job
        for j, job in enumerate(jobs)
        if j % n == i - 1 and (args.only is None or job[1] == args.only)
    ]
    if not chosen:
        p.error("empty selection")
    from env.hand import select_dex3

    select_dex3()
    from env.kit import stop

    args.dest.mkdir(parents=True, exist_ok=True)
    try:
        for job in chosen:
            target = path(args.dest, job)
            if target.exists():
                raise FileExistsError(f"choose a fresh destination: {target}")
            temp = target.with_suffix(".part.npz")
            res = execute(job, temp)
            temp.replace(target)
            print(
                "RECORDED", *job, res["notes"], res["seconds"], res["benchmark_score"], flush=True
            )
        print("FINISHED", len(chosen), flush=True)
    except BaseException:
        import traceback

        traceback.print_exc()
        raise
    finally:
        stop()


def measures(rec, report):
    import numpy as np

    ev = report["events"]
    hits = rec["pad_hits"]
    names = list(rec["food_names"])
    weights = hits[:, 3]
    contact = hits[:, 2].astype(int)
    joints = rec["joints"]
    times = rec["step"] * 0.002
    lifts = [e for e in ev if e["event"] == "lift"]
    triple = 0
    least = 100000
    for event in lifts:
        # Require all three distal links to have nonzero impulse on this same physics tick.
        match = (hits[:, 1] == names.index(event["item"])) & (hits[:, 0] == round(500 * event["t"]))
        forces = np.bincount(contact[match], weights=weights[match], minlength=3) * 500
        least = min(least, min(forces))
        triple += int(min(forces) > 0.01)
        if min(forces[0], sum(forces[1:])) <= 0.01:
            raise ValueError("lift without opposing fingers")
    rail = rec["rail"]
    button = rec["button"]
    fields = dict(
        lifts=len(lifts),
        three_loaded=triple,
        least_finger_N=round(least, 5) if lifts else "",
        stored=sum(e["event"] == "stored" for e in ev),
        slide_mm=round(1000.0 * rail[:, 0].max(), 3),
        stroke_mm=round(1000.0 * button[:, 0].max(), 3),
        sealed=int(any(e["event"] == "sealed" for e in ev)),
    )
    if report["completed"] and (len(lifts) != 5 or not fields["sealed"] or fields["stroke_mm"] < 7):
        raise ValueError("incomplete transport")

    if joints.shape[1] != 14 or not np.isfinite(joints).all():
        raise ValueError("expected seven arm and seven hand coordinates")
    travel = np.abs(np.diff(joints[:, 7:].astype(float), axis=0)).sum()
    ticks = hits[:, 0].astype(int)
    latest = int(round(500 * times[-1]))
    if len(ticks) and (
        ticks.min() < 0
        or ticks.max() > latest + 1
        or not np.isfinite(weights).all()
        or np.min(weights) < 0
    ):
        raise ValueError("bad contact sample")
    load = np.zeros((max(20, latest + 2), 4))
    np.add.at(load, (ticks, contact), weights)
    total = load.sum(0)
    peak = 500 * load[:, :3].max()
    rolling = np.convolve(load.sum(1), np.ones(20) * 25, mode="valid")
    return dict(
        **fields,
        thumb_Ns=round(total[0], 5),
        middle_Ns=round(total[1], 5),
        index_Ns=round(total[2], 5),
        other_Ns=round(total[3], 5),
        peak_finger_N=round(peak, 4),
        peak_40ms_N=round(rolling.max(), 4),
        finger_rad=round(float(travel), 5),
    )


def inspect(filename, job):
    import numpy as np
    import re
    from env.rules import layout

    mode, seed, cond = job
    with np.load(filename, allow_pickle=False) as rec:
        report = json.loads(str(rec["report"]))
        off = json.loads(str(rec["disabled"]))
        start = json.dumps(report["start"], sort_keys=True)
        if start != json.dumps(layout(seed), sort_keys=True):
            raise ValueError("layout mismatch")
        if (
            off != ([RULE] if cond == "lose_rule_off" else [])
            or report["events"][0]["seed"] != seed
        ):
            raise ValueError("wrong rule or seed")
        if report["notes"] == "error":
            raise ValueError("simulator error")
        metrics = measures(rec, report)
    # Follow the short identifier in the repository runner for direct joins.
    key = hashlib.sha256(re.sub(r"-0\.0\b", "0.0", start).encode()).hexdigest()[:10]
    row = dict(
        seed=seed,
        mode=mode,
        condition=cond,
        start=key,
        disabled="".join(off),
        end=report["notes"],
        ok=int(report["completed"]),
        points=report["benchmark_score"],
        source=report["source_score"],
        seconds=report["seconds"],
        **metrics,
    )
    return row


def collect(args, jobs):
    labels = []
    with (ROOT / "results" / "trials.csv").open(newline="") as f:
        standard = {(int(x["seed"]), x["condition"]): x for x in csv.DictReader(f)}
    for job in jobs:
        filename = path(args.dest, job)
        row = inspect(filename, job)
        base = standard.get((job[1], job[2]))
        if args.suite == "matrix":
            if base is None or base["start"] != row["start"]:
                raise ValueError("base and alternate hands saw different layouts")
            row.update(
                gripper_end=base["notes"],
                gripper_s=float(base["seconds"]),
                gripper_points=int(float(base["benchmark_score"])),
            )
        row["sha256"] = digest(filename)
        if args.compare:
            peer = path(args.compare, job)
            if filename.samefile(peer):
                raise ValueError("an independent recording is required")
            row["repeat"] = digest(peer)
            if row["sha256"] != row["repeat"]:
                raise ValueError("different recording for " + str(job))
        labels.append(row)
    args.collect.parent.mkdir(exist_ok=True, parents=True)
    with args.collect.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=labels[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(labels)
    from collections import Counter

    print("AUDITED", len(labels), Counter((r["mode"], r["condition"], r["end"]) for r in labels))


if __name__ == "__main__":
    main()
