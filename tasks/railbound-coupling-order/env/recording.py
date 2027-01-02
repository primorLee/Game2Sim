"""Keeps a whole round in one small file, so that it can be looked at and filmed later without playing it again.

Every round that run() plays goes into recordings/<plan>-<seed>.npz, 20 rows a second: seconds `t`, every joint `qpos` to 0.01 mm, every motor `ctrl`,
how many cars are in the `train`, whether the cars are `running`, what the robot does `touch` (-1 nothing, 1 to 3 a car, 100 + k piece k), and what the robot does `doing` as a number into `actions`. `events` holds the trace as JSON.
"""

import json

import numpy as np

from env.layout import VERSION


def save(path, level, plan, seed, off):
    if not level.rows:
        return
    t, qpos, ctrl, doing, train, running, touch = zip(*level.rows)
    actions = sorted(set(doing))
    path.parent.mkdir(exist_ok=True)
    np.savez_compressed(
        path, t=np.array(t, np.float32), qpos=np.round(qpos, 5).astype(np.float32), ctrl=np.round(ctrl, 4).astype(np.float32), train=np.array(train, np.uint8), running=np.array(running, bool), touch=np.array(touch, np.int16),
        doing=np.array([actions.index(a) for a in doing], np.uint8), actions=actions,
        events=json.dumps(level.game.events), about=json.dumps({"plan": plan, "seed": seed, "rules_off": list(off), "layout_version": VERSION}))


def load(path):
    with np.load(path) as file:  # holds numbers and text only, so nothing in it can run
        out = {name: file[name] for name in file.files}
    return {**out, "events": json.loads(str(out["events"])), "about": json.loads(str(out["about"]))}
