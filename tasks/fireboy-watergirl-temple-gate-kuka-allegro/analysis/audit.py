"""Check the public table, event evidence and time-matched controls without importing Isaac."""

import argparse
import csv
import hashlib
import json
import math
import re
from pathlib import Path
from statistics import mean

from env.allegro import BASES, DIGITS, FIRST_BED, HANDS, digits_of
from env.calibrate_robot import CASES
from env.calibrate_time import BUILD, limit
from env.detect import in_exit, seated
from env.fixtures import BODIES, GEM_H, INDEX, PLINTH_Z
from env.layout import WALL, build
from env.recording import read, sample_hud
from env.robot import ARM_SPEED, ARM_TORQUE, JOINTS, MAX_FORCE
from env.rules import BASINS, EXITS, GEMS, PLATES, PROHIBITED, ROBOTS, Game, value

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results"
TASK = json.loads((ROOT / "task.json").read_text())
EXTRA = {"idle": ("nothing", []), "bypass": ("cross_goo_bypass", ["goo_fatal"])}
ENDING = {
    # completed, timeout, source score, benchmark score, terminal event
    "win": (1, 0, 8, 100, "completed"),
    "lose_rule_off": (1, 0, 8, 100, "completed"),
    "lose": (0, 1, 0, round(100 / 13, 6), "timed_out"),
    "shortcut": (0, 0, 0, 0, "goo_contact"),
    "idle": (0, 1, 0, 0, "timed_out"),
    "bypass": (1, 0, 8, round(900 / 13, 6), "completed"),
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
    milestones = 0
    banked = 0
    first_presses = set()
    for e in events:
        if e["event"] == "gem_deposited":
            banked += 1
            milestones += 1
        elif e["event"] == "button_pressed" and e["plate"] in PLATES[:2]:
            # An approach to the lever can pass over the return plate again.
            milestones += int(e["plate"] not in first_presses)
            first_presses.add(e["plate"])
        elif e["event"] in (
            "lever_flipped",
            "plate_latched",
            "gate_a_crossed",
            "completed",
        ):
            milestones += 1
        check(e["milestones"] == milestones, who + " milestone history")
        check(
            e["score"] == banked + 2 * (e["event"] == "completed"),
            who + " game score history",
        )
    gems = sequence(events, "gem_lifted")
    releases = sequence(events, "gem_released")
    deposits = sequence(events, "gem_deposited")
    check(not sequence(events, "gem_removed"), who + " disturbed crystal")
    check(not sequence(events, "ballast_removed"), who + " disturbed ballast")
    for group in (releases, deposits):
        check(
            sorted(e["gem"] for e in group) == (sorted(GEMS) if completion else []),
            who + " deposits",
        )
    for e in deposits:
        index = GEMS.index(e["gem"])
        lift = next(t for t in gems if t["gem"] == e["gem"])
        release = next(t for t in releases if t["gem"] == e["gem"])
        check(
            lift["t"] < release["t"] <= e["t"] - value("settle_s") + 1e-7,
            who + " sequence",
        )
        check(
            release["robot"] == lift["robot"]
            and e["basin"] == release["basin"] == BASINS[index]
            and abs(release["gap_mm"]) <= 1000 * value("release_gap")
            and e["dwell"] >= value("settle_s")
            and e["error_mm"] < 3
            and e["speed_mm_s"] < 1000 * value("settle_speed")
            and e["bed_N"] >= value("support_N")
            and e["pad_N"] < value("finger_contact"),
            who + " release and support",
        )
    check(
        sorted(e["gem"] for e in gems) == sorted(GEMS[: 6 if completion else 2]),
        who + " specimens",
    )
    for e in gems:
        check(
            e["robot"] == ROBOTS[GEMS.index(e["gem"]) % 2]
            and e["height"] >= value("gem_lift")
            and len(e["fingers_N"]) == 4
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
            [e["plate"] for e in presses] == [PLATES[2]],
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
        check(
            list(dict.fromkeys(e["plate"] for e in presses)) == list(PLATES),
            who + " first press order",
        )
        check(
            [e["plate"] for e in presses if e["t"] <= crossings[1]["t"]]
            == list(PLATES[:2]),
            who + " unexpected relay press before both crossings",
        )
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
                actions
                == {"drive", "press", "hold", "grasp", "deposit", "pull", "push"},
                who + " missing action kind",
            )
        else:
            check(
                release["t"] < crossings[0]["t"] and not crossings[0]["held_by"],
                who + " latched treatment",
            )
    check(
        {(ROBOTS[0], "lava_wing"), (ROBOTS[1], "water_wing")} <= pools,
        who + " guarded wings",
    )
    latch = sequence(events, "plate_latched")[0]
    lever = sequence(events, "lever_flipped")[0]
    check(
        latch["crate"]
        and latch["dwell"] >= value("crate_hold_s")
        and latch["contact_N"][2] > value("crate_contact")
        and latch["force"] >= value("crate_contact"),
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


def verify_game(game, row, events, *, physics_dt=0.005):
    """An independent check of sampled state. The probes handle substep extrema."""
    key, seed = row["condition"], int(row["seed"])
    who = f"{key}/{seed}"
    report, frames = game["report"], game["frames"]
    check(game["seed"] == seed and game["plan"] == row["plan"], who + " file")
    check(
        game["format"] == 3
        and game["objects"] == list(BODIES)
        and game["contact_columns"]
        == [
            *(f"{role}_{digit}" for role in ("fire", "water") for digit in DIGITS),
            "fire_base",
            "water_base",
            "stone_crate",
            *BASINS,
        ],
        who + " body and contact order",
    )
    check(
        report["completed"] == bool(int(row["completed"]))
        and report["timed_out"] == bool(int(row["timed_out"]))
        and report["source_score"] == float(row["source_score"])
        and report["benchmark_score"] == float(row["benchmark_score"]),
        who + " totals",
    )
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
        game["control_dt"] == 0.01 and game["physics_dt"] == physics_dt,
        who + " time base",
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
    for e in sequence(events, "gem_lifted"):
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
            1 < max(game["peak_contact_N"][INDEX["stone_crate"]][BASES]) < MAX_FORCE,
            who + " push",
        )
        check(
            max(game["peak_contact_N"][INDEX["handle"]][:HANDS]) > 1,
            who + " pad to lever",
        )
        check(
            max(f["lever"] for f in frames) >= value("lever_angle"),
            who + " hinge travel",
        )
        end = frames[-1]["bodies"]
        check(
            math.dist(end[INDEX[PLATES[2]]][:2], end[INDEX["stone_crate"]][:2])
            < value("crate_offset"),
            who + " crate pose",
        )

        for j, name in enumerate(EXITS):
            pos = report["start"]["layout"]["stations"][name]
            check(
                all(
                    in_exit(*f["q"][j][:2], pos)
                    for f in frames
                    if f["t"] > frames[-1]["t"] - 0.5
                ),
                who + " exit support",
            )
        return list(verify_carries(game, key, seed))
    return []


def passage_clearance(layout, i, held, key):
    """Lower bound on clearance for the crystal alone at sampled crossings.

    Enclose the 50 × 50 × 97 mm contact box in a sphere about its foot.
    This remains conservative under arbitrary tilt. Include the protruding
    guide rails in the jamb envelope. The open bypass has no such rails.
    """
    radius = math.hypot(value("gem_waist") / math.sqrt(2), GEM_H)
    gate = None
    if i in (2, 3):
        along, across, width = layout["wings"][i % 2]
        depth, intrude = WALL, 0
        axis = 1
    else:
        opening = ("bypass" if key == "bypass" else "gate_a") if i < 2 else "gate_c"
        across, along, width = layout["doors"][opening]
        axis = 0
        depth, intrude = WALL, 0
        if opening != "bypass":
            gate = INDEX[opening]
            depth, intrude = WALL + 0.036, 0.052 - 0.030
    clearance = math.inf
    crossed = False
    for frame in held:
        pose = frame["bodies"][i]
        offset = abs(pose[axis] - across)
        if offset > depth + radius:
            continue
        crossed |= offset < 0.025
        edge = width / 2 - intrude - abs(pose[1 - axis] - along)
        if gate is not None:
            edge = min(edge, frame["bodies"][gate][2] - pose[2])
        clearance = min(clearance, edge - radius)
    check(crossed and clearance > 0, f"missing or obstructed crossing of {GEMS[i]}")
    return clearance


def verify_carries(game, key, seed):
    """Trace each object between verified lift and release, independently of the score."""
    frames, events = game["frames"], game["report"]["events"]
    layout = build(seed)
    numbers = Game().number
    for i, (gem, basin) in enumerate(zip(GEMS, BASINS)):
        who = f"{key}/{seed}/{gem}"
        lift, let_go, rest = (
            next(e for e in events if e.get("gem") == gem and e["event"] == name)
            for name in ("gem_lifted", "gem_released", "gem_deposited")
        )
        held = [f for f in frames if lift["t"] <= f["t"] < let_go["t"]]
        robot = ROBOTS[i % 2]
        check(
            held
            and all(
                gem in f["bilateral"][robot]
                and min(f["contacts"][i][digits_of(i % 2)]) >= value("finger_contact")
                and gem not in f["bilateral"][ROBOTS[1 - i % 2]]
                for f in held
            ),
            who + " interrupted hold",
        )
        xy = [f["bodies"][i][:2] for f in held]
        steps = [math.dist(a, b) for a, b in zip(xy, xy[1:])]  # noqa: RUF007
        path = sum(steps)
        check(path > 2 and max(steps) < 0.04, who + " discontinuous carry")
        clearance = passage_clearance(layout, i, held, key)
        centre = layout["stations"][basin]
        landed = [f for f in frames if rest["t"] - 0.23 <= f["t"] < rest["t"]]
        credited = [f for f in frames if f["t"] >= rest["t"]]
        check(
            len(landed) >= 4
            and credited
            and all(gem in f["hud"]["gems"] for f in credited)
            and all(
                seated(
                    f["bodies"][i],
                    f["velocities"][i],
                    centre,
                    f["contacts"][i][:HANDS],
                    f["contacts"][i][FIRST_BED + i],
                    numbers,
                )
                for f in [*landed, *credited]
            ),
            who + " unsupported or disturbed deposit",
        )
        yield {
            "condition": key,
            "seed": seed,
            "gem": gem,
            "basin": basin,
            "lift_s": lift["t"],
            "release_s": let_go["t"],
            "deposit_s": rest["t"],
            "bilateral_samples": len(held),
            "travel_m": round(path, 4),
            "clearance_m": round(clearance, 5),
            "supported_samples": len(credited),
            "min_bed_N": min(f["contacts"][i][FIRST_BED + i] for f in credited),
            "max_pad_N": max(max(f["contacts"][i][:HANDS]) for f in credited),
            "gap_mm": let_go["gap_mm"],
            "error_mm": rest["error_mm"],
            "bed_N": rest["bed_N"],
            "pad_N": rest["pad_N"],
            "speed_mm_s": rest["speed_mm_s"],
        }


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


def verify_envelope(dt, commit):
    """Check the empty-room speed trace summary and its comparison with the level."""
    path = OUT / f"envelope-{round(1 / dt)}hz.json"
    record = json.loads(path.read_text())
    bounds = record["bounds"]
    width = min(record["min_passage_m"].values())
    spare = width - 2 * max(b["yaw_radius_m"] for b in bounds)
    check(
        record["revision"].startswith(commit)
        and record["dt"] == dt
        and [b["robot"] for b in bounds] == list(ROBOTS)
        and all(0 < b["width_m"] < width for b in bounds)
        and 0 < spare
        and abs(record["turn_diameter_spare_m"] - spare) < 2e-6
        and 0 < record["loaded_m_s"] <= record["free_m_s"] <= value("max_speed")
        and record["loaded_steps"] == round(record["carry_s"] / dt)
        and min(record["support_N"]) > value("support_N"),
        f"loaded envelope at {dt}",
    )
    margin = 2.0 * record["min_total_normal_N"] / (value("gem_mass") * 9.81)
    check(
        margin > 2 and abs(margin - record["friction_limit_over_weight"]) < 1e-5,
        f"loaded friction margin at {dt}",
    )


def verify_calibration(commit):
    """Bind the configured clock and manipulation tolerances to the build evidence."""
    with (OUT / "build.csv").open(encoding="utf-8") as stream:
        runs = list(csv.DictReader(stream))
    check([int(r["seed"]) for r in runs] == list(BUILD), "build split changed")
    check(not (set(BUILD) & set(TASK["seeds"])), "build seeds used for comparison")
    check(
        all(
            0 < float(r["lever_s"]) < float(r["ballast_s"]) < float(r["seconds"])
            for r in runs
        ),
        "invalid build chronology",
    )
    check(
        limit([float(r["seconds"]) for r in runs]) == value("time_limit"), "stale clock"
    )

    probes = json.loads((OUT / "calibration.json").read_text())
    records = {(p["case"], p["dt"]): p for p in probes}
    keys = {(k, dt) for k in (*CASES, "bench") for dt in (0.005, 0.0025)}
    check(len(probes) == len(keys) and set(records) == keys, "probe coverage")
    check(all(p["seed"] == 20 and p["passed"] for p in probes), "probe failure")
    for dt in (0.005, 0.0025):
        verify_envelope(dt, commit)
        check(records["reset", dt]["equal_fresh_starts"], "reset disagreement")
        rig = records["bench", dt]
        carry = rig["carry"]
        check(len(rig["settings"]) == 2, "both articulations required")
        for robot in rig["settings"]:
            check(
                robot["dofs"] == len(JOINTS)
                and math.dist(robot["arm_Nm"], ARM_TORQUE) < 1e-5
                and math.dist(robot["arm_rad_s"], ARM_SPEED) < 1e-5
                and abs(robot["digit_Nm"] - 0.70) < 1e-5
                and abs(robot["digit_rad_s"] - 6.28) < 1e-5
                and abs(robot["hand_kg"] - 1.08) < 1e-5,
                "actuator limits or hand mass",
            )
        check(
            len(rig["reach"]) == 10
            and max(x["max_error_mm"] for x in rig["reach"]) < 3
            and min(rig["opening_m"]) > value("gem_waist")
            and min(rig["lift_m"]) > 0.12
            and carry["lost_steps"] == 0
            and carry["substeps"] > 10 / dt
            and len(carry["min_pad_N"]) == len(carry["slip_mm"]) == 2
            and all(
                len(hand) == 4 and min(hand) > value("finger_contact")
                for hand in carry["min_pad_N"]
            )
            and min(carry["min_opposed_N"]) > 1
            and max(carry["slip_mm"]) < 3
            and min(rig["support_N"]) >= value("support_N")
            and max(rig["placement_mm"]) < 3
            and abs(rig["start_deg"] + 45) < 1
            and rig["peak_deg"] > 45
            and min(rig["roller_peaks_N"]) > 1
            and rig["peak_fork_N"] == 0
            and 1 < rig["peak_crate_bumper_N"] < MAX_FORCE
            and rig["crate_mass_kg"] == 7
            and abs(rig["push_m"] - 1.2) < 0.08,
            f"empty-room probe {dt}",
        )
        model, grip = records["mechanisms", dt], records["grip", dt]
        check(
            model["completed"]
            and set(model["carry_slip_mm"]) == set(GEMS)
            and max(grip["slip_mm"]) < 3
            and max(model["carry_slip_mm"].values()) < 3
            and max(model["placement_mm"].values()) < 3
            and min(model["support_N"].values()) >= value("support_N")
            and min(model["carry_m"].values()) > 2
            and model["crate_support_N"] > value("crate_contact")
            and 1 < model["peak_crate_bumper_N"] < MAX_FORCE
            and model["peak_fork_N"] == 0
            and model["peak_deg"] >= value("lever_angle"),
            f"contact probe {dt}",
        )
        check(
            not records["solo_rush", dt]["crossed"]
            and not records["gem_on_button", dt]["triggered"],
            f"solo workaround at {dt}",
        )

        raw = json.loads((OUT / f"substeps-{round(1 / dt)}hz.json").read_text())
        check(
            raw["revision"].startswith(commit)
            and raw["seed"] == 20
            and raw["physics_dt"] == dt
            and raw["seconds"] == model["seconds"]
            and raw["steps"] == round(raw["seconds"] / dt)
            and raw["max_hand_frame_disagreement_m"] < 0.000005
            and set(raw["carries"]) == set(GEMS),
            "substep instrumentation",
        )
        for record in raw["carries"].values():
            check(
                record["bilateral_steps"]
                == round((record["until_s"] - record["from_s"]) / dt)
                and min(record[f"min_{d}_N"] for d in DIGITS)
                == record["min_pad_N"]
                > value("finger_contact")
                and record["min_opposed_N"] > 0
                and 0 <= record["max_slip_mm"] < 3
                and record["from_s"] <= record["peak_at_s"] < record["until_s"],
                "substep contact gap or excessive slip",
            )

        trial = json.loads(
            (OUT / f"deposit-controls-{round(1 / dt)}hz.json").read_text()
        )
        check(
            trial["revision"].startswith(commit)
            and trial["seed"] == 20
            and trial["dt"] == dt,
            "tray experiment settings",
        )
        stages = trial["checks"]
        check(
            [s["case"] for s in stages]
            == [
                "back_on_plinth",
                "suspended",
                "lowered_ruby_dropped_sapphire",
                "removed_after_credit",
                "swapped_trays",
                "recovered_to_own_trays",
            ],
            "tray interventions",
        )
        check(
            [s["gems"] for s in stages]
            == [[], [], [GEMS[0]], [], [], sorted(GEMS[:2])],
            "unexpected tray credit",
        )
        gaps = trial["first_free_sample_mm"]
        check(
            abs(gaps[GEMS[0]]) < 5 < 1000 * value("release_gap") < gaps[GEMS[1]],
            "drop separation",
        )
        for j in (2, 4, 5):
            for i, m in enumerate(stages[j]["measured"]):
                check(
                    m["target"] == BASINS[1 - i if j == 4 else i]
                    and m["min_support_N"] >= value("support_N")
                    and m["max_pad_N"] < value("finger_contact")
                    and m["max_offset_mm"] < 10,
                    "unconfirmed rest on bed",
                )
    print(
        f"Build clock {value('time_limit'):g} s, {len(probes)} probe settings and both tray experiments verified."
    )


def blocked_drive(skills, moving, receiver, who):
    """Match the prefix and every encoder retry of a single obstructed drive."""
    first = next(
        (i for i, e in enumerate(skills) if e["action"] == "drive blocked"), None
    )
    check(
        first is not None and skills[:first] == moving[:first],
        who + " obstruction prefix",
    )
    attempts = skills[first:]
    check(attempts[-1]["action"] == "drive blocked", who + " drive resumed")
    for i, event in enumerate(attempts):
        check(
            event["robot"] == receiver
            and event["action"] == ("drive" if i % 2 else "drive blocked")
            and event["score"] == 0
            and event["milestones"] == 1,
            who + " new action after blockage",
        )
        if i:
            # The encoder guard in drive_to holds the current reference
            # for whole 100 ms periods. A resumed drive uses 10 ms ticks.
            period = 0.10 if i % 2 else 0.01
            ticks = (event["t"] - attempts[i - 1]["t"]) / period
            check(
                round(ticks) > 0 and abs(ticks - round(ticks)) < 1e-7,
                who + " retry timing",
            )
    return attempts


def verify_departure(seed, win, rush, latched, records):
    """Compare the complete successful skill streams and both blocked-run prefixes."""
    holder = build(seed)["holder"]
    who = f"handover/{seed}"
    waiting = sequence(win, "skill")
    moving = sequence(latched, "skill")
    blocked = sequence(rush, "skill")
    check(len(waiting) == len(moving), who + " different command counts")
    changes = [
        (a, b)
        for a, b in zip(waiting, moving)
        if (a["robot"], a["action"]) != (b["robot"], b["action"])
    ]
    check(len(changes) == 1, who + " extra policy decisions")
    hold, depart = changes[0]
    check(
        hold["robot"] == depart["robot"] == ROBOTS[holder]
        and hold["action"] == "hold " + PLATES[0]
        and depart == dict(hold, action="drive"),
        who + " wrong decision",
    )
    # After the exchange the rest of the successful sequence runs earlier
    # by a single constant offset, including the simultaneous finish.
    offsets = [round(a["t"] - b["t"], 3) for a, b in zip(waiting, moving)]
    delay = round(win[-1]["t"] - latched[-1]["t"], 3)
    check(
        delay > 0 and offsets == sorted(offsets) and set(offsets) == {0, delay},
        who + " another timing change",
    )
    change = win.index(hold)
    check(win[:change] == rush[:change] and rush[change] == depart, who + " prefix")
    receiver = 1 - holder
    attempts = blocked_drive(blocked, moving, ROBOTS[receiver], who)
    check(
        sequence(rush, "gate_closed")[0]["t"] < attempts[0]["t"],
        who + " blocked before closure",
    )
    release = sequence(rush, "button_released")[0]
    end = rush.index(release) + 1
    # The reset includes the rule mask. No subsequent difference is allowed
    # through the physical release that commands the gate to lower.
    check(rush[1:end] == latched[1:end], who + " early effect of the rule mask")
    if records:
        rush_frames = read(records / file_name("lose", seed))["frames"]
        for key, until in (("win", hold["t"]), ("lose_rule_off", release["t"])):
            n = sum(f["t"] <= until for f in rush_frames)
            frames = read(records / file_name(key, seed))["frames"]
            check(
                frames[:n] == rush_frames[:n],
                who + " sampled motion differs for " + key,
            )
            if key == "lose_rule_off":
                # Gate poses diverge after release. Motor targets must
                # still match until the encoder guard first interrupts.
                check(
                    all(
                        f["targets"] == g["targets"]
                        for f, g in zip(rush_frames, frames)
                        if f["t"] <= attempts[0]["t"]
                    ),
                    who + " changed approach",
                )
        last = rush_frames[-1]
        target = last["targets"][receiver]
        check(
            last["t"] > attempts[-1]["t"]
            and all(
                f["actions"][receiver] == "drive blocked"
                and f["targets"][receiver] == target
                and math.dist(f["q"][receiver][:2], target[0][:2]) > 0.13
                for f in rush_frames
                if f["t"] > attempts[-1]["t"]
            ),
            who + " obstruction did not persist",
        )
    overlap = (
        sequence(win, "button_released")[0]["t"]
        - sequence(win, "button_pressed")[1]["t"]
    )
    return {
        "holder": ROBOTS[holder],
        "decision_s": hold["t"],
        "skill_events": len(waiting),
        "skill_changes": len(changes),
        "overlap_s": round(overlap, 3),
        "rush_release_s": release["t"],
        "rush_closed_s": sequence(rush, "gate_closed")[0]["t"],
        "rush_blocked_s": attempts[0]["t"],
        "rush_retries": len(attempts) // 2,
        "rush_last_block_s": attempts[-1]["t"],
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
    verify_calibration(declared[0]["commit"])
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
    carries = []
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
            path = args.records / file_name(key, seed)
            if (seed, key) in receipts:
                check(
                    hashlib.sha256(path.read_bytes()).hexdigest()
                    == receipts[seed, key]["sha256"],
                    "replay recording changed",
                )
            carries.extend(verify_game(read(path), row, events))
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
        exchange = verify_departure(
            i, win, lose, histories[i, "lose_rule_off"], args.records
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
                **exchange,
            }
        )
    delivery_table = OUT / "deliveries.csv"
    if args.write:
        with delivery_table.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(carries[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(carries)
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
    with delivery_table.open(encoding="utf-8") as stream:
        deliveries = list(csv.DictReader(stream))
    expected = {
        (k, s, g) for (s, k), r in table.items() if int(r["completed"]) for g in GEMS
    }
    check(
        len(deliveries) == len(expected)
        and {(d["condition"], int(d["seed"]), d["gem"]) for d in deliveries}
        == expected,
        "incomplete transport ledger",
    )
    for d in deliveries:
        history = histories[int(d["seed"]), d["condition"]]
        landed = next(
            e for e in history if e["event"] == "gem_deposited" and e["gem"] == d["gem"]
        )
        check(
            all(
                float(d[col]) == landed[col]
                for col in ("bed_N", "pad_N", "error_mm", "speed_mm_s")
            )
            and float(d["travel_m"]) > 2
            and float(d["clearance_m"]) > 0
            and int(d["supported_samples"]) > 0
            and float(d["min_bed_N"]) >= value("support_N")
            and float(d["max_pad_N"]) < value("finger_contact")
            and landed["t"] == float(d["deposit_s"])
            and landed["basin"] == d["basin"],
            "stale transport ledger",
        )
    if args.records:
        check(
            deliveries == [{k: str(v) for k, v in row.items()} for row in carries],
            "carry table stale",
        )
    print(
        f"{len(deliveries)} deliveries. Maximum centre error {max(float(d['error_mm']) for d in deliveries):.3f} mm."
    )
    saves = [r["saved_s"] for r in summary]
    print(
        f"{len(table)} runs verified. All 16 nonlethal bypasses faster by {min(saves):.3f} to {max(saves):.3f} s (mean {mean(saves):.3f} s)."
    )


if __name__ == "__main__":
    main()
