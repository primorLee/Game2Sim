"""20 Hz snapshots, plus the final frame. Replay never runs the controller."""

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


class Recorder:
    def __init__(self, plan, seed, off, robot):
        self.path = (
            ROOT / "recordings" / f"{plan}{''.join('-' + k for k in off)}-{seed}.npz"
        )
        self.path.parent.mkdir(exist_ok=True)
        self.states = []
        self.contacts = []
        self.meta = dict(
            robot=json.loads((ROOT / "task.json").read_text())["robot"],
            plan=plan,
            seed=seed,
            rules_off=list(off),
            start=robot.start,
            camera_names=[
                "player",
                "scene",
                "parts",
                "action",
                "robot",
                "wrist",
                "B_wrist",
                "receiver",
                "handoff",
                "bars",
                "lift",
                "delivery",
            ],
            geoms=[
                robot.m.geom(i).name or robot.m.body(robot.m.geom_bodyid[i]).name
                for i in range(robot.m.ngeom)
            ],
        )

    def sample(self, robot, action):
        d = robot.d
        if self.states and self.states[-1][0] == d.time:
            return
        for c in d.contact:
            self.contacts.append((len(self.states), c.geom1, c.geom2, *c.pos, c.dist))
        self.states.append(
            (
                d.time,
                d.qpos.copy(),
                d.qvel.copy(),
                d.ctrl.copy(),
                action,
                robot.game.score,
                robot.game.view(),
                robot.held,
            )
        )

    def save(self, robot):
        self.meta["clock_hz"] = 20
        self.sample(robot, "end")
        self.meta.update(events=robot.game.events, reason=robot.game.reason)
        keys = ("time", "qpos", "qvel", "ctrl", "action", "score", "view", "held")
        np.savez_compressed(
            self.path,
            **{k: np.asarray(v) for k, v in zip(keys, zip(*self.states))},
            contacts=np.array(self.contacts, dtype=np.float32).reshape(-1, 7),
            meta=json.dumps(self.meta),
        )
