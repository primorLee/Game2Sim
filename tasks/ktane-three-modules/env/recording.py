"""Keeps a whole round in one small file, so that it can be looked at and filmed later without playing it again.

Every round that run() plays goes into recordings/<plan>-<seed>.npz, 20 rows a second: seconds `t`, every joint `qpos` (the soft wires too), every motor `ctrl`, what the
bomb shows `shown`, what the robot touches `touch`, and what the robot does `doing` as a number into `actions`. `events` holds the trace as JSON.

`shown`: minutes, tens, and seconds of the clock, strikes, the lights of Wires, Button, and Memory, the color of the strip (0 dark, 1 blue, 2 white, 3 yellow, 4 red), the display of
Memory and its four labels (0 dark), the stages solved, and 1 once it has exploded.
The bits of `touch`: 1 something that stands still, 2 itself, as closed fingers do, 4 the cutters, 8 a key of Memory, 16 the button, 32 the turntable or the bomb on it.
"""

import json

import numpy as np

from env.arms import this_robot
from env.layout import VERSION


def save(path, level, plan, seed, off):
    if not level.rows:
        return
    t, qpos, ctrl, shown, touch, doing = zip(*level.rows)
    actions = sorted(set(doing))
    path.parent.mkdir(exist_ok=True)
    np.savez_compressed(
        path, t=np.array(t, np.float32), qpos=np.array(qpos, np.float32), ctrl=np.array(ctrl, np.float32), shown=np.array(shown, np.uint8), touch=np.array(touch, np.uint8),
        doing=np.array([actions.index(a) for a in doing], np.uint8), actions=actions,
        events=json.dumps(level.game.events), about=json.dumps({"plan": plan, "seed": seed, "rules_off": list(off), "layout_version": VERSION, "robot": this_robot().name}))


def load(path):
    with np.load(path) as file:  # holds numbers and text only, so nothing in it can run
        out = {name: file[name] for name in file.files}
    return {**out, "events": json.loads(str(out["events"])), "about": json.loads(str(out["about"]))}
