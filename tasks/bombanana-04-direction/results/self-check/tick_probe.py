"""Python 3.12+. Invoke one upstream --try trial and observe unmodified detector returns."""

import json
import os
from pathlib import Path
import runpy
import sys


def observe(_code, _offset, _result):
    # A read-only snapshot after poll() but before the next physics step or render.
    frame = sys._getframe(1).f_locals
    edges, d, game = frame["self"], frame["d"], frame["game"]
    t = round(float(d.time), 6)
    contacts = {}
    for a, b in d.contact.geom:
        for arm, obj in ((a, b), (b, a)):
            if arm in edges.actors and obj in edges.objects:
                pair = (d.model.geom(int(arm)).name, d.model.geom(int(obj)).name)
                contacts.setdefault(edges.objects[obj], set()).add(pair)
    recent.update({i: (t, sorted(pairs)) for i, pairs in contacts.items()})
    ticks["steps"] += 1
    events = [e for e in game.events[len_seen[0]:] if e["t"] == t]
    len_seen[0] = len(game.events)
    for i, (joint, addr) in enumerate(zip(edges.names, edges.q)):
        travel = float(d.qpos[addr]) * (1 if i == 0 else 1000)
        peak[joint] = max(peak.get(joint, 0), abs(travel))
        if i >= 2 and (i in active) != (i in edges.active):
            kind = "stroke" if i in edges.active else "rearmed"
        elif i == 0 and any(e["event"] == "lid_open" for e in events):
            kind = "lid_open"
        elif i == 1 and any(e["event"] in ("returned", "drift_limit")
                           or e.get("attempted") == "service_interference" for e in events):
            kind = "service"
        else:
            continue
        last, pairs = recent.get(i, (None, []))
        ticks["observations"].append({
            "t": t, "joint": joint, "kind": kind,
            "rad" if not i else "mm": round(travel, 6),
            "last_contact_s": last, "pairs": pairs,
            "events": [e["event"] for e in events],
        })
    active.clear()
    active.update(edges.active)
    for e in events:
        if e["event"] in ("prop_hit", "device_restored"):
            name = e["device"]
            ticks["observations"].append({
                "t": t, "joint": name + "_trip", "kind": e["event"],
                "mm": round(float(d.joint(name + "_trip").qpos[0]) * 1000, 6),
                "target_contact_s": round(float(edges.trips[name]), 6),
            })


if __name__ == "__main__":
    runner, task = map(Path, sys.argv[1:3])
    plan = sys.argv[sys.argv.index("--try") + 1]
    seed = int(sys.argv[sys.argv.index("--seeds") + 1])
    off = sys.argv[sys.argv.index("--off") + 1] if "--off" in sys.argv else None
    label = f"{plan}-{seed}" + ("-off" if off else "")
    dest = Path(os.environ["RECORDINGS"]) / (label + ".ticks.json")
    sys.path[:0] = [str(runner.resolve().parent), str(task.resolve())]
    from env.detect import Edges

    peak, recent, active, len_seen = {}, {}, set(), [0]
    ticks = {"plan": plan, "seed": seed, "off": off, "steps": 0, "observations": []}
    monitor = sys.monitoring
    tool, code = monitor.PROFILER_ID, Edges.poll.__code__
    monitor.use_tool_id(tool, "tick_probe")
    try:
        monitor.register_callback(tool, monitor.events.PY_RETURN, observe)
        monitor.set_local_events(tool, code, monitor.events.PY_RETURN)
        del sys.argv[0]
        runpy.run_path(str(runner), run_name="__main__")
    finally:
        monitor.set_local_events(tool, code, 0)
        monitor.register_callback(tool, monitor.events.PY_RETURN, None)
        monitor.free_tool_id(tool)
        ticks["peak_abs_input_mm"] = {
            k: round(v, 6) for k, v in peak.items() if k.startswith(("slot", "key_"))
        }
        dest.write_text(json.dumps(ticks, indent=2) + "\n")
