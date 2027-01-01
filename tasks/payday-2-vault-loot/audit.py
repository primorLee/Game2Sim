"""Independent checks on complete state logs, extra runs and submission recordings.

Run in the task directory after collecting the recordings. Only the archive
option copies recordings. No trials are started or rewritten by this tool.
"""

import argparse
import csv
import hashlib
import itertools
import json
import math
import re
from pathlib import Path
from shutil import copyfile

from env.fixtures import BAGS, DECK_Z, GRIP_Z
from env.layout import slot
from env.recording import read
from env.robot import FINGER_SPEED
from env.rules import NUMBERS, PROHIBITED

TASK = json.loads(Path("task.json").read_text(encoding="utf-8"))
OUT = Path("results")
RAW = Path("recordings")
PLANS = TASK["plans"]
OFF = {"lose_rule_off": "stealth_detection", "express_off": "laser_alarm_active", "build": "deadline"}
NAMES = {
    **PLANS,
    "lose_rule_off": PLANS["lose"],
    "express_off": PLANS["shortcut"],
    "build": PLANS["win"],
    "idle": "nothing",
}


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def save(name, rows):
    path = OUT / name
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(path, len(rows), "rows")


def path_for(kind, seed):
    suffix = f"-no_{OFF[kind]}" if kind in OFF else ""
    return RAW / f"{NAMES[kind]}-{seed}{suffix}.json.gz"


def digest(obj):
    # Same rounded-start convention as the public runner, including the sign of zero.
    text = re.sub(r"-0\.0\b", "0.0", json.dumps(obj, sort_keys=True))
    return hashlib.sha256(text.encode()).hexdigest()[:10]


def verify(data, kind, seed):
    r, f = data["report"], data["frames"]
    e = r["events"]
    check((data["seed"], data["plan"]) == (seed, NAMES[kind]), (kind, seed, "wrong plan or seed"))
    check(e[0]["off"] == ([OFF[kind]] if kind in OFF else []), (kind, seed, "wrong rule switch"))
    check(not any(x["event"] in PROHIBITED for x in e), (kind, seed, "forbidden event"))
    check(f[0]["t"] == 0 and f[-1]["t"] == r["seconds"] == e[-1]["t"], "incomplete clock")
    check(all(0 < b["t"] - a["t"] <= 0.050001 for a, b in itertools.pairwise(f)), "missing frames")
    check(
        f[-1]["hud"]["ended"]
        and f[-1]["hud"]["score"] == r["source_score"]
        and f[-1]["hud"]["benchmark"] == r["benchmark_score"],
        "HUD disagreement",
    )
    expected = {"lose": "alarm_triggered", "shortcut": "laser_alarm", "idle": "timed_out"}.get(kind, "completed")
    check(
        e[-1]["event"] == r["notes"] == expected
        and r["completed"] == (expected == "completed")
        and r["timed_out"] == (expected == "timed_out"),
        (kind, seed, r["notes"], expected),
    )
    if kind == "lose":
        check((e[-1]["cctv"] or e[-1]["guard"]) and f[-1]["hud"]["detection"] == 1, "alarm without sight")
    if kind in ("idle", "shortcut"):
        check(r["source_score"] == r["benchmark_score"] == 0, "unearned credit")
    if kind == "idle":
        check(r["seconds"] == NUMBERS["time_limit"][1], "wrong timeout")
    if r["completed"]:
        check((r["source_score"], r["benchmark_score"]) == (6, 100), (kind, seed, "score"))
        check(
            [x["event"] for x in e if x["event"] not in ("started", "skill")]
            == ["vault_opened"] + ["lifted", "bag_secured"] * len(BAGS) + ["escaped", "completed"],
            "goal order",
        )
        for event in ("lifted", "bag_secured"):
            check([x["bag"] for x in e if x["event"] == event] == list(BAGS), "missing or duplicate bag")
        check(max(abs(v) for row in f for v in row["dq"][-2:]) <= FINGER_SPEED + 1e-5, "finger speed limit")
        if kind in ("win", "build"):
            check(any(x.get("action") == "wait_in_cover" for x in e), "no cover stop")
    return r


def handling(data, kind):
    """Relative motion of the grip centre in the hand, independently of the controller."""
    from env.turns import Pose

    f = data["frames"]
    report = data["report"]
    layout = report["start"]["layout"]
    for i, bag in enumerate(BAGS):
        lift, secure = (
            next(x["t"] for x in report["events"] if x["event"] == ev and x["bag"] == bag)
            for ev in ("lifted", "bag_secured")
        )
        held = [r for r in f if lift <= r["t"] < secure and min(r["fingers"][i]) > 1.0]
        check(
            held and held[0]["t"] - lift < 0.05001 and 0.49999 <= secure - held[-1]["t"] <= 0.60001,
            (data["seed"], bag, "release timing"),
        )
        check(all(b["t"] - a["t"] <= 0.05001 for a, b in itertools.pairwise(held)), (bag, "broken grip"))
        grip, bottom = [], []
        for r in held:
            tcp = Pose.of(r["grip"])
            body = Pose.of(r["bodies"][i])
            grip.append(tcp.points_into(body.points_out((0, 0, GRIP_Z))))
            bottom.append(tcp.points_into(body.at))

        def wander(points):
            return 1000 * max(math.dist(p, points[0]) for p in points)

        err = 1000 * math.dist(f[-1]["bodies"][i][:3], (*slot(layout, i), DECK_Z))
        slip = wander(grip)
        check(slip < 3.0 and err < 5.0, (data["seed"], bag, slip, err))
        yield {
            "condition": kind,
            "seed": data["seed"],
            "bag": bag,
            "lift_s": lift,
            "secured_s": secure,
            "grip_motion_mm": round(slip, 5),
            "bottom_motion_mm": round(wander(bottom), 5),
            "placement_mm": round(err, 5),
            "contact_samples": len(held),
            "min_pad_n": min(min(r["fingers"][i]) for r in held),
        }


