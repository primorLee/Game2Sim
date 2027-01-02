"""Native PhysX simulation. The only action writes are eight drive targets."""

import numpy as np
from omni.physx import get_physx_interface, get_physx_simulation_interface
from pxr import PhysicsSchemaTools, Usd, UsdUtils
from scipy.spatial.transform import Rotation

from env.detection import Detector
from env.gates import GATES, THRESHOLD, travel
from env.geometry import DT
from env.motion import HOME, TCP, measured
from env.skills import Skills
from env.stage import BODIES, KEYS, LINKS, ORES, build, tune


class Robot(Skills):
    def __init__(self, seed, game):
        self.game = game
        self.seed = seed
        self.stage = Usd.Stage.CreateInMemory()
        self.drives = build(self.stage, seed, game)
        tune(self.stage)
        self.sim = get_physx_simulation_interface()
        self.physx = get_physx_interface()
        self.cache = UsdUtils.StageCache.Get()
        self.steps = 0
        self.frames = []
        self.contacts = []
        self.held = []
        self.detector = Detector()
        self.action = "settle"
        self.q = HOME.copy()
        self.opening = 0.04
        self.stage_id = self.cache.Insert(self.stage)
        try:
            self.sim.attach_stage(self.stage_id.ToLongInt())
            self.wait(0.4)
            self.start = self.snapshot()
        except BaseException:
            self.close()
            raise

    def close(self):
        try:
            self.sim.detach_stage()
        finally:
            self.cache.Erase(self.stage_id)

    @property
    def done(self):
        return self.game.over or self.steps >= round(180 / DT)

    def read(self, path):
        data = self.physx.get_rigidbody_transformation(path)
        if not data["ret_val"]:
            raise RuntimeError(f"PhysX did not create {path}")
        x, y, z, w = data["rotation"]
        return [*data["position"], w, x, y, z]

    def snapshot(self):
        state = {
            k: getattr(self.game, k)
            for k in (
                "feed_open",
                "connected",
                "capacity",
                "deadline_seconds",
                "expired",
                "ingots",
                "plates",
                "smelter",
                "constructor",
                "tripped",
                "ore",
            )
        }
        poses = {path: self.read(path) for path in BODIES}
        return {
            "contacts": self.contacts,
            "held": self.held,
            "score": self.game.score,
            "joints": measured([poses[p] for p in LINKS]),
            "t": self.game.time,
            "action": self.action,
            "panel": state,
            "targets": [*self.q, self.opening, self.opening],
            "bodies": poses,
        }

    def rgb(self, view="sensor"):
        if view not in ("sensor", "wrist"):
            raise ValueError(view)
        from env.camera import snapshot_rgb

        before = self.snapshot()
        stage_before = self.sim.get_attached_stage()
        if stage_before != self.stage_id.ToLongInt():
            raise RuntimeError(
                f"Unexpected active PhysX stage before image: {stage_before}"
            )
        image = snapshot_rgb(self.seed, before, view)
        if (
            self.sim.get_attached_stage() != self.stage_id.ToLongInt()
            or self.snapshot()["bodies"] != before["bodies"]
        ):
            raise RuntimeError("Render changed the live PhysX stage or poses")
        return image

    def advance(self, q=None, opening=None):
        if self.done:
            return
        if q is not None:
            self.q = q.copy()
            for drive, v in zip(self.drives, np.degrees(q)):
                drive.Set(float(v))
        if opening is not None:
            self.opening = float(opening)
            for drive in self.drives[-2:]:
                drive.Set(self.opening)
        self.sim.simulate(DT, self.steps * DT)
        self.sim.fetch_results()
        reports = self.sim.get_contact_report()[0]
        path = PhysicsSchemaTools.intToSdfPath
        self.contacts = [
            sorted([str(path(h.actor0)), str(path(h.actor1))])
            for h in reports
            if h.num_contact_data
        ]
        self.held = [
            p for p in ORES if all(sorted([p, f]) in self.contacts for f in LINKS[-2:])
        ]
        self.steps += 1
        self.game.tick(DT)
        hand, left, right = [self.read(p) for p in LINKS[-3:]]
        tip = hand[:3] + Rotation.from_quat(hand[4:] + [hand[3]]).apply([0, 0, TCP])
        gap = np.linalg.norm(np.subtract(left[:3], right[:3]))
        for name, body in GATES.items():
            enabled = self.game.feed_open if name == "feed" else self.game.connected
            if enabled:
                continue
            n = sum(sorted([body, f]) in self.contacts for f in LINKS[-2:])
            self.detector.stroke(
                self.game, name, travel(name, self.read(body)[:3]), n, THRESHOLD
            )
        self.detector.observe(
            self.game,
            [self.read(p)[:3] for p in ORES],
            tip,
            gap,
            {k: self.read(p)[2] for k, p in KEYS.items()},
            [i for i, p in enumerate(ORES) if p in self.held],
            [
                k
                for k, p in KEYS.items()
                if any(
                    p in pair and (set(pair) & set(LINKS[-2:]))
                    for pair in self.contacts
                )
            ],
        )
        if self.steps % 1200 == 0 or self.done:
            print(
                f"t={self.game.time:.2f} action={self.action} held={self.held} delivered={self.game.loaded} plates={self.game.plates}",
                flush=True,
            )
        if self.steps % 12 == 0 or self.done:
            self.frames.append(self.snapshot())

    def pick_position(self, i):
        return self.read(ORES[i])[:2]
