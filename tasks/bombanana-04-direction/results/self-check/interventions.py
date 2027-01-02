"""Paired communication controls, kept separate from the official trial table."""

import argparse
import csv
import json
import os
import shutil
import sys
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
TASK = ROOT / "tasks" / "bombanana-04-direction-mixed"
PLANS = (
    "direct",
    "reversed_axes",
    "mirrored_repair",
    "solo",
    "equipped",
    "no_repair",
    "no_point",
    "no_color",
    "no_card",
    "no_gesture",
    "parked",
)


def run(plan, seed):
    from env.rules import setup
    from env.trial import experiment

    with tempfile.TemporaryDirectory(prefix="relay-sensors-") as tmp:
        os.environ["RECORDINGS"] = tmp
        result = experiment(plan, seed, manual_seed=seed)
        if seed == 2 and plan in ("mirrored_repair", "reversed_axes"):
            target = TASK / "recordings"
            target.mkdir(exist_ok=True)
            for npz in Path(tmp).glob("*.npz"):
                shutil.copyfile(npz, target / npz.name)
    events = result["events"]
    counts = Counter(e["event"] for e in events)
    script = setup(seed, manual_seed=seed)
    directions = [script["manual_dir"][str(n)][c] for n, c in script["clues"]]
    facts = dict(
        plan=plan,
        seed=seed,
        completed=int(result["completed"]),
        timeout=int(result["timed_out"]),
        seconds=result["seconds"],
        steps=events[-1]["score"],
        strikes=events[-1]["strikes"],
        ended=events[-1]["event"],
        horizontal=sum(1 for d in directions if d in ("left", "right")),
    )
    for field in (
        "reorient",
        "recheck",
        "returned",
        "unclear",
        "obscured",
        "device_restored",
        "auto_recovery",
        "masked",
        "wrong_color",
        "wrong_direction",
        "pad_press",
        "message",
        "seen",
    ):
        facts[field] = counts[field]
    facts["waves"] = sum(e.get("motion") == "again" and e["event"] == "seen" for e in events)
    facts["confirms"] = sum(e.get("motion") == "yes" and e["event"] == "seen" for e in events)
    if seed == 2 or (plan in ("mirrored_repair", "reversed_axes") and seed == 0):
        path = HERE / "observations" / f"{plan}-{seed}.jsonl"
        path.write_text(
            "".join(json.dumps(e, ensure_ascii=False, separators=(",", ":")) + "\n" for e in events)
        )
    return facts


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--plans", nargs="+", choices=PLANS, default=PLANS)
    cli.add_argument("--seeds", nargs="+", type=int, default=list(range(1, 17)))
    cli.add_argument("--again", action="store_true")
    args = cli.parse_args()
    sys.path.insert(0, str(TASK))
    data = HERE / "interventions"
    data.mkdir(exist_ok=True)
    (HERE / "observations").mkdir(exist_ok=True)
    for plan in args.plans:
        table = data / (plan + ".csv")
        old = {}
        if table.exists():
            with table.open() as f:
                old = {int(k["seed"]): k for k in csv.DictReader(f)}
        for seed in args.seeds:
            if seed in old and not args.again:
                continue
            facts = run(plan, seed)
            old[seed] = facts
            tmp = table.with_suffix(".tmp")
            with tmp.open("w", newline="") as fd:
                out = csv.DictWriter(fd, fieldnames=list(facts))
                out.writeheader()
                out.writerows(old[k] for k in sorted(old))
            tmp.replace(table)
            print(
                plan,
                seed,
                facts["ended"],
                facts["seconds"],
                facts["steps"],
                "reorient",
                facts["reorient"],
                flush=True,
            )


if __name__ == "__main__":
    main()
