"""One private input at a time, from reset. This is outside the official suite.

The original generator samples four distinct (digit, color) pairs and a
permutation of four directions per printed row. Here we deliberately choose
neighbouring valid inputs with different first answers. Only the initial draw
is supplied. No scoring, contact, message, sensor or agent method is changed.
"""

import argparse
import copy
import csv
import itertools
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
TASK = ROOT / "tasks/bombanana-04-direction-mixed"
REC = TASK / "recordings"
sys.path.insert(0, str(TASK))
from env import rules
from env.fixture import CODES


def answer(layout):
    digit, hue = layout["clues"][0]
    return layout["manual_dir"][str(digit)][hue]


def neighbours(base):
    """Prefer disjoint outputs, no later changes, and few changed pins.

    This is a constructed contrast, so report counts as coverage of paired
    cases. The alternative is chosen before simulation and kept on failure.
    """
    digit, hue = base["clues"][0]
    chart = base["manual_dir"]
    keep = base["clues"][1:]
    old = answer(base)
    viable = []
    for n, color, swap in itertools.product(range(1, 10), rules.COLORS, rules.COLORS):
        if [n, hue] in keep or [digit, color] in keep:
            continue
        targets = (old, chart[str(n)][hue], chart[str(digit)][color], chart[str(digit)][swap])
        if old in targets[1:]:
            continue
        later = int([digit, swap] in keep)
        cost = (
            4 - len(set(targets)),
            later,
            (CODES[n] ^ CODES[digit]).bit_count(),
            abs(n - digit),
            n,
            color,
            swap,
        )
        viable.append((cost, n, color, swap))
    if not viable:
        raise ValueError("No admissible alternative")
    _, n, color, swap = min(viable)
    worlds = {who: copy.deepcopy(base) for who in "ABC"}
    worlds["A"]["clues"][0][0] = n
    worlds["B"]["clues"][0][1] = color
    page = worlds["C"]["manual_dir"][str(digit)]
    page[hue], page[swap] = page[swap], page[hue]
    for who, s in worlds.items():
        changed = {k for k in base if s[k] != base[k]}
        assert changed == ({"manual_dir"} if who == "C" else {"clues"})
        assert s["clues"][1:] == keep and len({tuple(k) for k in s["clues"]}) == 4
        assert all(set(row.values()) == set(rules.DIRECTIONS) for row in s["manual_dir"].values())
        assert answer(s) != old
    return worlds


def generate(seed, layout, path):
    from env.relay import Team
    from env.runtime import End, Run
    from policies.plans import win

    original = rules.setup

    def initial(key, *, manual_seed):
        assert key == seed and manual_seed == 0
        return copy.deepcopy(layout)

    with patch.object(rules, "setup", initial):
        sim = Run("mixed", seed, "win")
    assert rules.setup is original
    try:
        win(Team(sim))
        if not sim.game.over:
            sim.hold(200)
    except End:
        pass
    finally:
        sim.finish(path)


def describe(file, layout):
    from env.relay import decode_track

    with np.load(file, allow_pickle=False) as z:
        m = json.loads(str(z["metadata"]))
        events = json.loads(str(z["events"]))
        track = json.loads(str(z["cuff_tracks"]))
        motors = z["motor_commands"]
        assert layout == m["start"]["layout"]
        first = next(
            (k for k in events if k["event"] == "lookup" and k["module"] == "direction" and k["complete"]),
            None,
        )
        if first is None:
            return (
                dict(
                    observed="", actual="", key="", digit="", lamp="", at=0.0, outcome=events[-1]["event"]
                ),
                motors,
                m,
            )
        words = [k for k in events if k.get("epoch") == first["epoch"]]
        msg = {k["tag"]: k["value"] for k in words if k["event"] == "message"}
        seen = [k for k in words if k["event"] == "seen"]
        visible = [decode_track(track[k["track_id"]]) for k in seen]
        assert visible == [k["motion"] for k in seen]
        pressed = next(
            (
                k
                for k in events
                if k["t"] >= first["t"]
                and k["event"] in ("pad_press", "wrong_direction", "game_timeout", "drift_limit")
            ),
            None,
        )
        return (
            dict(
                observed=visible[0] if visible else "",
                actual=msg.get("move", ""),
                key=pressed.get("input_direction", "") if pressed else "",
                digit=msg.get("code", ""),
                lamp=msg.get("lamp", ""),
                at=pressed["t"] if pressed else 0.0,
                outcome=events[-1]["event"],
            ),
            motors,
            m,
        )


def measure(seed, who, layout, file):
    base = rules.setup(seed)
    old, uref, ref = describe(REC / f"win-{seed}.npz", base)
    new, u, meta = describe(file, layout)
    assert meta["start"]["fixture"] == ref["start"]["fixture"]
    assert meta["robot_motors"] == ref["robot_motors"]
    delta = np.abs(u[: min(len(uref), len(u))] - uref[: min(len(uref), len(u))])
    times = {}
    for role in "ABC":
        ids = [i for i, name in enumerate(meta["robot_motors"]) if name.startswith(role + "_")]
        diff = np.flatnonzero(delta[:, ids].max(axis=1) > 1.0e-8)
        times["first_different_" + role + "_s"] = round(float(diff[0]) / 100, 2) if len(diff) else ""
    ok = int(
        new["key"] == new["actual"] == new["observed"] == answer(layout)
        and new["digit"] == str(layout["clues"][0][0])
        and new["lamp"] == layout["clues"][0][1]
    )
    return dict(
        seed=seed,
        changed=who,
        base_digit=old["digit"],
        base_lamp=old["lamp"],
        base_key=old["key"],
        expected=answer(layout),
        **new,
        **times,
        followed=ok,
        complete=int(new["outcome"] == "cleared"),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--role", choices=list("ABC"), required=True)
    p.add_argument("--seeds", nargs="+", type=int, default=list(range(16)))
    p.add_argument("--again", action="store_true")
    a = p.parse_args()
    table = Path(__file__).resolve().parent / f"observations/paired-{a.role}.csv"
    prev = {}
    if table.exists():
        with table.open() as file:
            prev = {int(r["seed"]): r for r in csv.DictReader(file)}
    for seed in a.seeds:
        if seed in prev and not a.again:
            continue
        layout = neighbours(rules.setup(seed))[a.role]
        with tempfile.TemporaryDirectory(prefix="case-contrast-") as tmp:
            path = (REC if seed == 0 else Path(tmp)) / f"contrast-{a.role}-{seed}.npz"
            generate(seed, layout, path)
            row = measure(seed, a.role, layout, path)
            prev[seed] = row
            print(seed, a.role, row["base_key"], row["key"], row["outcome"], row["followed"], flush=True)
            with table.with_suffix(".tmp").open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=row)
                writer.writeheader()
                writer.writerows(prev[k] for k in sorted(prev))
            table.with_suffix(".tmp").replace(table)


if __name__ == "__main__":
    main()
