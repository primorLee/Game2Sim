"""Force-limited servo control. Only reset sets poses. No grasp welds or teleports."""

import gzip
import json
from pathlib import Path
import mujoco as mj
from env.variation import configure
import numpy as np
from env.scene import xml, RADIUS, AXES
from env.detect import Bays
from env.rules import N


class Robot:
    def __init__(self, game, seed, plan):
        self.game = game
        self.m = mj.MjModel.from_xml_string(xml(game.books, seed))
        self.variation = configure(self.m, seed)
        self.d = mj.MjData(self.m)
        self.jids = [self.m.joint(k).id for k in AXES]
        self.qidx = self.m.jnt_qposadr[self.jids]
        self.command = np.array([0, 0.13, 0.115, 0.037, 0.037])
        self.limits = self.m.jnt_range[self.jids].copy()
        self.limits[0] = [-0.335, 0.335]  # bench workspace, no physical rail
        self.d.qpos[self.qidx] = self.command
        lift = self.m.body("lift").id
        self.feed_z = self.m.body_subtreemass[lift] * 9.81 / 4500
        self.base = self.m.body("base").id
        self.d.ctrl[4:] = self.command[1:]
        self.d.ctrl[5] += self.feed_z
        self.offset = self.m.nq - 7 * N
        self.voffset = self.m.nv - 6 * N
        self.pad_force = [0.0, 0.0]
        self.floor = self.m.geom("floor").id
        self.wheels = {self.m.geom(f"tire{i}").id for i in range(4)}
        self.axles = [self.m.joint(f"axle{i}").dofadr[0] for i in range(4)]
        self.loaded = 0
        mj.mj_step(self.m, self.d, nstep=250)
        self.start = self.d.qpos.round(3).tolist()
        self.table = self.m.geom("table").id
        self.covers = {self.m.geom(f"cover{i}").id: i for i in range(N)}
        self.pads = [self.m.geom(k + "pad").id for k in ("left", "right")]
        self.detect_forces = np.zeros(6)
        self.clock = 0
        self.held = []
        self.bays = Bays()
        self.camera = None
        self.survey = None
        self.action = "reset"
        self.event_idx = 0
        folder = Path(__file__).resolve().parents[1] / "recordings"
        folder.mkdir(exist_ok=True)
        suffix = "".join("-off-" + r for r in sorted(game.off))
        self.log = gzip.open(folder / f"{plan}-{seed}{suffix}.jsonl.gz", "wt")
        self.game.tell("conditions", **self.variation)
        self.detect()
        self.record()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if exc[0] is not None:
            self.game.tell("interrupted", kind=exc[0].__name__)
            self.record()
        self.log.close()
        if self.camera is not None:
            self.camera.close()
        if self.survey is not None:
            self.survey.close()

    def observe(self):
        """Camera-only input for an external policy. Thinking time pauses the simulation."""
        if self.camera is None:
            self.camera = mj.Renderer(self.m, height=360, width=480)
        images = {}
        if self.survey is None:
            self.survey = mj.Renderer(self.m, height=720, width=960)
        mj.mj_forward(self.m, self.d)
        self.survey.update_scene(self.d, camera="survey")
        images["survey"] = self.survey.render()
        for name in ("bench", "hand"):
            self.camera.update_scene(self.d, camera=name)
            images[name] = self.camera.render()
        self.game.tell("observation")
        self.record()
        return images

    def record(self):
        d, g = self.d, self.game
        row = dict(
            t=g.seconds,
            q=d.qpos.round(7).tolist(),
            v=d.qvel.round(6).tolist(),
            u=d.ctrl.round(6).tolist(),
            contacts=d.contact.geom.tolist(),
            held=self.held,
            slots=g.slots,
            events=g.events[self.event_idx :],
            score=g.score,
            action=self.action,
        )
        row.update(
            command=self.command.round(6).tolist(),
            force_N=[round(x, 3) for x in self.pad_force],
            axle_Nm=d.actuator_force[:4].round(5).tolist(),
            grounded=self.loaded,
            book_offset=self.offset,
            tilt_deg=round(
                float(np.degrees(np.arccos(np.clip(d.xmat[self.base, 8], -1.0, 1.0)))),
                5,
            ),
            lateral_mm=round(float(1000 * (d.geom("chassis").xpos[1] - 0.36)), 5),
            height_m=round(float(d.geom("chassis").xpos[2] + 0.34), 6),
            poses=d.xpos.round(6).tolist(),
            rotations=d.xquat.round(6).tolist(),
            camera_pos=d.cam_xpos.round(6).tolist(),
            camera_axes=d.cam_xmat.round(6).tolist(),
        )
        self.log.write(json.dumps(row, separators=(",", ":")) + "\n")
        self.event_idx = len(g.events)

    def detect(self):
        d = self.d
        support, touch = set(), set()
        pads = {p: set() for p in self.pads}
        self.pad_force = [0.0, 0.0]
        grounded = set()
        for contact, (a, b) in enumerate(d.contact.geom.tolist()):
            if a == self.floor and b in self.wheels:
                grounded.add(b)
            if b == self.floor and a in self.wheels:
                grounded.add(a)
            if b in self.covers:
                a, b = b, a
            if a in self.covers:
                if b == self.table:
                    support.add(self.covers[a])
                if b in self.pads:
                    touch.add(self.covers[a])
                    pads[b].add(self.covers[a])
                    mj.mj_contactForce(self.m, d, contact, self.detect_forces)
                    self.pad_force[self.pads.index(b)] += float(self.detect_forces[0])
        self.loaded = len(grounded)
        self.held = sorted(set.intersection(*pads.values()))
        poses = []
        for i in range(N):
            x, y, z, w, rx, ry, rz = d.qpos[
                self.offset + 7 * i : self.offset + 7 * (i + 1)
            ]
            v = d.qvel[self.voffset + 6 * i : self.voffset + 6 * (i + 1)]
            poses.append(
                (
                    x,
                    y,
                    z,
                    max(abs(w), abs(rz)) > 0.9997,
                    float(v[:3] @ v[:3]) ** 0.5,
                    float(v[3:] @ v[3:]) ** 0.5,
                )
            )
        self.game.update(self.bays.sample(self.game.seconds, poses, support, touch))

    def step(self, feedforward=0.0):
        # Wheel torques are the only source of longitudinal propulsion.
        error = self.command[0] - self.d.qpos[self.qidx[0]]
        rotation = self.d.xmat[self.base].reshape(3, 3)
        error += rotation[1, 0] * self.command[1]
        speed = feedforward + 12.0 * error
        correction = np.clip(3.8 * rotation[1, 0] + 0.11 * self.d.qvel[5], -0.09, 0.09)
        self.d.ctrl[:2] = (speed - correction) / RADIUS
        self.d.ctrl[2:4] = (speed + correction) / RADIUS
        # Approximate the motor torque/speed curve, including the gear train.
        cap = 0.28 * np.maximum(0.0, 1.0 - np.abs(self.d.qvel[self.axles]) / 18.85)
        self.m.actuator_forcerange[:4, 0] = -cap
        self.m.actuator_forcerange[:4, 1] = cap
        self.d.ctrl[4:] = self.command[1:]
        self.d.ctrl[4] -= self.d.qpos[1]
        self.d.ctrl[5] += (
            self.feed_z - self.d.qpos[2] - rotation[2, 1] * self.command[1]
        )
        mj.mj_step(self.m, self.d, nstep=5)
        self.clock += 1
        self.game.tick(self.clock / 100)
        self.detect()
        if self.game.over:
            raise TimeoutError
        if self.clock % 5 == 0:
            self.record()

    def wait(self, seconds):
        for _ in range(round(seconds * 100)):
            self.step()

    def move(self, action, x=None, y=None, z=None, gap=None):
        start = self.command.copy()
        end = np.array(
            [a if b is None else b for a, b in zip(start, [x, y, z, gap, gap])]
        )
        if (
            not np.isfinite(end).all()
            or np.any(end < self.limits[:, 0])
            or np.any(end > self.limits[:, 1])
        ):
            raise ValueError("outside actuator envelope")
        self.action = action
        delta = abs(end - start)
        # Cubic speed ramps with zero endpoint velocity, bounded acceleration.
        duration = max(
            0.14,
            1.5 * max(delta / [0.40, 0.34, 0.30, 0.12, 0.12]),
            np.sqrt(6 * max(delta / [1.3, 2.0, 3.0, 4.0, 4.0])),
        )
        steps = int(np.ceil(100 * duration))
        self.game.tell(action, target=end.round(4).tolist())
        for i in range(1, steps + 1):
            s = i / steps
            self.command[:] = start + (end - start) * s * s * (3 - 2 * s)
            self.step((end[0] - start[0]) * 6 * s * (1 - s) / (steps * 0.01))
        self.wait(0.16)

    def transfer(self, x, y, dx, dy):
        self.move("drive", x=x, y=y)
        self.move("lower", z=0.001)
        self.move("grasp", gap=0.008)
        if min(self.pad_force) < 1.0:
            self.game.tell("grip_missed")
            self.move("release", gap=0.037)
            self.move("retract", z=0.115)
            return
        self.game.tell("pinch", forces=[round(x, 1) for x in self.pad_force])
        self.move("lift", z=0.115)
        if min(self.pad_force) < 1.0:
            self.game.tell("lost_during_lift")
            self.move("release", gap=0.037)
            return
        self.move("carry", x=dx, y=dy)
        self.move("place", z=0.001)
        if abs(self.d.qpos[self.qidx[2]] - 0.001) > 0.003:
            self.game.tell("blocked_descent")
            return
        self.move("release", gap=0.037)
        self.move("retract", z=0.115)
