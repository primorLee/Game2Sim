"""Plays trials again and writes the full recording of each: every joint and pose (qpos), the controls, the base, the
arm, the fingers, the pose of both connectors and of the sigil, the link caps, the lit lenses, the beams (from which lens
to which lens), the gate, the score, the round clock, the action in progress, what the hand holds, which bodies touch,
and every event, 20 times per second.

    python tools/record.py win 0-15          one recording per seed, into recordings/
    python tools/record.py lose 3 --off beams_blocked

Run it from the task folder with the Python that has MuJoCo. Recordings are large, so git ignores recordings/.
Each file ends with the outcome, which can be compared with results/trials.csv.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

TASK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK))

from env.trial import run  # noqa: E402

LENSES = ["emitter", "receiver1", "receiver2", "c0", "c1"]
MAX_PAIRS = 40
MAX_BEAMS = 6


def seeds(text):
    out = []
    for piece in text.split(","):
        a, _, b = piece.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def record_one(plan, seed, off):
    rows = {k: [] for k in ("t", "qpos", "ctrl", "base", "arm", "fingers", "item_pos", "caps", "lens_pos", "lit", "beams",
                            "gate_open", "score", "clock", "action", "held", "events_n", "contacts", "contacts_over")}
    last, meta_bodies, watched = {}, [], set()

    def take(task, sim):
        m, d, g = sim.model, sim.data, task.game
        if not meta_bodies:
            meta_bodies.extend(m.body(b).name for b in range(m.nbody))
            watched.update(b for b, n in enumerate(meta_bodies) if n.startswith(("arm/", "chassis", "connector", "sigil")))
        last["task"] = task
        names = task.names
        rows["t"].append(sim.t)
        rows["qpos"].append(d.qpos.copy())
        rows["ctrl"].append(d.ctrl.copy())
        rows["base"].append(sim.base_pose())
        rows["arm"].append(d.qpos[sim.arm_q].copy())
        rows["fingers"].append(d.qpos[sim.finger_q].copy())
        rows["item_pos"].append([sim.item_pos(n) for n in names + ["sigil"]])
        rows["caps"].append([sim.cap_depth(n) for n in names])
        rows["lens_pos"].append([sim.lens(n) for n in LENSES])
        rows["lit"].append([bool(g.lit(n)) if n != "emitter" else True for n in LENSES])
        beams = np.full((MAX_BEAMS, 2), -1, dtype=np.int16)
        pairs = [(s, t) for t, s in g.source.items()] + [(s, r) for r, s in g.feeds.items()]
        for k, (s, t) in enumerate(pairs[:MAX_BEAMS]):
            beams[k] = (LENSES.index(s), LENSES.index(t))
        rows["beams"].append(beams)
        rows["gate_open"].append(bool(g.gate_open))
        rows["score"].append(int(g.score))
        rows["clock"].append(g.seconds)
        rows["action"].append(task.skills.action)
        rows["held"].append([bool(task.grip[n].on) for n in names + ["sigil"]])
        rows["events_n"].append(len(g.events))    # events[:events_n] of the .json had happened by this frame
        touching = set()
        for c in d.contact[:d.ncon]:
            b1, b2 = sorted((int(m.geom_bodyid[c.geom[0]]), int(m.geom_bodyid[c.geom[1]])))
            if b1 in watched or b2 in watched:
                touching.add((b1, b2))
        cp = np.full((MAX_PAIRS, 2), -1, dtype=np.int16)
        for k, pair in enumerate(sorted(touching)[:MAX_PAIRS]):
            cp[k] = pair
        rows["contacts"].append(cp)
        rows["contacts_over"].append(max(0, len(touching) - MAX_PAIRS))

    told = run(plan, seed, tuple(off), record=take)
    if "task" in last and last["task"].sim.t > rows["t"][-1] + 1e-9:
        take(last["task"], last["task"].sim)   # the step that ended the round, which is seldom on the grid of 0.05 s
    over = int(max(rows["contacts_over"], default=0))
    sys.path.insert(0, str(TASK.parent.parent / "skills" / "game2sim" / "scripts"))
    import trials

    code = trials.code_of(TASK, trials.load_task(TASK))
    recorder = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:10]
    commit = trials.commit_of(TASK) or "no-git"
    changed = bool(trials.not_committed(TASK))
    out = TASK / "recordings"
    out.mkdir(exist_ok=True)
    name = f"{plan}{'-off-' + '-'.join(off) if off else ''}-{seed}"
    np.savez_compressed(out / f"{name}.npz", **{k: np.array(v) for k, v in rows.items()})
    meta = {"code": code, "recorder": recorder, "commit": commit, "uncommitted_changes": changed, "bodies": meta_bodies,
            "lenses": LENSES, "items": [f"c{k}" for k in range(len(told["start"]["connectors"]))] + ["sigil"],
            "plan": plan, "seed": seed, "rules_off": list(off), "completed": told["completed"], "timed_out": told["timed_out"],
            "seconds": told["seconds"], "source_score": told["source_score"], "benchmark_score": told["benchmark_score"],
            "contacts_over": over, "events": told["events"], "start": told["start"]}
    (out / f"{name}.json").write_text(json.dumps(meta, default=str, indent=1), encoding="utf-8")
    return name, told


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("plan")
    ask.add_argument("seeds", type=seeds)
    ask.add_argument("--off", nargs="*", default=[])
    a = ask.parse_args()
    for seed in a.seeds:
        name, told = record_one(a.plan, seed, a.off)
        end = told["events"][-1]["event"] if told["events"] else "none"
        print(f"{name}: completed {told['completed']}, timed out {told['timed_out']}, {told['seconds']:.1f} s, "
              f"benchmark {told['benchmark_score']}, ended by {end}", flush=True)


if __name__ == "__main__":
    main()
