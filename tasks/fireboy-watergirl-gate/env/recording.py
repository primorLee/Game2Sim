"""Keeps a whole round in one small file, so that it can be looked at and filmed later without playing it again.

Every round that run() plays goes into recordings/<plan>-<seed>.npz, 20 rows a second:

    t         seconds                         qpos      the position of every joint, in the order of the model
    ctrl      the target of every motor       score     gems in the bins
    contacts  0 or 1 for each name in `contact_names`. For a gem in fingers, 1 is red, 2 is blue, and 3 is both
    doing     what each robot does, as a number into `actions`
    events    the trace of the round as JSON, the same as in results/traces/
"""

import json

import numpy as np

from env.layout import COLOURS, VERSION


def save(path, level, plan, seed, off):
    if not level.rows:
        return
    t, qpos, ctrl, contacts, score, doing = zip(*level.rows)
    actions = sorted({name for pair in doing for name in pair})
    names = [f"{c} robot on gate" for c in COLOURS] + ["robot on robot"] + [f"{gem} in fingers" for gem in level.gem_body] + [f"{b} button down" for b in level.pressed]
    path.parent.mkdir(exist_ok=True)
    np.savez_compressed(
        path, t=np.array(t, np.float32), qpos=np.array(qpos, np.float32), ctrl=np.array(ctrl, np.float32), contacts=np.array(contacts, np.uint8),
        contact_names=names, score=np.array(score, np.uint8), doing=np.array([[actions.index(a) for a in pair] for pair in doing], np.uint8), actions=actions,
        events=json.dumps(level.game.events), about=json.dumps({"plan": plan, "seed": seed, "rules_off": list(off), "layout_version": VERSION}))


def load(path):
    with np.load(path) as file:  # holds numbers and text only, so nothing in it can run
        out = {name: file[name] for name in file.files}
    return {**out, "events": json.loads(str(out["events"])), "about": json.loads(str(out["about"]))}
