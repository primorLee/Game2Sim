"""State samples, full event log and contact geom IDs, safe to load without pickle."""

import json
from pathlib import Path

import numpy as np


class Record:
    def __init__(self):
        self.frames = []
        self.pairs = []
        self.offset = [0]

    def add(self, d, game, label, touch_body):
        self.frames.append(
            (
                round(d.time, 4),
                d.qpos.copy(),
                d.qvel.copy(),
                d.ctrl.copy(),
                d.cam_xpos.copy(),
                d.cam_xmat.copy(),
                label,
                touch_body,
                game.penalty,
                game.last or (0, 0),
                sum(1 << (n - 1) for n in game.open),
            )
        )
        self.pairs.append(d.contact.geom.copy())
        self.offset.append(self.offset[-1] + d.ncon)

    def save(self, path, events):
        path = Path(path)
        path.parent.mkdir(exist_ok=True, parents=True)
        names = (
            "time",
            "qpos",
            "qvel",
            "ctrl",
            "cam_pos",
            "cam_rot",
            "action",
            "touch_body",
            "penalty",
            "dice",
            "mask",
        )
        data = {}
        for k, v in zip(names, zip(*self.frames)):
            a = np.array(v)
            data[k] = a.astype("f4") if a.dtype.kind == "f" else a
        np.savez_compressed(
            path,
            **data,
            offsets=self.offset,
            pairs=np.concatenate(self.pairs).astype("i2"),
            events=json.dumps(events),
        )
