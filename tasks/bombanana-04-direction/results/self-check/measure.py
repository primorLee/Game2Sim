"""Audit tick_probe.py snapshots and the upstream trial recordings without -O."""

import json
import sys
from pathlib import Path

import numpy as np

PLANS = (
    "nothing lid_wait near_miss repeat_slot hold_key repeat_key blind_sweep "
    "helper_key helper_tab repair_only shortcut shortcut_off"
).split()
INPUTS = {"color_detent", "pad_press", "wrong_color", "wrong_direction"}
REPORT = INPUTS | {
    "lid_open", "returned", "device_restored", "auto_recovery", "prop_hit",
    "unlicensed_input", "game_timeout", "drift_limit", "cleared",
    "short_stroke", "press_not_registered",
}
FIELDS = (
    "t", "event", "actor", "slot", "attempted", "input_direction", "device",
    "deflection_mm", "strikes", "color", "direction",
)


def verify_progress(meta, events, tactile):
    """Reconstruct progress from input events, errors and the recorded manual."""
    slots = set()
    stage = 0
    layout = meta["start"]["layout"]
    progress = np.zeros_like(tactile[:, 3:5])
    for event in events:
        tag = event["event"]
        if tag in INPUTS:
            assert event["actor"] == "A" or meta["off"] == ["operator_only"]
            if tag in {"color_detent", "wrong_color"}:
                slot = event["slot"]
                target = layout["manual_color"][layout["colors"][slot]]
                assert (target == event["input_direction"]) == (tag == "color_detent")
                if tag == "color_detent":
                    assert slot not in slots
                    slots.add(slot)
                else:
                    slots.clear()
            else:
                n, color = layout["clues"][stage]
                target = layout["manual_dir"][str(n)][color]
                assert (target == event["input_direction"]) == (tag == "pad_press")
                stage = stage + 1 if tag == "pad_press" else 0
            progress[tactile[:, 0] >= event["t"] - 1e-6] = [len(slots), stage]
        assert event["color"] == len(slots) and event["direction"] == stage
        assert event["score"] == len(slots) + stage
        # The last accepted input is immediately followed by the terminal event.
        assert event["source_score"] == int(tag == "cleared")
        if tag == "cleared":
            assert len(slots) + stage == 8
    assert np.array_equal(tactile[:, 3:5], progress)
    assert events[-1]["source_score"] == int(len(slots) + stage == 8)


def verify_ticks(events, observations):
    """Check contact, actor, travel, correct sign, and the detector window."""
    seen = set()
    rows = []
    for event in events:
        tag = event["event"]
        if tag not in REPORT:
            continue
        row = {k: event[k] for k in FIELDS if k in event}
        rows.append(row)
        if tag in INPUTS or tag == "unlicensed_input":
            if "slot" in event:
                joint = "slot" + str(event["slot"])
                part = "knob" + str(event["slot"])
            elif "input_direction" in event:
                joint = "key_" + event["input_direction"]
                part = "pad_" + event["input_direction"]
            else:
                assert event.get("attempted") == "service_interference"
                joint, part = "drift", "drift_tab"
            matched = [o for o in observations if o["t"] == row["t"] and o["joint"] == joint]
            assert len(matched) == 1, (row, matched)
            hit = matched[0]
            seen.add((hit["t"], hit["joint"]))
            assert tag in hit["events"]
            assert 0 <= hit["t"] - hit["last_contact_s"] <= 0.085
            assert any(a.startswith(event["actor"] + "_") and p == part for a, p in hit["pairs"])
            if joint.startswith("slot"):
                sign = 1 if event["input_direction"] == "up" else -1
                assert hit["mm"] * sign >= 26
            elif joint.startswith("key_"):
                assert hit["mm"] >= 4
            else:
                assert hit["t"] == hit["last_contact_s"]
            row.update(mm=hit["mm"], last_contact_s=hit["last_contact_s"], pairs=hit["pairs"])
        if tag in ("lid_open", "returned", "drift_limit"):
            [hit] = [
                o for o in observations if o["t"] == row["t"] and tag in o.get("events", [])
                and o["kind"] in ("lid_open", "service")
            ]
            if tag == "lid_open":
                assert hit["rad"] > 1.38 and hit["last_contact_s"] is not None
                row["rad"] = hit["rad"]
            else:
                assert hit["mm"] >= 166 if tag == "drift_limit" else hit["mm"] < 29
                row["mm"] = hit["mm"]
            row["last_contact_s"] = hit["last_contact_s"]
        if tag == "device_restored":
            [hit] = [o for o in observations if o["t"] == row["t"] and o["kind"] == tag]
            assert hit["mm"] > 0.7 and 0 <= hit["t"] - hit["target_contact_s"] < 0.05
            row["target_contact_s"] = hit["target_contact_s"]
    other = [
        o for o in observations
        if o["kind"] in ("stroke", "rearmed") and (o["t"], o["joint"]) not in seen
    ]
    return rows, other


