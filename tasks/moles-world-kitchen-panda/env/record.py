"""Writes the whole state of a trial 20 times per second, so that films and maps can be made later without playing again."""

import json
from pathlib import Path

import numpy as np

FOLDER = Path(__file__).resolve().parent.parent / "recordings"  # git ignores this name
EVERY = 5  # control steps, which is 0.05 s
LAMPS = (None, "raw", "warm", "cold")


class Recorder:
    def __init__(self, world, name, more=None):
        self.world, self.name, self.count, self.more = world, name, 0, more
        self.rows = {key: [] for key in ("t", "qpos", "qvel", "ctrl", "score", "lamps", "touched", "contacts", "unwanted", "job")}

    def __call__(self, world):
        if self.count % EVERY == 0:
            self.take()
        self.count += 1
        if self.more:
            self.more(world)

    def take(self):
        w, row = self.world, self.rows
        row["t"].append(w.game.seconds)
        row["qpos"].append(w.d.qpos.astype(np.float32))
        row["qvel"].append(w.d.qvel.astype(np.float32))
        row["ctrl"].append(w.d.ctrl.astype(np.float32))  # the action: where each joint is told to go
        row["score"].append(w.game.score)
        row["lamps"].append([LAMPS.index(state) for state in w.lamps()])
        row["touched"].append(w.touched)  # the pots that the robot touches
        row["contacts"].append(w.d.ncon)
        row["unwanted"].append(w.bumps)
        row["job"].append(w.job)

    def save(self, **facts):
        self.take()
        w = self.world
        FOLDER.mkdir(exist_ok=True)
        joints = [w.m.joint(k).name or w.m.body(w.m.jnt_bodyid[k]).name for k in range(w.m.njnt)]
        about = {**facts, "layout": w.lay, "joints": joints, "actuators": [w.m.actuator(k).name for k in range(w.m.nu)],
                 "lamps": LAMPS, "events": w.game.events, "completed": w.game.completed, "timed_out": w.game.timed_out}
        path = FOLDER / f"{self.name}.npz"
        np.savez_compressed(path, about=json.dumps(about), **{key: np.array(value) for key, value in self.rows.items()})
        return path