def build():
    rows = []
    for seed in range(20, 36):
        data = read(path_for("build", seed))
        r = verify(data, "build", seed)
        events = r["events"]
        rows.append(
            {
                "seed": seed,
                "seconds": r["seconds"],
                "source_score": r["source_score"],
                "lifted": sum(e["event"] == "lifted" for e in events),
                "secured": sum(e["event"] == "bag_secured" for e in events),
                "cover_waits": sum(e.get("action") == "wait_in_cover" for e in events),
                "peak_meter_20hz": max(f["hud"]["detection"] for f in data["frames"]),
            }
        )
    slow = max(rows, key=lambda r: r["seconds"])
    limit = math.ceil(slow["seconds"] * 1.5 / 10) * 10
    print("slowest", slow, "rounded deadline", limit)
    check(limit == NUMBERS["time_limit"][1], "recalibrate deadline before playing the table")
    save("build_clock.csv", rows)


def table():
    with (OUT / "trials.csv").open(encoding="utf-8") as f:
        return {(row["condition"], int(row["seed"])): row for row in csv.DictReader(f)}


def compare(row, data):
    kind, seed = row["condition"], int(row["seed"])
    r = verify(data, kind, seed)
    check(row["start"] == digest(r["start"]), (kind, seed, "different start"))
    check(r["events"][0]["revision"].startswith(row["commit"]), (kind, seed, "commit"))
    for field in ("completed", "timed_out", "source_score", "benchmark_score", "seconds"):
        check(float(row[field]) == r[field], (kind, seed, field))
    lines = Path(row["trace_ref"]).read_text(encoding="utf-8").splitlines()
    check([json.loads(line) for line in lines] == r["events"], (kind, seed, "different trace"))


def archive():
    rows = table()
    dest = OUT / "games"
    dest.mkdir(exist_ok=True)
    for kind in ("win", "lose"):
        src = path_for(kind, 0)
        dst = dest / f"{kind}-0.json.gz"
        compare(rows[kind, 0], read(src))
        check(src.stat().st_size < 10_000_000, "archive budget exceeded")
        copyfile(src, dst)
        check(dst.read_bytes() == src.read_bytes(), "archive copy")
        print(dst, dst.stat().st_size, "bytes")


def prefix(a, b):
    # The terminal substep is generally between two samples of the continuing run.
    shorter = a["frames"][:-1]
    check(shorter == b["frames"][: len(shorter)], "a rule intervention changed the pre-alarm trajectory")
    return len(shorter)


def trials():
    rows = table()
    expected = {(k, s) for k in ("win", "lose", "lose_rule_off", "shortcut") for s in TASK["seeds"]}
    check(set(rows) == expected | {("win", s) for s in range(100, 104)}, "unexpected table coverage")
    carries, controls = [], []
    for seed in (*TASK["seeds"], *range(100, 104)):
        win = read(path_for("win", seed))
        compare(rows["win", seed], win)
        carries.extend(handling(win, "win"))
        if seed not in TASK["seeds"]:
            continue
        lose = read(path_for("lose", seed))
        rush = read(path_for("lose_rule_off", seed))
        laser = read(path_for("shortcut", seed))
        express = read(path_for("express_off", seed))
        idle = read(path_for("idle", seed))
        for kind, data in (
            ("lose", lose),
            ("lose_rule_off", rush),
            ("shortcut", laser),
            ("express_off", express),
            ("idle", idle),
        ):
            check(data["report"]["start"] == win["report"]["start"], (kind, seed, "unmatched start"))
            check(
                data["report"]["events"][0]["revision"] == win["report"]["events"][0]["revision"], "mixed versions"
            )
            if (kind, seed) in rows:
                compare(rows[kind, seed], data)
            else:
                verify(data, kind, seed)
            if data["report"]["completed"]:
                carries.extend(handling(data, kind))
        delta = win["report"]["seconds"] - express["report"]["seconds"]
        check(delta > 0, (seed, "express detour did not help"))
        alarm = lose["report"]["events"][-1]
        controls.append(
            {
                "seed": seed,
                "start": rows["win", seed]["start"],
                "win_s": win["report"]["seconds"],
                "peak_meter_20hz": max(f["hud"]["detection"] for f in win["frames"]),
                "alarm_s": alarm["t"],
                "guard": int(alarm["guard"]),
                "cctv": int(alarm["cctv"]),
                "rush_off_s": rush["report"]["seconds"],
                "matched_rush_frames": prefix(lose, rush),
                "laser_s": laser["report"]["seconds"],
                "express_off_s": express["report"]["seconds"],
                "saved_s": round(delta, 3),
                "matched_express_frames": prefix(laser, express),
                "idle_s": idle["report"]["seconds"],
                "idle_end": idle["report"]["notes"],
            }
        )
    for plan, reason in (
        ("block_guard_patrol-20-no_stealth_detection", "guard_blocked"),
        ("drop_outside_van-20", "thrown_bag"),
    ):
        r = read(RAW / (plan + ".json.gz"))["report"]
        check(r["source_score"] == 0 and r["notes"] == reason, (plan, r["notes"]))
    save("handling.csv", carries)
    save("controls.csv", controls)
    print(
        "Worst grip motion and placement (mm)",
        max(r["grip_motion_mm"] for r in carries),
        max(r["placement_mm"] for r in carries),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("checks", nargs="+", choices=("build", "archive", "trials"))
    for key in ap.parse_args().checks:
        {"build": build, "archive": archive, "trials": trials}[key]()
