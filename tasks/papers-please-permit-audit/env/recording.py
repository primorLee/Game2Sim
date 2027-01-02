"""Keeps a whole round in one small file, so that it can be looked at and filmed later without playing it again.

Every round that run() plays goes into recordings/<plan>-<seed>.npz, 20 rows a second:

    t         seconds                                 qpos      the position of every joint, in the order of the model
    ctrl      the target of every motor               turn      travellers that have left
    score     credits                                 right     travellers who were judged right
    contacts  0 or 1 for each name in `contact_names`
    doing     what the robot does, as a number into `actions`
    marks     the ink on the passport, as JSON        events    the trace of the round as JSON, the same as in results/traces/

Positions are rounded to 0.01 mm and 0.00001 rad. That makes the file smaller, and no picture shows it.
"""

import json

import numpy as np

from env.layout import VERSION


def short(numbers):
    return np.round(np.array(numbers), 5).astype(np.float32)


def save(path, level, plan, seed, off):
    from env.world import CONTACTS

    if not level.rows:
        return
    contacts, t, qpos, ctrl, turn, marks, doing, score, right = zip(*level.rows)
    actions = sorted(set(doing))
    path.parent.mkdir(exist_ok=True)
    np.savez_compressed(
        path, t=np.array(t, np.float32), qpos=short(qpos), ctrl=short(ctrl), turn=np.array(turn, np.uint8), score=np.array(score, np.int16), right=np.array(right, np.uint8),
        contacts=np.array(contacts, np.uint8), contact_names=CONTACTS, doing=np.array([actions.index(a) for a in doing], np.uint8), actions=actions, marks=json.dumps(marks),
        events=json.dumps(level.game.events), about=json.dumps({"plan": plan, "seed": seed, "rules_off": list(off), "robot": level.kind.name, "pace": level.kind.pace, "layout_version": VERSION}))


def load(path):
    with np.load(path) as file:  # holds numbers and text only, so nothing in it can run
        out = {name: file[name] for name in file.files}
    return {**out, **{name: json.loads(str(out[name])) for name in ("events", "about", "marks")}}
