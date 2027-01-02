"""Audit state archives without Isaac or a GPU. Uses only Python and NumPy."""

from pathlib import Path
import argparse, csv, hashlib, json
import numpy as np
from playback import read
from env.layout import active, layout
from env.rules import Dispatch
from env.detect import FIELDS

ROOT = Path(__file__).resolve().parent


def need(test, why):
    if not test:
        raise ValueError(why)


def streak(a):
    edge = np.flatnonzero(np.diff(np.r_[0, a, 0]))
    return int(max(edge[1::2] - edge[::2], default=0)) * 2


def digest_start(s):
    return hashlib.sha256(json.dumps(s, sort_keys=True).encode()).hexdigest()[:10]


def state_name(row):
    return f"{row['plan']}{'-unequal_lines' if row['condition'] == 'lose_rule_off' else ''}-{row['seed']}.npz"


def scan(d):
    v = d["report"]
    s = v["actual"]
    a = d["ledger"]
    step = d["step"]
    need(
        list(d["fields"]) == list(FIELDS) and a.shape == (step[-1], 12),
        "ledger length or fields",
    )
    need(
        d["dt"] == 0.002
        and step[0] == 0
        and (np.diff(step) > 0).all()
        and (np.diff(step)[:-1] == 25).all(),
        "clock or archive cadence",
    )
    need(
        len(step)
        == len(d["links"])
        == len(d["items"])
        == len(d["points"])
        == len(d["q"]),
        "frame counts",
    )
    need(
        (d["ids"] == [0, 1]).all() and not a[:, -1].any(), "actors or prohibited action"
    )
    for name in (
        "links",
        "items",
        "q",
        "dq",
        "targets",
        "speeds",
        "effort",
        "slide",
        "finger_N",
        "wheel_N",
    ):
        need(np.isfinite(d[name]).all(), name + " finite")
    for name in ("links", "items"):
        need(
            abs(np.linalg.norm(d[name][..., 3:], axis=-1) - 1).max() < 0.00012,
            name + " orientations",
        )
    # Geometry check derived independently of env.detect. Link poses are rounded for export.
    rows = a[step[1:] - 1]
    cart = d["items"][1:, 0].astype(float)
    x, y, z, qx, qy, qz, qw = cart.T
    dy = 0.6 * 2 * (qy * qz + qx * qw)
    ends = np.stack((x, y, z - dy, z + dy), axis=1) * 1000.0
    need(abs(ends - rows[:, :4]).max() < 0.68, "position vs measured millimetres")
    need(
        np.array_equal(
            (d["slide"][1:, 0] > 0.062).astype(int) + 2 * (d["slide"][1:, 1] > 0.062),
            rows[:, 5],
        ),
        "gate travel",
    )
    per_bay = []
    for j in (0, 1):
        bit = 1 << j
        ok = (
            (abs(a[:, 0] - 617) <= 25)
            & (abs(a[:, 1] - s["targets"][j]) <= 25)
            & (np.max(abs(a[:, 2:4] - s["heights"][j]), axis=1) <= 14)
            & (a[:, 4] == 1)
        )
        longest = streak(ok)
        idx = np.flatnonzero(a[:, 5] & bit)
        if len(idx):
            n = int(idx[0])
            need(streak(ok[: n + 1]) >= 600, "door opened without hold")
            need(
                not np.any(
                    rows[: np.searchsorted(step[1:], n + 1), 6] & (7 << (j * 3))
                ),
                "preloaded tray",
            )
        need((longest >= 600) == bool(len(idx)), "hold and door disagree")
        per_bay.append(longest)
    # Derive the two supports and all six consecutive stays from raw bits at the end.
    if v["completed"]:
        end = a[-320:]
        need(
            (
                (end[:, 9] == 3)
                & (end[:, 10] == 1)
                & (abs(end[:, 0] - 617) <= 38)
                & (abs(end[:, 1] - s["targets"][2]) <= 38)
                & (np.max(abs(end[:, 2:4] - 230), axis=1) <= 5)
            ).all(),
            "unsupported or held landing",
        )
        need(not a[:, 8].any() and int(a[:, 2:4].min()) >= 135, "object loss")
        for k in range(6):
            bit = 1 << k
            missing = np.flatnonzero((a[:, 6] & bit) == 0)
            first = 0 if len(missing) == 0 else int(missing[-1]) + 1
            need(
                len(a) - first >= 150 and (a[first : len(a) - 149, 7] & bit).any(),
                "unverified catch",
            )
        gems = d["items"][-1, 3:, :3].astype(float) - cart[-1, :3]
        x, y, z, w = cart[-1, 3:]
        axis = np.array(
            [
                [1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)],
                [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)],
                [2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)],
            ]
        )
        local = gems @ axis.T
        need(
            (np.abs(local[:, :2]) <= [0.0553, 0.3863]).all()
            and (abs(local[:, 2] - 0.044) < 0.0143).all(),
            "final cargo outside tray",
        )
    replay = Dispatch(s, d["off"])
    points = [0]
    for row in a.tolist():
        replay.tick(row)
        points.append(replay.points)
    if replay.state == "running":
        replay.end("stopped")
    need(
        v["events"] == replay.events and v["notes"] == replay.state,
        "events disagree with tick replay",
    )
    need(np.array_equal(np.array(points)[step], d["points"]), "point history")
    need(
        replay.points == v["goals"]
        and abs(v["benchmark_score"] - 100 * replay.points / 7) < 1e-7,
        "summary",
    )
    need(
        v["completed"] == (replay.state == "delivered")
        and abs(v["seconds"] - len(a) * 0.002) < 1e-8,
        "terminal time",
    )
    # Inspect measured supports independently of success.
    travel = np.ptp(d["links"][:, :, list(d["names"]).index("chassis"), 1], axis=0)
    forces = d["wheel_N"][1:].astype(float).sum(axis=2)
    need(forces.min() > 100 and travel.min() > 3.5, "wheel support or driven travel")
    carried = (rows[:, 2:4].min(axis=1) > 270) & (rows[:, 4] > 0)
    force = d["finger_N"][1:][carried].astype(float)
    bilateral = ((force[:, :, 0] > 0.1) & (force[:, :, 1:].sum(axis=2) > 0.1)).all(
        axis=1
    )
    need(
        len(bilateral) > 180 and bilateral.mean() > 0.96,
        "insufficient two-sided contact evidence",
    )
    return dict(
        frames=len(step),
        ticks=len(a),
        max_hold_A_ms=per_bay[0],
        max_hold_B_ms=per_bay[1],
        carry_samples=len(force),
        both_samples=int(bilateral.sum()),
        minimum_base_N=round(float(forces.min()), 2),
        minimum_travel_m=round(float(travel.min()), 4),
        max_projection_error_mm=round(float(abs(ends - rows[:, :4]).max()), 4),
    )