def inspect(folder, plan):
    seed, off = (2 if plan == "helper_tab" else 0), plan == "shortcut_off"
    name = "shortcut" if off else plan
    rec = folder / f"{name}-{seed}{'-off' if off else ''}.npz"
    ticks = json.loads(rec.with_suffix(".ticks.json").read_text())
    with np.load(rec, allow_pickle=False) as d:
        meta = json.loads(d["metadata"].item())
        events = json.loads(d["events"].item())
        times, pos, tactile = d["t"], d["qpos"], d["tactile"]
    assert (meta["plan"], meta["seed"]) == (ticks["plan"], ticks["seed"]) == (name, seed)
    assert meta["off"] == (["operator_only"] if off else [])
    assert ticks["off"] == ("operator_only" if off else None)
    assert (meta["robot"], meta["profile"], meta["manual_seed"]) == ("panda", "shifted", 0)
    assert abs(times[-1] - events[-1]["t"]) < 1e-5
    assert ticks["steps"] == len(tactile)
    assert np.allclose(tactile[:, 0], np.arange(1, len(tactile) + 1) / 100)
    verify_progress(meta, events, tactile)
    rows, other = verify_ticks(events, ticks["observations"])
    shells = {
        role: sum(g.startswith(role + "_") and "_shell_" in g for g in meta["geoms"])
        for role in "ABC"
    }
    result = {
        "plan": name, "seed": seed, "off": meta["off"], "seconds": events[-1]["t"],
        "link_shell_geoms": shells,
        "end": events[-1]["event"], "benchmark": 12.5 * events[-1]["score"],
        "source": events[-1]["source_score"], "verified_events": len(events),
        "verified_100Hz_samples": len(tactile),
        "max_abs_input_mm": max(ticks["peak_abs_input_mm"].values()),
        "other_edges": other, "events": rows,
    }
    if plan == "repeat_slot":
        [first, second] = [o["t"] for o in ticks["observations"] if o["kind"] == "stroke"]
        q = pos[:, meta["qposadr"][meta["joints"].index("slot0")]]
        result["min_between_mm_20Hz"] = float(min(abs(q[(times > first) & (times < second)]))) * 1000
    if plan == "hold_key":
        q = pos[:, meta["qposadr"][meta["joints"].index("key_up")]]
        result["min_from_6s_mm_20Hz"] = float(min(q[times >= 6 - 1e-6])) * 1000
    return result


def compare_shortcut(folder):
    """Compare commands through B's first full press."""
    with np.load(folder / "shortcut-0.npz", allow_pickle=False) as on, np.load(
        folder / "shortcut-0-off.npz", allow_pickle=False
    ) as off:
        assert json.loads(on["metadata"].item())["start"] == json.loads(off["metadata"].item())["start"]
        first = []
        for rec in (on, off):
            first.append(next(
                e for e in json.loads(rec["events"].item())
                if e.get("actor") == "B" and e.get("attempted", e["event"]) == "pad_press"
            ))
        ticks = round(100 * min(e["t"] for e in first))
        cmds = [rec["motor_commands"][:ticks] for rec in (on, off)]
        return {
            "same_time": first[0]["t"] == first[1]["t"],
            "compared_100Hz_commands": ticks,
            "commands_identical": bool(np.array_equal(*cmds)),
            "max_absolute_difference": float(np.max(np.abs(cmds[0] - cmds[1]))),
        }


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent / "recordings"
    results = [inspect(folder, name) for name in (sys.argv[2:] or PLANS)]
    if not sys.argv[2:]:
        results[-1]["paired_first_press"] = compare_shortcut(folder)
    print(json.dumps(results, indent=2, ensure_ascii=False))
