"""A passive 20 Hz recorder. One atomic NPZ even if the driver raises."""

import json
import os
from dataclasses import asdict
from pathlib import Path

import mujoco as mj
import numpy as np

from .arm import MODEL
from .layout import DT, ITEMS
from .motion import Request
from .rules import DEADLINE

ROOT = Path(__file__).resolve().parents[1] / "recordings"


class Tape:
    def __init__(self, m, sensor, plan, seed, game):
        self.m = m
        self.game = game
        self.frames = []
        self.contacts = []
        self.offset = [0]
        name = (
            plan
            if isinstance(plan, str)
            else ("callback" if callable(plan) else "custom")
        )
        self.target = ROOT / f"{name}-{seed}-{'-'.join(sorted(game.off)) or 'on'}.npz"
        self.meta = {
            "seed": seed,
            "plan": name,
            "request": asdict(plan) if isinstance(plan, Request) else None,
            "robot": MODEL,
            "disabled": sorted(game.off),
            "dt": DT,
            "deadline": DEADLINE,
            "items": ITEMS,
            "bodies": [m.body(i).name for i in range(m.nbody)],
            "cameras": [m.camera(i).name for i in range(m.ncam)],
            "geom_owners": sensor.names,
        }
        self.force = np.empty(6)

    def frame(self, k, p, vel, d, action, touch, fingers, game):
        hands = [
            [
                int((item, s + "left_finger") in fingers)
                + 2 * int((item, s + "right_finger") in fingers)
                for s in "LR"
            ]
            for item in ITEMS
        ]
        self.frames.append(
            (
                k,
                p,
                vel,
                d.ctrl.copy(),
                action.copy(),
                d.xpos.copy(),
                d.xquat.copy(),
                d.cam_xpos.copy(),
                d.cam_xmat.copy(),
                [i in touch for i in ITEMS],
                np.array(hands, dtype="uint8"),
                [i in game.credit for i in ITEMS],
                len(game.events),
            )
        )
        for i, c in enumerate(d.contact):
            self.force.fill(0)
            if c.efc_address >= 0:
                mj.mj_contactForce(self.m, d, i, self.force)
            self.contacts.append(
                (c.geom[0], c.geom[1], *c.pos, c.dist, *self.force[:3], *c.frame)
            )
        self.offset.append(len(self.contacts))

    def save(self, result):
        self.target.parent.mkdir(exist_ok=True)
        self.meta.update(
            events=self.game.events, interrupted=result is None, summary=result
        )
        keys = [
            "k",
            "qpos",
            "qvel",
            "ctrl",
            "action",
            "xyz",
            "quat",
            "camera_pos",
            "camera_mat",
            "touch",
            "fingers",
            "credit",
            "event_count",
        ]
        fields = dict(zip(keys, zip(*self.frames)))
        tmp = self.target.with_suffix(f".{os.getpid()}.partial")
        with tmp.open("wb") as f:
            np.savez_compressed(
                f,
                meta=json.dumps(self.meta, sort_keys=True),
                **fields,
                offset=self.offset,
                contacts=np.asarray(self.contacts, dtype=np.float32).reshape(-1, 18),
            )
        tmp.replace(self.target)
