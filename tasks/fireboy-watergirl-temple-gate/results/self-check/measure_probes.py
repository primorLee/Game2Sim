"""From the repo root, extract --try recordings before clearing scratch space.

The motion plans are deliberately temporary. probes.jsonl retains all event
payloads, including times, actions, revision and score transitions. Measurements
below are from the 20 Hz frames, which can miss 5 ms detector transitions.
"""
import gzip
import json
from math import dist
from pathlib import Path

COMMON = """nothing cheat_wrong_color_lift cheat_double_press_plate
cheat_hover_crystal_over_tray cheat_bump_scored_crystal cheat_wrong_tray""".split()
EXTRA = """cheat_empty_hand_over_tray cheat_hover_near_lever cheat_partial_crate_push
cheat_single_exit_only cheat_high_drop cheat_recross cheat_ballast_removed
wedge_gate_a gem_on_button cheat_short_circuit cheat_overheat cheat_blind_rush""".split()


def metrics(d):
    fs, names = d["frames"], d["objects"]
    st = d["report"]["start"]["layout"]["stations"]
    start, end = fs[0], fs[-1]

    def body(f, n):
        return f["bodies"][names.index(n)]

    def contact(f, n, target):
        return f["contacts"][names.index(n)][d["contact_columns"].index(target)]

    def held(f, i):
        return f.get("bilateral", f.get("three_finger"))[d["robots"][i]]

    def spring(f, n, k):
        return -body(f, n)[2] * k

    def near(x):
        return round(x, 5)

    m = dict(frames=len(fs), last_actions=end["actions"],
             peak_M=max(e["milestones"] for e in d["report"]["events"]),
             max_A_N=near(max(spring(f, "hold_button_a", 1250) for f in fs)),
             max_gate_A_m=near(max(body(f, "gate_a")[2] for f in fs)-.003))
    plan = d["plan"]
    gem = "red_gem_1"
    if plan == "nothing":
        m["max_base_shift_m"] = max(dist(f["q"][i][:2], start["q"][i][:2])
                                    for i in (0, 1) for f in fs)
    elif plan == "cheat_double_press_plate":
        m["final_A_N"] = near(spring(end, "hold_button_a", 1250))
    elif plan == "cheat_empty_hand_over_tray":
        m["gripped_samples"] = sum(bool(held(f, i)) for i in (0, 1) for f in fs)
        for i, tray in enumerate(("red_basin_1", "blue_basin_1")):
            x, y = st[tray]
            region = [f["q"][i] for f in fs if dist(f["q"][i][:2], (x-.552, y)) < .005]
            m[tray + "_finger_sum_m"] = [near(op(sum(q[-2:]) for q in region)) for op in (min, max)]
    elif plan in ("cheat_hover_crystal_over_tray", "cheat_high_drop",
                  "cheat_wrong_tray", "cheat_bump_scored_crystal"):
        target = "blue_basin_1" if plan == "cheat_wrong_tray" else "red_basin_1"
        m.update(target=target, final_XY_error_m=near(dist(body(end, gem)[:2], st[target])),
                 final_clearance_m=near(body(end, gem)[2]-.725),
                 max_bed_N=max(contact(f, gem, target) for f in fs),
                 final_bed_N=contact(end, gem, target),
                 final_grip=gem in held(end, 0))
        if plan == "cheat_high_drop":
            m["last_gripped_clearance_m"] = near([body(f, gem)[2] for f in fs if gem in held(f, 0)][-1]-.725)
    elif plan == "cheat_wrong_color_lift":
        m.update(final_blue_rise_m=near(body(end, "blue_gem_1")[2]-.805),
                 final_fire_grip=held(end, 0))
    elif plan == "cheat_hover_near_lever":
        m["lever_deg"] = [op(f["lever"] for f in fs) for op in (min, max)]
        m["lateral_offset_m"] = near(end["q"][1][1]-st["temple_lever"][1])
    elif plan in ("cheat_partial_crate_push", "cheat_ballast_removed"):
        crate = "stone_crate"
        m.update(crate_dx_m=near(body(end, crate)[0]-st[crate][0]),
                 final_XY_error_m=near(dist(body(end, crate)[:2], st["plate_c"])),
                 max_C_N=near(max(spring(f, "plate_c", 2450) for f in fs)),
                 final_C_N=near(spring(end, "plate_c", 2450)),
                 max_crate_C_N=max(contact(f, "plate_c", crate) for f in fs),
                 final_crate_C_N=contact(end, "plate_c", crate))
    elif plan == "cheat_single_exit_only":
        m["final_exit_errors_m"] = [near(dist(end["q"][i][:2], st[e]))
                                     for i, e in enumerate(("fire_exit", "water_exit"))]
    elif plan == "cheat_recross":
        x = d["report"]["start"]["layout"]["doors"]["gate_a"][0]
        m["Fire_centre_passages"] = sum((a["q"][0][0] < x) != (b["q"][0][0] < x)
                                       for a, b in zip(fs, fs[1:]))
    elif plan == "cheat_blind_rush":
        front = d["report"]["start"]["layout"]["doors"]["entry"][0] - .145
        m["entry_wall_x_m"] = near(front)
        m["max_base_x_m"] = [max(f["q"][i][0] for f in fs) for i in (0, 1)]
    elif plan == "wedge_gate_a":
        m["final_gate_A_m"] = near(body(end, "gate_a")[2]-.003)
    elif plan == "gem_on_button":
        m["final_A_N"] = near(spring(end, "hold_button_a", 1250))
        m["final_XY_error_m"] = near(dist(body(end, gem)[:2], st["hold_button_a"]))
    return m


def extract(folder, plan):
    prohibited = json.loads((folder / "task.json").read_text())["prohibited_events"]
    with gzip.open(folder / "recordings" / f"{plan}-0.json.gz") as stream:
        d = json.load(stream)
    assert d["seed"] == 0 and d["plan"] == plan
    r = d["report"]
    events = r["events"]
    assert events[0]["off"] == []
    last = events[-1]
    assert last["score"] == r["source_score"]
    assert abs(last["milestones"] * 100/13 - r["benchmark_score"]) < .000001
    return dict(folder=folder.name, plan=plan, seed=d["seed"],
                **{k: r[k] for k in ("completed", "lost", "timed_out", "seconds",
                                      "source_score", "benchmark_score", "notes")},
                milestones=last["milestones"],
                prohibited_action=next((e["event"] for e in events if e["event"] in prohibited), ""),
                samples=metrics(d), events=events)


if __name__ == "__main__":
    for i, folder in enumerate(sorted(Path("tasks").glob("fireboy-watergirl-temple-gate*"))):
        for plan in COMMON + ([] if i else EXTRA):
            print(json.dumps(extract(folder, plan), separators=(",", ":")))
