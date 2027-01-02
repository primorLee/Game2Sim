"""Compare saved headless trials with their result tables and event traces.

Run with NumPy only. This tool never imports or executes the submitted task.
Use --require-all for a local archive containing all four conditions. By
default every declared seed needs a win recording. Other files are checked
when present. The optional operator control is independent of the CSV.
"""

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

CONDITIONS = ("win", "lose", "lose_rule_off", "shortcut")
ROLES = "ABC"


def need(ok, why):
    if not ok:
        raise ValueError(why)


def digest(start):
    # Same canonicalization as skills/game2sim/scripts/trials.py.
    text = json.dumps(start, sort_keys=True, allow_nan=False)
    return hashlib.sha256(re.sub(r"-0\.0\b", "0.0", text).encode()).hexdigest()[:10]


def as_bool(text):
    need(text in ("0", "1", "False", "True"), "missing or invalid outcome")
    return text in ("1", "True")


def bounds(values):
    values = list(values)
    return [round(float(min(values)), 6), round(float(max(values)), 6)] if values else None


def check_messages(events, layout, tracks):
    """Count real packets independently of frames spent displaying the last one."""
    channels = {
        k: (sender, to)
        for sender, to, tags in [
            ("A", "C", "code ask ack done"),
            ("B", "C", "lamp cap echo repeat"),
            ("B", "A", "layout slot move request"),
        ]
        for k in tags.split()
    }
    packets = Counter()
    epoch = -1
    live = {}
    accepted = matched = 0
    for e in events:
        kind = e["event"]
        if "epoch" in e:
            need(e["epoch"] >= epoch, "time-reversed communication epoch")
            if e["epoch"] != epoch:
                epoch, live = e["epoch"], {}
        if kind in ("message", "masked"):
            tag = e["tag"]
            need(channels.get(tag) == (e["sender"], e["to"]), "invalid role route")
            need(len(e["value"]) <= 8, "oversize packet")
            if kind == "masked":
                continue
            if tag == "layout":
                need((e["value"] == "middle") == layout["bank_right"], "wrong mounting")
            live[tag] = e["value"]
            packets[tag] += 1
        if kind == "lookup":
            live["lookup"] = bool(e["complete"])
        if kind == "seen":
            n = len(e["times"])
            points = tracks[e["track_id"]] if "track_id" in e else e["track"]
            need(n == len(points) and n >= 8 and np.isfinite(points).all(), "missing cuff samples")
            need(np.allclose(np.diff(e["times"]), 0.1, rtol=0, atol=1e-6), "camera period")
            live["confirmed" if e["check"] else "percept"] = e["motion"]
        if kind == "recheck":
            live = {}
        if kind not in ("pad_press", "color_detent"):
            continue
        accepted += 1
        d = e["input_direction"]
        ok = (
            live.get("lookup")
            and live.get("move") == live.get("percept") == live.get("echo") == d
            and live.get("confirmed") == "yes"
        )
        if kind == "color_detent":
            slot = e["slot"]
            ok = ok and live.get("slot") == str(slot + 1) and live.get("cap") == layout["colors"][slot]
            ok = ok and layout["manual_color"][live["cap"]] == d
        else:
            code, lamp = layout["clues"][e["direction"] - 1]
            ok = ok and live.get("code") == str(code) and live.get("lamp") == lamp
            ok = ok and layout["manual_dir"][str(code)][lamp] == d
        if ok:
            matched += 1
        live = {}
    return packets, accepted, matched


