"""Matched inventory tests for d6715ee. This is a separate diagnostic.

Keep all five displayed percentages at the same rack positions. Exchange the
foods at two positions BEFORE building the alternate physics scene. The stock
trial's layout hook is restored before the first command and physics step.
The original generator, policies, scores and trial table stay in place.
"""

import argparse
import csv
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys
from unittest.mock import patch

SEEDS = (*range(16), *range(7000, 7016))
POLICIES = ("days", "band", "lowest")


def band(panel):
    return frozenset(i for i, (_, p) in enumerate(panel) if p <= 17 or 26 <= p <= 31)


def by_band(motion, panel):
    from policies.plans import pack

    pack(motion, panel, choice=band(panel))


def label(choice):
    return "+".join(str(i + 1) for i in sorted(choice))


def challenge(seed):
    from env.rules import layout, FRESH_DAYS

    first = layout(seed)
    names = list(first["percent"])
    pct = list(first["percent"].values())
    points = list(first["positions"].values())
    i = next(
        k for k, f in enumerate(names) if FRESH_DAYS[f] == 6 and 26 <= pct[k] <= 30
    )
    j = next(
        k for k, f in enumerate(names) if FRESH_DAYS[f] == 10 and 22 <= pct[k] <= 24
    )
    names[i], names[j] = names[j], names[i]
    return first, dict(
        positions=dict(zip(names, points)), percent=dict(zip(names, pct))
    )


def prove(scene):
    from env.rules import conclude, WATCHDOG, DT

    panel = tuple(scene["percent"].items())
    unique = []
    for pair in combinations(range(5), 2):
        placed = pair + tuple(i for i in range(5) if i not in pair)
        slots = {panel[i][0]: s for s, i in enumerate(placed)}
        results = [
            conclude(scene["percent"], slots, t)[0] for t in (0.0, WATCHDOG - DT)
        ]
        if results[0] != results[1]:
            raise ValueError("time-sensitive choice", panel, pair)
        if results[0] == "preserved":
            unique.append(pair)
    if len(unique) != 1:
        raise ValueError(("non-unique", panel, unique))
    return frozenset(unique[0])


def check(seed):
    a, b = challenge(seed)
    for field in ["positions", "percent"]:
        if list(a[field].values()) != list(b[field].values()):
            raise ValueError(("invalid pairing", seed))
    ua, ub = prove(a), prove(b)
    if len(ua & ub) != 1 or band(tuple(a["percent"].items())) != ua:
        raise ValueError(("invalid controls", seed))
    return a, b


def run(folder, part):
    from env import kit, trial
    from policies import plans

    k, n = map(int, part.split("/"))
    if not 1 <= k <= n:
        raise ValueError("expected K/N")
    folder.mkdir(parents=True, exist_ok=True)
    kit.boot()
    try:
        for index, seed in enumerate(SEEDS):
            if index % n != k - 1:
                continue
            for alt, scene in enumerate(check(seed)):
                for plan, fn in zip(POLICIES, (plans.win, by_band, plans.lose)):
                    path = folder / f"{seed}-{alt}-{plan}.npz"
                    if path.exists():
                        raise FileExistsError(path)
                    if alt:
                        # Only the world constructor reads our alternate layout.
                        with patch.object(trial, "layout", lambda *_: scene):
                            ep = trial.Episode(seed, record=path)
                    else:
                        ep = trial.Episode(seed, record=path)
                    r = ep.play(fn)
                    print(
                        "INVENTORY",
                        seed,
                        alt,
                        plan,
                        r["notes"],
                        r["seconds"],
                        flush=True,
                    )
        print("PANELS_DONE", part, flush=True)
    except BaseException:
        import traceback

        traceback.print_exc()
        raise
    finally:
        kit.stop()


def collect(folder, out):
    import audit
    import numpy as np
    from policies.plans import allocate

    rows = []
    for seed in SEEDS:
        for alt, scene in enumerate(check(seed)):
            panel = tuple(scene["percent"].items())
            correct = prove(scene)
            for name, chosen in zip(
                POLICIES,
                (allocate(panel), band(panel), allocate(panel, by_percent=True)),
            ):
                path = folder / f"{seed}-{alt}-{name}.npz"
                with np.load(path, allow_pickle=False) as z:
                    r = json.loads(str(z["report"]))
                    if json.loads(str(z["disabled"])) or r["start"] != json.loads(
                        json.dumps(scene)
                    ):
                        raise ValueError(("wrong reset", path))
                    for key in z.files:
                        m = z[key]
                        if np.issubdtype(m.dtype, np.number) and not np.all(
                            np.isfinite(m)
                        ):
                            raise ValueError(("non-finite", path, key))
                    stats = audit.inspect(z, r, "win" if r["completed"] else "lose")
                    actuators = hashlib.sha256(str(z["commands"]).encode()).hexdigest()
                stored = {
                    e["item"]: e["slot"] for e in r["events"] if e["event"] == "stored"
                }
                observed = frozenset(
                    i for i, (f, pct) in enumerate(panel) if stored[f] < 2
                )
                if observed != chosen or r["completed"] != (chosen == correct):
                    raise ValueError(("placement mismatch", path))
                rows.append(
                    dict(
                        seed=seed,
                        swapped=alt,
                        plan=name,
                        foods=" ".join(s[0] for s in panel),
                        percentages=" ".join(str(s[1]) for s in panel),
                        required=label(correct),
                        selected=label(observed),
                        completed=int(r["completed"]),
                        end=r["notes"],
                        score=r["benchmark_score"],
                        seconds=r["seconds"],
                        margin_days=round(stats["least_margin_days"], 6),
                        press_N=round(stats["peak_press_N"], 5),
                        commands_sha256=actuators,
                        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                    )
                )
    for alt in (0, 1):
        for plan in POLICIES:
            q = [r for r in rows if r["swapped"] == alt and r["plan"] == plan]
            print(alt, plan, sum(r["completed"] for r in q), "/", len(q))
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("AUDITED", len(rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("check", "run", "collect"))
    p.add_argument("--task", type=Path, required=True)
    p.add_argument("--folder", type=Path, default=Path("panels"))
    p.add_argument("--part", default="1/1")
    p.add_argument("--csv", type=Path)
    a = p.parse_args()
    sys.path.insert(0, str(a.task.resolve()))
    with (a.task / "results/trials.csv").open() as f:
        if {r["code"] for r in csv.DictReader(f)} != {"7b514bc7dc"}:
            raise ValueError("use the published storage task at d6715ee")
    if a.action == "check":
        for seed in SEEDS:
            check(seed)
        print("Unique solutions at both time limits for all", len(SEEDS), "pairs")
    elif a.action == "run":
        run(a.folder, a.part)
    else:
        collect(a.folder, a.csv or a.folder / "panels.csv")
