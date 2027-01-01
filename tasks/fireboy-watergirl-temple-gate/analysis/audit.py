"""Check the public table, event evidence and time-matched controls without importing Isaac."""

import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path
from statistics import mean

from env.fixtures import INDEX, PLINTH_Z
from env.layout import build
from env.recording import read, sample_hud
from env.robot import JOINTS, MAX_FORCE
from env.rules import GEMS, PLATES, PROHIBITED, ROBOTS, value

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
TASK = json.loads((ROOT / "task.json").read_text())
EXTRA = {"idle": ("nothing", []), "bypass": ("cross_goo_bypass", ["goo_fatal"])}
ENDING = {
    # completed, timeout, source score, benchmark score, terminal event
    "win": (1, 0, 6, 100, "completed"),
    "lose_rule_off": (1, 0, 6, 100, "completed"),
    "lose": (0, 1, 2, 25, "timed_out"),
    "shortcut": (0, 0, 2, 25, "goo_contact"),
    "idle": (0, 1, 0, 0, "timed_out"),
    "bypass": (1, 0, 6, 75, "completed"),
}


def check(valid, message):
    if not valid:
        raise ValueError(message)


def digest(start):
    # The same signed-zero convention as the public table writer.
    text = re.sub(r"-0\.0\b", "0.0", json.dumps(start, sort_keys=True))
    return hashlib.sha256(text.encode()).hexdigest()[:10]


def sequence(events, name):
    return [e for e in events if e["event"] == name]


def plan(key):
    if key in EXTRA:
        return EXTRA[key]
    if key == "lose_rule_off":
        return TASK["plans"]["lose"], [TASK["tested_rule"]]
    return TASK["plans"][key], []


def file_name(key, seed):
    p, off = plan(key)
    return "-".join([p, str(seed), *("no_" + r for r in off)]) + ".json.gz"


def verify_events(row, events):
    key, seed = row["condition"], int(row["seed"])
    who = f"{key}/{seed}"
    completion, timeout, source, score, reason = ENDING[key]
    expected, off = plan(key)
    check(row["plan"] == expected and events[0]["off"] == off, who + " treatment")
    check(events[0]["event"] == "round_started" and events[0]["t"] == 0, who + " reset")
    check(events[0]["revision"].startswith(row["commit"]), who + " revision")
    check(all(e["event"] not in PROHIBITED for e in events), who + " prohibited event")
    check(
        [e["t"] for e in events] == sorted(e["t"] for e in events), who + " event order"
    )
    check(events[-1]["t"] == float(row["seconds"]), who + " terminal time")
    check(events[-1]["event"] == row["notes"] == reason, who + " termination")
    check(
        (int(row["completed"]), int(row["timed_out"])) == (completion, timeout),
        who + " flags",
    )
    check(
        events[-1]["score"] == float(row["source_score"]) == source
        and float(row["benchmark_score"]) == score,
        who + " score",
    )
    check((events[-1]["t"] == value("time_limit")) == bool(timeout), who + " deadline")
    if key == "idle":
        check(len(events) == 2, who + " moved")
        return
    gems = sequence(events, "gem_collected")
    check(
        sorted(e["gem"] for e in gems) == sorted(GEMS[: 4 if completion else 2]),
        who + " specimens",
    )
    for e in gems:
        check(
            e["robot"] == ROBOTS[GEMS.index(e["gem"]) % 2]
            and e["height"] >= value("gem_lift")
            and min(e["fingers_N"]) > value("finger_contact")
            and e["dwell"] >= value("gem_hold_s"),
            who + " grip",
        )
    pools = {(e["robot"], e["pool"]) for e in sequence(events, "pool_entered")}
    check(
        {(ROBOTS[0], "lava_pool"), (ROBOTS[1], "water_pool")} <= pools,
        who + " protected lanes",
    )
    presses = sequence(events, "button_pressed")
    crossings = sequence(events, "gate_a_crossed")
    if key == "shortcut":
        check(
            not presses and not crossings and events[-1]["pool"] == "goo_pool",
            who + " shortcut",
        )
        return
    if key == "bypass":
        check(
            not crossings and {r for r, p in pools if p == "goo_pool"} == set(ROBOTS),
            who + " bypass",
        )
        check(
            [e["plate"] for e in presses] == ["plate_b"],
            who + " touched a relay switch",
        )
    else:
        check(
            presses[0]["plate"] == PLATES[0]
            and presses[0]["force"] >= value("plate_force"),
            who + " outer press",
        )
        release = sequence(events, "button_released")[0]
        check(release["plate"] == PLATES[0], who + " outer release")
        if key == "lose":
            close = sequence(events, "gate_closed")[0]
            check(
                not crossings
                and close["gate"] == "gate_a"
                and 0.60 < close["t"] - release["t"] < 0.80,
                who + " early release",
            )
            check(
                any(e["action"] == "drive blocked" for e in sequence(events, "skill")),
                who + " blockage",
            )
            return
        holder = build(seed)["holder"]
        check(
            [e["robot"] for e in crossings] == [ROBOTS[1 - holder], ROBOTS[holder]],
            who + " crossing order",
        )
        check([e["plate"] for e in presses] == list(PLATES), who + " plate order")
        if key == "win":
            check(
                [e["held_by"] for e in crossings] == [[PLATES[0]], [PLATES[1]]],
                who + " relay",
            )
            check(
                presses[0]["t"]
                < crossings[0]["t"]
                < presses[1]["t"]
                < release["t"]
                < crossings[1]["t"],
                who + " overlap",
            )
            for i, j in enumerate((holder, 1 - holder)):
                check(presses[i]["contact_N"][j] > 0, who + " real chassis load")
            actions = {e["action"].split()[0] for e in sequence(events, "skill")}
            check(
                actions == {"drive", "press", "hold", "grasp", "pull", "push"},
                who + " missing action kind",
            )
        else:
            check(
                release["t"] < crossings[0]["t"] and not crossings[0]["held_by"],
                who + " latched treatment",
            )
    latch = sequence(events, "plate_latched")[0]
    lever = sequence(events, "lever_flipped")[0]
    check(
        latch["crate"]
        and latch["dwell"] >= value("crate_hold_s")
        and latch["contact_N"][2] > value("plate_force"),
        who + " ballast",
    )
    check(
        lever["angle"] >= value("lever_angle")
        and lever["t"] < gems[2]["t"] < latch["t"],
        who + " lever",
    )
    check(
        {e["robot"] for e in sequence(events, "exit_entered")} == set(ROBOTS)
        and events[-1]["dwell"] >= value("exit_hold_s"),
        who + " exits",
    )