def audit(folder=None, output=False):
    folder = Path(folder) if folder else ROOT / "results/states"
    rows = list(csv.DictReader((ROOT / "results/trials.csv").open()))
    seeds = json.loads((ROOT / "task.json").read_text())["seeds"]
    cases = ("win", "lose", "lose_rule_off", "shortcut")
    expected = {(s, k) for s in seeds for k in cases}
    need(
        len(rows) == len(expected)
        and {(int(r["seed"]), r["condition"]) for r in rows} == expected,
        "trial matrix",
    )
    need(
        {p.name for p in folder.glob("*.npz")} == {state_name(r) for r in rows},
        "archive coverage",
    )
    report = []
    actions = {}
    records = {}
    for row in sorted(rows, key=lambda r: (int(r["seed"]), r["condition"])):
        file = folder / state_name(row)
        d = read(file)
        v = d["report"]
        s = int(row["seed"])
        c = row["condition"]
        need(
            s == v["seed"]
            and layout(s) == v["start"]
            and digest_start(v["start"]) == row["start"],
            str(file) + " start",
        )
        need(
            d["off"] == (["unequal_lines"] if c == "lose_rule_off" else [])
            and active(v["start"], d["off"]) == v["actual"],
            "intervention",
        )
        trace = [
            json.loads(l) for l in (ROOT / row["trace_ref"]).read_text().splitlines()
        ]
        need(trace == v["events"] and row["notes"] == v["notes"], "trace")
        need(
            int(row["completed"]) == v["completed"]
            and int(row["timed_out"]) == v["timed_out"]
            and float(row["seconds"]) == v["seconds"],
            "table outcome",
        )
        need(
            float(row["source_score"]) == v["source_score"]
            and abs(float(row["benchmark_score"]) - v["benchmark_score"]) < 1e-6,
            "table reward",
        )
        actions[s, c] = [
            {k: z for k, z in a.items() if k != "tick"} for a in d["actions"]
        ]
        try:
            summary = scan(d)
        except Exception as e:
            raise ValueError(file.name) from e
        records[s, c] = v
        report.append(
            dict(
                seed=s,
                condition=c,
                file=file.name,
                sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                **summary,
            )
        )
    for s in seeds:
        need(
            actions[s, "lose"] == actions[s, "lose_rule_off"],
            "equal plans changed under intervention",
        )
        a, b = actions[s, "win"], actions[s, "lose"]
        need(len(a) == len(b), "action count changed")
        for x, y in zip(a, b):
            if x["action"] == "move":
                need(
                    y["action"] == "move"
                    and x["seconds"] == y["seconds"]
                    and np.allclose(
                        np.sum(x["xyz"], axis=0),
                        np.sum(y["xyz"], axis=0),
                        atol=1e-9,
                        rtol=0,
                    ),
                    "summed displacement changed",
                )
            else:
                need(x == y, "additional decision changed")
        if s % 2 == 0:
            r = records[s, "win"]["start"]
            need(
                dict(r, lines=r["lines"][::-1]) == records[s + 1, "win"]["start"],
                "pair mismatch",
            )
    if output:
        with (ROOT / "results/audit.csv").open("w", newline="") as f:
            table = csv.DictWriter(f, fieldnames=list(report[0]))
            table.writeheader()
            table.writerows(report)
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    p.add_argument("--states", type=Path)
    arg = p.parse_args()
    r = audit(arg.states, arg.write)
    print(
        f"{len(r)} records. {sum(v['ticks'] for v in r)} verified ticks. Minimum bilateral coverage {min(v['both_samples'] / v['carry_samples'] for v in r):.3%}"
    )
