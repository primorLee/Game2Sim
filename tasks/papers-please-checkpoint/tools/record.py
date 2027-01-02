"""Plays trials again and writes the full recording of each: every pose and joint, the gripper, every passport and
stamp (position and turn), what is held, which stamps each passport carries, which bodies touch (robot, passports,
stamps), the code version, the score, the credits, the citations, the shift clock, every event, and the action in
progress, 20 times per second.

    python tools/record.py win 0-15          one recording per seed, into recordings/
    python tools/record.py lose 3 --off expired_denied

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


def seeds(text):
    out = []
    for piece in text.split(","):
        a, _, b = piece.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


MAX_PAIRS = 40
BODIES, watched = [], set()


def record_one(plan, seed, off):
    import mujoco

    from env import layout as L
    from env import world as W

    model = mujoco.MjModel.from_xml_string(W.build(L.plan(seed)))
    BODIES[:] = [model.body(b).name for b in range(model.nbody)]
    watched.clear()
    watched.update(b for b in range(model.nbody) if BODIES[b].startswith(("arm/", "chassis", "passport", "stamp_")))
    rows = {k: [] for k in ("t", "qpos", "ctrl", "base", "arm", "fingers", "obj_pos", "obj_quat", "clock", "score", "credits",
                            "citations", "current", "marks", "action", "held", "events_n", "contacts", "contacts_over")}
    names = []

    last = {}

    def take(task, sim):
        last["task"] = task
        if not names:
            names.extend(task.names)
        d = sim.data
        hud = task.hud()
        rows["t"].append(sim.t)
        rows["qpos"].append(d.qpos.copy())
        rows["ctrl"].append(d.ctrl.copy())
        rows["base"].append(sim.base_pose())
        rows["arm"].append(d.qpos[sim.arm_q].copy())
        rows["fingers"].append(d.qpos[sim.finger_q].copy())
        rows["obj_pos"].append([sim.pos(n) for n in names])
        rows["obj_quat"].append([d.qpos[sim.obj_q[n] + 3:sim.obj_q[n] + 7].copy() for n in names])
        rows["clock"].append(task.game.seconds)
        rows["score"].append(hud["score"])
        rows["credits"].append(hud["credits"])
        rows["citations"].append(hud["citations"])
        rows["current"].append(-1 if hud["entrant_in_booth"] is None else hud["entrant_in_booth"])
        # which stamps each passport carries: 1 approve, 2 deny, 3 both
        rows["marks"].append([("approve" in task.game.stamps.get(e, ())) + 2 * ("deny" in task.game.stamps.get(e, ()))
                              for e in range(len(task.layout["entrants"]))])
        rows["action"].append(task.skills.action)
        rows["held"].append([bool(task.grip[n].on) for n in names])
        rows["events_n"].append(len(task.game.events))    # events[:events_n] of the .json had happened by this frame
        touching = set()                       # which bodies touch, for the robot, the passports, and the stamps, each pair once
        for c in d.contact[:d.ncon]:
            b1, b2 = sorted((int(sim.model.geom_bodyid[c.geom[0]]), int(sim.model.geom_bodyid[c.geom[1]])))
            if b1 in watched or b2 in watched:
                touching.add((b1, b2))
        pairs = np.full((MAX_PAIRS, 2), -1, dtype=np.int16)
        for k, pair in enumerate(sorted(touching)[:MAX_PAIRS]):
            pairs[k] = pair
        rows["contacts"].append(pairs)
        rows["contacts_over"].append(max(0, len(touching) - MAX_PAIRS))   # pairs that did not fit. Checked below

    told = run(plan, seed, tuple(off), record=take)
    if "task" in last and last["task"].sim.t > rows["t"][-1] + 1e-9:
        take(last["task"], last["task"].sim)   # the step that ended the round, which is seldom on the grid of 0.05 s
    over = int(max(rows["contacts_over"], default=0))
    if over:
        print(f"warning: up to {over} touching pairs did not fit into MAX_PAIRS = {MAX_PAIRS}. Raise it", file=sys.stderr)
    # the same hash of env/, policies/, and the settings of task.json as the column "code" of results/trials.csv,
    # plus a hash of this file, and the commit if git knows one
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
    meta = {"code": code, "recorder": recorder, "commit": commit, "uncommitted_changes": changed, "bodies": BODIES, "objects": names,
            "plan": plan, "seed": seed, "rules_off": off,
            "completed": told["completed"], "timed_out": told["timed_out"], "seconds": told["seconds"],
            "source_score": told["source_score"], "contacts_over": over, "events": told["events"], "start": told["start"]}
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
        print(f"{name}: completed {told['completed']}, timed out {told['timed_out']}, {told['seconds']:.1f} s, score {told['source_score']:.0f}, ended by {end}", flush=True)


if __name__ == "__main__":
    main()