def verify_game(game, row, events):
    """An independent check of sampled state. The probes handle substep extrema."""
    key, seed = row["condition"], int(row["seed"])
    who = f"{key}/{seed}"
    report, frames = game["report"], game["frames"]
    check(game["seed"] == seed and game["plan"] == row["plan"], who + " file")
    check(
        report["start"]["layout"] == build(seed)
        and digest(report["start"]) == row["start"],
        who + " reset",
    )
    check(
        report["events"] == events and report["seconds"] == events[-1]["t"],
        who + " trace",
    )
    check(report["lost"] == (key == "shortcut"), who + " loss type")
    check(
        game["control_dt"] == 0.01 and game["physics_dt"] == 0.005, who + " time base"
    )
    check(
        len(game["cameras"]) == 5 and list(JOINTS) == game["joints"],
        who + " sensor or joint metadata",
    )
    check(
        frames[0]["t"] == 0 and frames[-1]["t"] == report["seconds"], who + " endpoints"
    )
    check(
        all(abs(f["t"] - i / 20) < 1e-7 for i, f in enumerate(frames[:-1])),
        who + " 20 Hz",
    )
    check(0 < frames[-1]["t"] - frames[-2]["t"] <= 0.050001, who + " last interval")
    check(
        max(math.hypot(*q[:2]) for f in frames for q in f["dq"])
        <= value("max_speed") + 1e-4,
        who + " speed",
    )
    for a, b in zip(frames, frames[1:]):  # noqa: RUF007 - keep the audit usable on Python 3.9
        check(
            sample_hud(a["hud"], events, b["t"]) == b["hud"],
            who + " HUD mismatch at " + str(b["t"]),
        )
    for e in sequence(events, "gem_collected"):
        name, t = e["gem"], e["t"]
        window = [f for f in frames if t - 0.29 < f["t"] <= t]
        check(
            len(window) >= 5
            and all(
                name in f["bilateral"][e["robot"]]
                and f["bodies"][INDEX[name]][2] - PLINTH_Z >= value("gem_lift") - 1e-6
                for f in window
            ),
            who + " sampled lift",
        )
    if report["completed"]:
        check(
            1 < max(game["peak_contact_N"][INDEX["stone_crate"]][4:6]) < MAX_FORCE,
            who + " push",
        )
        check(
            max(game["peak_contact_N"][INDEX["handle"]][:4]) > 1, who + " pad to lever"
        )
        check(
            max(f["lever"] for f in frames) >= value("lever_angle"),
            who + " hinge travel",
        )
        end = frames[-1]["bodies"]
        check(
            math.dist(end[INDEX["plate_b"]][:2], end[INDEX["stone_crate"]][:2])
            < value("crate_offset"),
            who + " crate pose",
        )