def read_record(path, row, condition, task_dir, spec):
    control = condition == "shortcut_off"
    seed = int(row["seed"])
    with np.load(path, allow_pickle=False) as a:
        meta = json.loads(str(a["metadata"]))
        ev = json.loads(str(a["events"]))
        tracks = json.loads(str(a["cuff_tracks"])) if "cuff_tracks" in a else []
        t = a["t"]
        need(
            t.ndim == 1 and len(t) >= 2 and t[0] == 0 and np.all(np.diff(t) > 0) and np.isfinite(t).all(),
            "bad sample times",
        )
        n = len(t)
        need(
            meta["seed"] == seed and meta["condition"] == row["condition"] and meta["plan"] == row["plan"],
            "condition, seed or plan mismatch",
        )
        need(meta["robot"] == spec["arm_model"], "wrong robot configuration")
        expected_off = (
            ["operator_only"] if control else [spec["tested_rule"]] if condition == "lose_rule_off" else []
        )
        need(meta["off"] == expected_off, "unexpected rule switches")
        start = meta["start"]
        need(start["robot"] == meta["robot"], "robot mismatch")
        need(digest(start) == row["start"], "start hash differs from trial table")

        def field(name, *dims):
            data = a[name]
            need(
                data.shape == (n, *dims) and np.isfinite(data).all(),
                name + " has a bad shape or non-finite values",
            )
            return data

        joints, acts, bodies = meta["joints"], meta["actuators"], meta["body"]
        cameras, geoms = meta["camera"], meta["geoms"]
        nq, nv = sum(meta["qpos_size"]), sum(meta["dof_size"])
        need(len(meta["dofadr"]) == len(joints) == len(meta["qposadr"]), "joint metadata")
        need(list(np.cumsum([0] + meta["qpos_size"][:-1])) == meta["qposadr"], "qpos address")
        need(list(np.cumsum([0] + meta["dof_size"][:-1])) == meta["dofadr"], "qvel address")
        pos = field("qpos", nq)
        vel = field("qvel", nv)
        field("qfrc_applied", nv)
        caps = a["capture_t"]
        need(
            np.isfinite(caps).all() and (np.diff(caps) >= 0).all() and caps[-1] <= t[-1] + 1e-5,
            "exposure times",
        )
        need(len(caps) == len(a["capture_camera"]) == len(a["capture_state"]), "camera state")
        for key, dim in [("capture_qpos", nq), ("capture_qvel", nv)]:
            z = a[key]
            need(z.shape == (len(caps), dim) and np.isfinite(z).all(), "sensor " + key)
        need(max(np.diff(t)) <= 0.05001, "missing sample interval")
        for i in range(len(joints)):
            if meta["joint_type"][i] != 0:
                continue
            adr = meta["qposadr"][i] + 3
            need(
                np.allclose(np.linalg.norm(pos[:, adr : adr + 4], axis=1), 1.0, atol=2e-5),
                "non-unit free joint",
            )
        ctrl = field("ctrl", len(acts))
        xpos = field("xpos", len(bodies), 3)
        field("xquat", len(bodies), 4)
        need({"wrist", "relay", "reader"}.issubset(cameras), "role cameras absent")
        field("cam_xpos", len(cameras), 3)
        field("cam_xmat", len(cameras), 9)
        need(pos[0].round(5).tolist() == start["joint_pos"], "initial qpos mismatch")
        arms = {}
        for role in ROLES:
            prefix = role + "_"
            js = [i for i, name in enumerate(joints) if name.startswith(prefix)]
            us = [i for i, name in enumerate(acts) if name.startswith(prefix)]
            count = sum(name.startswith(prefix) for name in bodies)
            need(js and us and count, role + " has no identifiable joints, controls or bodies")
            # Hinge joints only in angular statistics. Base translation,
            # ball rotation, lift and telescope do not share these units.
            vi = [meta["dofadr"][k] for k in js if meta["joint_type"][k] == 3]
            qi = [meta["qposadr"][k] for k in js if meta["joint_type"][k] == 3]
            arms[role] = {
                "joints": len(js),
                "controls": len(us),
                "bodies": count,
                "joint_velocity_rad_s": bounds([vel[:, vi].min(), vel[:, vi].max()]),
                "max_joint_excursion_rad": round(float(np.ptp(pos[:, qi], axis=0).max()), 6),
                "max_control_excursion": round(float(np.ptp(ctrl[:, us], axis=0).max()), 6),
            }

        states = [json.loads(s) for s in a["states"]]
        contacts = a["contacts"]
        need(len(states) == n == len(contacts), "missing action or contact samples")
        need(
            all(s["role"] in ROLES and s["action"] and isinstance(s["message"], str) for s in states),
            "missing per-sample role, action or message",
        )
        contact_frames = 0
        actor_hits = Counter()
        support = Counter()
        dynamics = {}
        for part in ("lamp", "radio"):
            ball = xpos[:, bodies.index(part + "_ball")]
            span = np.linalg.norm(ball - ball[0], axis=1)
            dynamics[part + "_m"] = float(span.max())
            dynamics[part + "_drop_m"] = round(float(np.ptp(ball[:, 2])), 6)
            j = meta["qposadr"][joints.index(part + "_trip")]
            dynamics[part + "_pad_mm"] = round(float(1000 * pos[:, j].max()), 3)
        drift = pos[:, meta["qposadr"][joints.index("drift")]]
        dynamics["drift_m"] = bounds(drift)
        if meta["robot"] == "mixed":
            xy = xpos[:, bodies.index("B_base_link"), :2]
            distance = np.linalg.norm(np.diff(xy, axis=0), axis=1)
            dynamics["wheel_path_m"] = round(float(distance.sum()), 5)
            dynamics["live_distance_m"] = states[-1]["distance"]
            dynamics["speed_m_s"] = round(float(max(distance / np.diff(t))), 5)
            dynamics["pelvis_z_m"] = bounds(xpos[:, bodies.index("C_pelvis"), 2])
            need(dynamics["pelvis_z_m"][0] > 0.155, "pelvis fell")
            need(abs(dynamics["wheel_path_m"] - states[-1]["distance"]) < 0.055, "base distance")
            need(dynamics["wheel_path_m"] > 0.38, "mobile camera did not reposition")
            for name in ("B_joint_left_wheel", "B_joint_right_wheel"):
                j = meta["qposadr"][joints.index(name)]
                need(np.ptp(pos[:, j]) > 4, "wheels did not roll")
        if condition == "lose":
            need(drift[-1] >= 0.166, "reported failure before drift stop")
        peak_force = 0.0
        for raw in contacts:
            hits = json.loads(raw)
            supported = set()
            contact_frames += bool(hits)
            for hit in hits:
                need(len(hit) == 11 and np.isfinite(hit).all(), "invalid contact vector")
                i, j = hit[:2]
                need(0 <= i < len(geoms) and 0 <= j < len(geoms), "unknown contact geom")
                peak_force = max(peak_force, abs(hit[5]))
                for x, y in ((i, j), (j, i)):
                    actor, other = geoms[x], geoms[y]
                    if other in ("riser", "treadway") and actor.startswith(("B_", "C_")):
                        supported.add(other)
                    if actor.startswith(("A_", "B_", "C_")) and other.startswith(
                        ("lid_plate", "lift", "drift_tab", "pad_", "knob")
                    ):
                        actor_hits[actor[0] + "/" + other] += 1

            support.update(supported)
        if meta["robot"] == "mixed":
            for key in ("riser", "treadway"):
                dynamics[key + "_contact_fraction"] = round(support[key] / n, 5)
                need(support[key] / n > 0.95, "unexpected loss of support on " + key)
    final = states[-1]
    need(
        ev and ev[-1]["status"] == final["status"] and abs(ev[-1]["t"] - t[-1]) <= 0.00051,
        "trace terminal time or status mismatch",
    )
    need(all(e["t"] <= f["t"] for e, f in zip(ev, ev[1:])), "unordered events")
    for k in ("score", "clock", "strikes", "color", "direction"):
        need(final[k] == ev[-1][k], "terminal event mismatch for " + k)
    need(
        all(
            s["score"] == s["color"] + s["direction"]
            and 0 <= s["color"] <= 4
            and 0 <= s["direction"] <= 4
            and 0 <= s["strikes"] <= 3
            for s in states
        ),
        "invalid progress or strike count",
    )
    need(all(f["strikes"] >= e["strikes"] for e, f in zip(states, states[1:])), "strikes decreased")
    need(
        np.allclose(
            [s["clock"] for s in states], np.maximum(0, 180 - meta["rate"] * t), rtol=0, atol=0.001
        ),
        "clock inconsistent with simulation time",
    )
    win, timeout = final["status"] == "cleared", final["status"] == "timeout"
    need(final["status"] in {"cleared", "failed", "timeout"}, "incomplete recording")
    need(win == (final["score"] == 8), "completion and current progress disagree")
    need(timeout == (final["clock"] == 0), "timeout and countdown disagree")
    counts = Counter(e["event"] for e in ev)
    slots = sorted({e["slot"] for e in ev if e["event"] == "color_detent"})
    stages = sorted({e["direction"] for e in ev if e["event"] == "pad_press"})
    forbidden = [e["event"] for e in ev if e["event"] in spec["prohibited_events"]]
    if not control:
        need(
            win == as_bool(row["completed"]) and timeout == as_bool(row["timed_out"]),
            "CSV outcome mismatch",
        )
        need(abs(t[-1] - float(row["seconds"])) <= 0.00051, "CSV elapsed time mismatch")
        need(
            float(row["source_score"]) == int(win)
            and float(row["benchmark_score"]) == 100 * final["score"] / 8,
            "CSV score mismatch",
        )
        need((forbidden or [""])[0] == row["prohibited_action"], "CSV violation mismatch")
        ref = (task_dir / row["trace_ref"]).resolve()
        need(task_dir.resolve() in ref.parents, "trace path outside task")
        with ref.open(encoding="utf-8") as f:
            need(ev == [json.loads(s) for s in f if s.strip()], "JSONL events differ from NPZ")
    if win:
        need(
            slots == list(range(4)) and stages == list(range(1, 5)),
            "win lacks four distinct slot and four direction advances",
        )
        need(counts["lid_open"] == 1 and contact_frames > 0, "win lacks opening or contact data")
        need(not forbidden, "win contains a prohibited event")
    if condition == "win":
        need(counts["returned"] > 0, "maintenance plan has no recorded slider return")

    messages = [s["message"] for s in states]
    packets, accepted, matched = check_messages(ev, start["layout"], tracks)
    need(accepted == matched, "unmatched accepted control")
    for event in ev:
        if event["event"] not in ("device_restored", "prop_hit"):
            continue
        part = event["device"]
        need(event["actor"] == "B" and event["deflection_mm"] > 0.7, "insufficient impact")
        need(dynamics[part + "_m"] > 0.11 and dynamics[part + "_drop_m"] > 0.015, "prop never left shelf")
        prior = [
            k
            for k in ev
            if k.get("device") == part and k["event"] == "prop_contact" and k["t"] < event["t"]
        ]
        need(len(prior) == 1 and prior[0]["actor"] == "B", "missing launch contact")
    if condition == "win":
        need(accepted == 8 and set("ABC") == {s["role"] for s in states}, "incomplete team")
        need(
            not any(
                e.get("actor") != "A"
                for e in ev
                if e["event"] in ("pad_press", "color_detent", "returned", "lid_open")
            ),
            "input by other robot",
        )
    return {
        "dynamics": dynamics,
        "exposures": len(caps),
        "seed": seed,
        "robot": meta["robot"],
        "condition": condition,
        "start": row["start"],
        "frames": n,
        "seconds": round(float(t[-1]), 6),
        "clock_rate": meta["rate"],
        "sample_period_s": bounds(np.diff(t)),
        "cameras": cameras,
        "arms": arms,
        "terminal": ev[-1]["event"],
        "outcome": final["status"],
        "score": final["score"],
        "strikes": final["strikes"],
        "unique_slots": len(slots),
        "unique_stages": len(stages),
        "returns": counts["returned"],
        "prohibited": forbidden,
        "pad_actors": dict(Counter(e.get("actor") for e in ev if e["event"] == "pad_press")),
        "action_roles": sorted({s["role"] for s in states}),
        "packet_counts": packets,
        "packets": sum(packets.values()),
        "accepted_with_full_relay": matched,
        "accepted_total": accepted,
        "message_changes": sum(p != q for p, q in zip(messages, messages[1:])),
        "unique_messages": len(set(messages)),
        "event_counts": dict(counts),
        "contact_frames": contact_frames,
        "contact_samples_by_pair": dict(actor_hits),
        "peak_normal_force_n": round(float(peak_force), 4),
    }


