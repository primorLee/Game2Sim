"""Measurements at 100 Hz and atomic recipe changes at the bench."""

import gzip
import json
import os

import mujoco as mj
import numpy as np

from .hearth import Trial
from .layout import FORGE, FORM, HALF, ITEMS, TOP, layout, park
from .rules import STABLE


class End(Exception):
    pass


class Forge(Trial):
    def __init__(self, seed, game):
        super().__init__(seed)
        self.seed = seed
        self.cfg = layout(seed)
        self.game = game
        self.bodies = {n: self.d.body(n) for n in ITEMS}
        self.owners = {
            j: n
            for n, b in self.bodies.items()
            for j in range(
                self.m.body(b.id).geomadr[0],
                self.m.body(b.id).geomadr[0] + self.m.body(b.id).geomnum[0],
            )
        }
        self.names = [
            self.m.geom(j).name or self.m.body(self.m.geom_bodyid[j]).name
            for j in range(self.m.ngeom)
        ]
        self.pads = {self.names[j] for j in self.tips}
        self.counts = {}
        self.in_transit = None
        self.record = None
        self.desk = set()
        self.debug = bool(os.getenv("SMITH_DEBUG"))
        self.joint_end = self.m.jnt_qposadr[self.m.joint(ITEMS[0] + "_joint").id]
        self.vel_end = self.m.jnt_dofadr[self.m.joint(ITEMS[0] + "_joint").id]

    def at(self, name):
        return self.bodies[name].xpos.copy()

    def install(self, n, xyz, active):
        """Used exclusively to despawn verified ingredients and create products."""
        body = self.bodies[n]
        self.m.body_gravcomp[body.id] = 0 if active else 1
        joint = self.d.joint(n + "_joint")
        joint.qpos[:] = [*xyz, 1, 0, 0, 0]
        joint.qvel[:] = 0
        self.counts.pop(n, None)
        self.desk.discard(n)

    def recipe(self, inputs, result):
        where = FORGE if len(inputs) == 1 else FORM
        for n in sorted(inputs):
            self.install(n, park(n), False)
        xyz = [where[0] + self.cfg["desk"], where[1], TOP + HALF[result][2] + 0.0004]
        self.install(result, xyz, True)
        mj.mj_forward(self.m, self.d)
        self.game.tell("created", item=result, position=xyz)

    def step(self, ctrl, phase="policy"):
        g = self.game
        if g.over:
            raise End
        self.d.ctrl[:] = ctrl
        mj.mj_step(self.m, self.d, nstep=5)
        g.ticks += 1
        assert abs(self.d.time - g.ticks / 100) < 1e-6
        contacts = {n: set() for n in ITEMS}
        for a, b in self.d.contact.geom:
            if a in self.owners:
                contacts[self.owners[a]].add(self.names[b])
            if b in self.owners:
                contacts[self.owners[b]].add(self.names[a])
        self.contacts = contacts
        desk = set()
        forge = set()
        output = set()
        for n in ITEMS:
            if n not in g.live:
                continue
            c = contacts[n]
            b = self.bodies[n]
            if c == self.pads and b.xpos[2] > 0.84:
                g.carry(n)
            support = next(iter(c)) if len(c) == 1 else None
            if support not in ("board", "tray", "output"):
                self.counts.pop(n, None)
                continue
            x, y, z = b.xpos
            if (
                abs(z - TOP - HALF[n][2]) > 0.004
                or np.linalg.norm(b.cvel) > 0.045
                or b.xmat[8] < 0.995
            ):
                self.counts.pop(n, None)
                continue
            old, count = self.counts.get(n, ("", 0))
            count = count + 1 if old == support else 1
            self.counts[n] = (support, count)
            if count < STABLE:
                continue
            if (
                support == "tray"
                and abs(x + 0.052 - self.cfg["desk"]) < 0.194
                and abs(y + 0.56) < 0.120
            ):
                desk.add(n)
                if (
                    abs(x - FORGE[0] - self.cfg["desk"]) < 0.042
                    and abs(y - FORGE[1]) < 0.046
                ):
                    forge.add(n)
            if (
                support == "output"
                and abs(x + 0.545 - self.cfg["output"]) < 0.194
                and abs(y + 0.56) < 0.11
            ):
                output.add(n)
        self.desk = desk
        if self.in_transit and contacts[self.in_transit] != self.pads:
            g.tell(
                "lost_grip",
                item=self.in_transit,
                contacts=sorted(contacts[self.in_transit]),
            )
            g.end("transport_failed")
        if g.ticks % 5 == 0:
            action = g.evaluate(desk, forge, output, self.tips_center()[2] > 0.88)
            if action:
                self.recipe(*action)
            g.tick()
            if self.record:
                self.labels[phase] = len(self.frames)
                self.frames.append(
                    {
                        "t": g.ticks / 100,
                        "phase": phase,
                        "qpos": self.d.qpos.tolist(),
                        "ctrl": self.d.ctrl.tolist(),
                        "camera": self.d.cam("d435i_camera_rgb").xpos.tolist()
                        + self.d.cam("d435i_camera_rgb").xmat.tolist(),
                        "contact_pairs": self.d.contact.geom.tolist(),
                        "contacts": {
                            k: sorted(v)
                            for k, v in contacts.items()
                            if v and k in g.live
                        },
                        "desk": sorted(self.desk),
                        "live": sorted(g.live),
                        "outputs": list(g.outputs),
                        "delivered": sorted(g.delivered),
                        "score": g.score,
                        "benchmark_score": g.benchmark,
                    }
                )
        if g.over:
            raise End

    def sensors(self, rgb=False):
        data = {
            "t": self.game.ticks / 100,
            "recipes": self.game.score,
            "joints": self.d.qpos[: self.joint_end].copy(),
            "velocity": self.d.qvel[: self.vel_end].copy(),
        }
        data["controls"] = self.d.ctrl.copy()
        data["fingertips"] = self.tips_center().copy()
        if rgb:
            if self.camera is None:
                from .camera import Camera

                self.camera = Camera(self.m)
            data["rgb"] = self.camera.capture(self.m, self.d, None)
        return data

    def result(self):
        g = self.game
        if self.record:
            with gzip.open(self.record, "wt") as f:
                json.dump(
                    {
                        "seed": self.seed,
                        "start": self.cfg,
                        "frames": self.frames,
                        "labels": self.labels,
                        "events": g.events,
                    },
                    f,
                )
        return {
            "completed": g.completed,
            "timed_out": g.timed_out,
            "seconds": g.ticks / 100,
            "source_score": g.score,
            "benchmark_score": g.benchmark,
            "start": self.cfg,
            "events": g.events,
            "notes": g.reason,
        }

    def travel(self, label, x, y):
        self.move(
            label,
            max(1.35, abs(x - self.hold_x) / 0.094 + 0.83),
            x=x,
            y=y,
            height=1.056,
        )

    def transfer(self, n, dest, target):
        g = self.game
        label = n + "_" + dest
        x, y, z = self.at(n)
        offset = 0.021 if n == "anvil" else 0
        self.travel(label + "_ready", x, y)
        self.move(label + "_down", 1.32, height=z + 0.139 + offset)
        self.move(label + "_close", 0.62, grip=0.002)
        self.move(label + "_lift", 1.36, height=1.056)
        if self.debug:
            print(
                label,
                g.ticks / 100,
                self.at(n).round(4),
                self.contacts[n],
                g.score,
                flush=True,
            )
        if self.contacts[n] != self.pads or self.at(n)[2] < 0.84:
            g.tell("miss", item=n, contacts=sorted(self.contacts[n]))
            g.end("missed_grasp")
            raise End
        g.tell(
            "lift",
            item=n,
            destination=dest,
            position=[round(float(v), 4) for v in (x, y, z)],
        )
        tx, ty = target
        if dest == "output":
            tx += self.cfg["output"]
        elif dest != "stock":
            tx += self.cfg["desk"]
        self.in_transit = n
        self.travel(label + "_carry", tx, ty)
        self.in_transit = None
        self.move(label + "_place", 1.44, height=TOP + HALF[n][2] + 0.147 + offset)
        self.move(label + "_release", 0.64, grip=0.023)
        self.move(label + "_clear", 1.31, height=1.056)
        if dest == "stock":
            ok = (
                self.counts.get(n, ("", 0))[0] == "board"
                and self.counts[n][1] >= STABLE
            )
        elif dest == "output":
            ok = n in g.delivered
        elif dest == "forge":
            ok = n in g.consumed
        else:
            ok = n in g.consumed or n in self.desk
        g.tell("placed" if ok else "misplaced", item=n, destination=dest)
        if not ok:
            if self.debug:
                print(self.at(n), self.contacts[n], self.desk, self.counts, flush=True)
            g.end("placement_failed")
            raise End
