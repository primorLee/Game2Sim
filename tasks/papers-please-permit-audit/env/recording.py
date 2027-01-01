"""Keeps a whole round in one small file, so that it can be looked at and filmed later without playing it again.

Every round that run() plays goes into recordings/<plan>-<seed>.npz, 20 rows a second: seconds `t`, every joint `qpos`, every motor `ctrl`,
the number of travellers that have left `turn`, what the robot does `doing` as a number into `actions`, the `score`, and how many were judged `right`.
`marks` holds the ink on the passport of each row as JSON, and `events` the trace.
"""

import json

import numpy as np

from env.layout import VERSION


def save(path, level, plan, seed, off):
    if not level.rows:
        return
    t, qpos, ctrl, turn, marks, doing, score, right = zip(*level.rows)
    actions = sorted(set(doing))
    path.parent.mkdir(exist_ok=True)
    np.savez_compressed(
        path, t=np.array(t, np.float32), qpos=np.array(qpos, np.float32), ctrl=np.array(ctrl, np.float32), turn=np.array(turn, np.uint8), score=np.array(score, np.int16),
        right=np.array(right, np.uint8), doing=np.array([actions.index(a) for a in doing], np.uint8), actions=actions, marks=json.dumps(marks),
        events=json.dumps(level.game.events), about=json.dumps({"plan": plan, "seed": seed, "rules_off": list(off), "layout_version": VERSION}))


def load(path):
    with np.load(path) as file:  # holds numbers and text only, so nothing in it can run
        out = {name: file[name] for name in file.files}
    return {**out, **{name: json.loads(str(out[name])) for name in ("events", "about", "marks")}}
