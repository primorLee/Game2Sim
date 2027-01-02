"""Portable 20 Hz recordings. Per-frame poses, joints, controls, contacts and score."""

import json
from pathlib import Path

import mujoco as mj
import numpy as np

from env.views import VIEWS, cameras


class Recorder:
    def __init__(self, model, setup, rate=20):
        self.m, self.setup, self.rate = model, setup, rate
        self.values, self.pairs, self.actions = [], [], []
        self.offsets = [0]
        self.codes = []
        self.event_idx = 0
        self.held = set()
        self.holds, self.cameras = [], []

    def add(self, d, game, action, force=False):
        if not force and len(self.values) > game.seconds * self.rate + 1e-8:
            return
        if force and self.values and abs(self.values[-1][0] - game.seconds) < 1.0e-8:
            return
        if action not in self.codes:
            self.codes.append(action)
        self.actions.append(self.codes.index(action))
        for event in game.events[self.event_idx :]:
            if event["event"] == "grasp":
                self.held.add(event["item"])
            if event["event"] == "release":
                self.held.discard(event["item"])
        self.event_idx = len(game.events)
        self.holds.append([i in self.held for i in range(len(self.setup["stock"]))])
        self.cameras.append(cameras(d.xpos, d.xquat))
        self.values.append(
            (
                game.seconds,
                game.score,
                d.qpos.copy(),
                d.qvel.copy(),
                d.ctrl.copy(),
                d.xpos.copy(),
                d.xquat.copy(),
                d.site_xpos[0].copy(),
            )
        )
        if d.ncon:
            self.pairs.append(d.contact.geom.copy())
        self.offsets.append(self.offsets[-1] + d.ncon)

    def save(self, path, game, condition, seed):
        path = Path(path)
        path.parent.mkdir(exist_ok=True, parents=True)
        info = dict(
            version=2,
            views=VIEWS,
            condition=condition,
            seed=seed,
            setup=self.setup,
            off=sorted(game.off),
            events=game.events,
            actions=self.codes,
            bodies=[self.m.body(i).name for i in range(self.m.nbody)],
            geoms=[self.m.geom(i).name or self.m.body(g).name for i, g in enumerate(self.m.geom_bodyid)],
            completed=game.completed,
            timed_out=game.timed_out,
            engine=mj.__version__,
            timestep=self.m.opt.timestep,
            hz=self.rate,
        )
        arrays = dict(
            zip(
                ("t", "score", "qpos", "qvel", "ctrl", "xpos", "xquat", "tcp"),
                (np.asarray(values, dtype=np.float32) for values in zip(*self.values)),
            )
        )
        pairs = np.concatenate(self.pairs) if self.pairs else np.empty((0, 2))
        partial = path.with_suffix(".pending")
        with partial.open("wb") as file:
            np.savez_compressed(
                file,
                **arrays,
                info=json.dumps(info, separators=(",", ":")),
                actions=np.array(self.actions, dtype=np.uint16),
                contact_offsets=np.asarray(self.offsets, dtype=np.int32),
                contacts=pairs.astype(np.int16),
                held=np.asarray(self.holds, dtype=bool),
                cameras=np.asarray(self.cameras, dtype=np.float32),
            )
        partial.replace(path)