def control_rows(records, table):
    for seed in TASK["seeds"]:
        for key in EXTRA:
            trial = read(records / file_name(key, seed))
            report = trial["report"]
            yield {
                "seed": seed,
                "condition": key,
                "plan": trial["plan"],
                "commit": table[seed, "win"]["commit"],
                "start": digest(report["start"]),
                "completed": int(report["completed"]),
                "timed_out": int(report["timed_out"]),
                "seconds": report["seconds"],
                "source_score": report["source_score"],
                "benchmark_score": report["benchmark_score"],
                "notes": report["notes"],
                "events": report["events"],
            }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--records", type=Path, help="also check each complete game in this directory"
    )
    parser.add_argument(
        "--write",
        action="store_true",
        help="extract the independent controls from --records",
    )
    args = parser.parse_args()
    if args.write and not args.records:
        parser.error("--write requires --records")
    with (OUT / "trials.csv").open(encoding="utf-8") as stream:
        declared = list(csv.DictReader(stream))
    table = {(int(r["seed"]), r["condition"]): r for r in declared}
    declared_keys = {
        (i, k)
        for i in TASK["seeds"]
        for k in ("win", "lose", "lose_rule_off", "shortcut")
    }
    extra = {(i, "win") for i in range(100, 104)}
    check(
        len(table) == len(declared) and set(table) == declared_keys | extra,
        "expected 64 comparisons and four additional wins",
    )
    check(
        all(r["trial"] == "0" and not r["prohibited_action"] for r in declared),
        "invalid trial or prohibited action",
    )
    check(len({(r["commit"], r["code"]) for r in declared}) == 1, "mixed versions")
    with (OUT / "replay.csv").open(encoding="utf-8") as stream:
        replay = list(csv.DictReader(stream))
    receipts = {(int(r["seed"]), r["condition"]): r for r in replay}
    check(len(replay) == len(table) and set(receipts) == set(table), "replay coverage")
    check(
        all(
            r["same_row_and_events"] == r["same_bytes"] == "1"
            and re.fullmatch(r"[a-f0-9]{64}", r["sha256"])
            for r in replay
        ),
        "replay discrepancy",
    )
    evidence = OUT / "controls.jsonl"
    controls = (
        list(control_rows(args.records, table))
        if args.write
        else [json.loads(s) for s in evidence.read_text().splitlines()]
    )
    check(
        len(controls) == 32
        and {(c["seed"], c["condition"]) for c in controls}
        == {(s, k) for s in TASK["seeds"] for k in EXTRA},
        "control coverage",
    )
    for c in controls:
        table[c["seed"], c["condition"]] = c
    histories = {}
    for (seed, key), row in table.items():
        check(
            table[seed, "win"]["start"] == row["start"],
            f"reset differs for {key}/{seed}",
        )
        events = row.get("events") or [
            json.loads(line)
            for line in (ROOT / row["trace_ref"]).read_text().splitlines()
        ]
        histories[seed, key] = events
        verify_events(row, events)
        if args.records:
            verify_game(read(args.records / file_name(key, seed)), row, events)
        if not seed and key in ("win", "lose"):
            archive = OUT / "games" / f"{key}-0.json.gz"
            verify_game(read(archive), row, events)
            check(
                hashlib.sha256(archive.read_bytes()).hexdigest()
                == receipts[seed, key]["sha256"],
                "archive differs from replay digest",
            )
            if args.records:
                check(
                    archive.read_bytes()
                    == (args.records / file_name(key, seed)).read_bytes(),
                    "release archive differs",
                )
    summary = []
    for i in TASK["seeds"]:
        win, lose = histories[i, "win"], histories[i, "lose"]
        cmd = next(
            j for j, e in enumerate(win) if e.get("action") == "hold hold_button_a"
        )
        check(
            win[:cmd] == lose[:cmd], f"prefix differs before the decision at seed {i}"
        )
        save = round(
            float(table[i, "win"]["seconds"]) - float(table[i, "bypass"]["seconds"]), 3
        )
        check(save > 0, f"bypass not faster for seed {i}")
        summary.append(
            {
                "seed": i,
                "start": table[i, "win"]["start"],
                "win_s": table[i, "win"]["seconds"],
                "rush_s": table[i, "lose"]["seconds"],
                "latched_s": table[i, "lose_rule_off"]["seconds"],
                "toxic_s": table[i, "shortcut"]["seconds"],
                "bypass_s": table[i, "bypass"]["seconds"],
                "saved_s": save,
                "idle_s": table[i, "idle"]["seconds"],
            }
        )
    if args.write:
        evidence.write_text(
            "".join(json.dumps(c, separators=(",", ":")) + "\n" for c in controls),
            encoding="utf-8",
        )
        with (OUT / "counterfactuals.csv").open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(summary[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(summary)
    with (OUT / "counterfactuals.csv").open(encoding="utf-8") as stream:
        check(
            list(csv.DictReader(stream))
            == [{k: str(v) for k, v in r.items()} for r in summary],
            "control table stale",
        )
    saves = [r["saved_s"] for r in summary]
    print(
        f"{len(table)} runs verified. All 16 nonlethal bypasses faster by {min(saves):.3f} to {max(saves):.3f} s (mean {mean(saves):.3f} s)."
    )


if __name__ == "__main__":
    main()