def audit(task_dir, require_all=False, recordings=None):
    spec = json.loads((task_dir / "task.json").read_text(encoding="utf-8"))
    recordings = recordings or task_dir / "recordings"
    with (task_dir / "results/trials.csv").open(encoding="utf-8-sig", newline="") as f:
        raw = list(csv.DictReader(f))
    errors, missing, records = [], [], []
    table = {}
    for row in raw:
        seed = int(row["seed"])
        if seed not in spec["seeds"] or row["condition"] not in CONDITIONS:
            continue
        key = (seed, row["condition"])
        if row["task_id"] != task_dir.name or key in table or row["trial"] != "0":
            errors.append("wrong task ID or repeated trial in single-take archive: " + str(key))
        table[key] = row

    def check(file, row, label):
        try:
            records.append(read_record(file, row, label, task_dir, spec))
        except Exception as exc:
            errors.append(f"{file.name}: {type(exc).__name__}: {exc}")

    for seed in spec["seeds"]:
        starts = set()
        for condition in CONDITIONS:
            row = table.get((seed, condition))
            if not row:
                errors.append(f"missing CSV row: {condition} seed {seed}")
                continue
            starts.add(row["start"])
            path = recordings / f"{condition}-{seed}.npz"
            if path.is_file():
                check(path, row, condition)
            else:
                missing.append(path.name)
                if require_all or condition == "win":
                    errors.append("missing required recording: " + path.name)
            if condition == "shortcut":
                positive = recordings / f"shortcut-{seed}-off.npz"
                if positive.is_file():
                    check(positive, row, "shortcut_off")
        if len(starts) != 1 or "" in starts:
            errors.append(f"inconsistent or missing start for seed {seed}")

    for row in raw:
        if int(row["seed"]) in spec["seeds"]:
            continue
        path = recordings / f"win-{row['seed']}.npz"
        if path.is_file():
            check(path, row, "holdout")
        elif require_all:
            errors.append("missing holdout: " + path.name)
    groups = {}
    for label in (*CONDITIONS, "shortcut_off", "holdout"):
        rows = [r for r in records if r["condition"] == label]
        groups[label] = {
            "audited": len(rows),
            "cleared": sum(r["outcome"] == "cleared" for r in rows),
            "with_unauthorized_input": sum("unlicensed_input" in r["event_counts"] for r in rows),
            "B_accepted_press": sum("B" in r["pad_actors"] for r in rows),
            "with_all_three_moving": sum(
                all(
                    r["arms"][k]["max_control_excursion"] > 0
                    and r["arms"][k]["max_joint_excursion_rad"] > 0
                    for k in ROLES
                )
                for r in rows
            ),
            "full_relay_for_every_accepted_input": sum(
                0 < r["accepted_total"] == r["accepted_with_full_relay"] for r in rows
            ),
            "endings": dict(Counter(r["terminal"] for r in rows)),
            **{
                key: bounds(r[key] for r in rows)
                for key in (
                    "seconds",
                    "packets",
                    "unique_slots",
                    "unique_stages",
                    "contact_frames",
                    "returns",
                    "score",
                )
            },
            "peak_abs_joint_speed_rad_s": {
                role: bounds(max(map(abs, r["arms"][role]["joint_velocity_rad_s"])) for r in rows)
                for role in ROLES
            },
        }
    return {
        "task": spec["id"],
        "recording_checks_ok": not errors,
        "expected_seeds": len(spec["seeds"]),
        "table_rows": len(table),
        "missing_files": missing,
        "errors": errors,
        "groups": groups,
        "scope": (
            "Integrity and sampled-state checks only. Packet counts use the event stream. "
            "Relay matching does not establish that a message was read visually. "
            "Sampled peak speeds and forces are descriptive, not hardware certification. "
            "Absence of a sampled contact does not disprove a transient contact. "
            "A missing shortcut_off recording gives no evidence about the positive control."
        ),
        "records": records,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", type=Path)
    parser.add_argument("--recordings", type=Path)
    parser.add_argument("--require-all", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--summary", action="store_true", help="omit per-recording details")
    args = parser.parse_args()
    result = audit(args.task, args.require_all, args.recordings)
    if args.summary:
        result.pop("records")
    report = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.output:
        args.output.write_text(report, encoding="utf-8")
    else:
        sys.stdout.write(report)
    return 0 if result["recording_checks_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
