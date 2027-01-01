"""Measure contacts and support in the simulator. Poses are never set after reset."""

import gzip
import json
import os
from pathlib import Path

import mujoco as mj
import numpy as np

from .hearth import TRAY, Trial
from .layout import layout
from .rules import COOK, IDS, exclusive_slots


class End(Exception):
    pass


class Batch(Trial):
    def __init__(self, seed, game):
        super().__init__(seed)
        self.game = game
        self.seed = seed
        self.dx = layout(seed)["tray"]
        self.ids = {self.m.geom(n).id: i for i, n in enumerate(IDS)}
        self.names = [
            self.m.geom(j).name or self.m.body(self.m.geom_bodyid[j]).name
            for j in range(self.m.ngeom)
        ]
        self.tips_set = {self.names[j] for j in self.tips}
        self.bodies = [self.d.body(n) for n in IDS]
        self.in_transit = None
        self.snapshots = []
        self.record = os.getenv("RACK_TRACE")
        self.labels = {}

    def step(self, action, label="policy"):
        """Advance 10 ms from a complete Stretch actuator vector."""
        self.d.ctrl[:] = action
        mj.mj_step(self.m, self.d, nstep=5)
        self.observe(label)

    def sensors(self, rgb=False):
        """Only proprioception, score, elapsed time and optional slow onboard RGB."""
        data = {
            "t": self.game.ticks / 100,
            "score": self.game.score,
            "joints": self.d.qpos[:-35].copy(),
            "velocity": self.d.qvel[:-30].copy(),
        }
        data["controls"] = self.d.ctrl.copy()
        data["fingertips"] = self.tips_center().copy()
        if rgb:
            if self.camera is None:
                from .camera import Camera

                self.camera = Camera(self.m)
            data["rgb"] = self.camera.capture(self.m, self.d, self.states())
        return data

    def states(self):
        return [
            (
                "cooked"
                if self.game.edible(i)
                else "raw"
                if self.game.heat[i] < COOK[i]
                else "coal"
            )
            for i in range(5)
        ]

    def at(self, i):
        return self.bodies[i].xpos.copy()

    def observe(self, label):
        g = self.game
        g.ticks += 1
        assert abs(self.d.time - g.ticks / 100) < 1e-6
        c = [set() for _ in IDS]
        for a, b in self.d.contact.geom:
            if a in self.ids:
                c[self.ids[a]].add(self.names[b])
            if b in self.ids:
                c[self.ids[b]].add(self.names[a])
        self.contacts = c
        slots, trays, held = [], [], []
        for i, other in enumerate(c):
            slot = None
            tray = False
            if other:
                first = next(iter(other))
                if first.startswith("grate_") or len(other) > 1:
                    touched = {
                        int(s.split("_")[1]) for s in other if s.startswith("grate_")
                    }
                    if len(touched) == 1:
                        k = next(iter(touched))
                        x, y, z = self.bodies[i].xpos
                        if abs(x - 0.15 * k) < 0.066 and abs(y + 0.55) < 0.14:
                            slot = k
                if other == {"tray"}:
                    x, y, z = self.bodies[i].xpos
                    tray = (
                        abs(x + 0.75 - self.dx) < 0.219
                        and abs(y + 0.59) < 0.114
                        and abs(z - TRAY - 0.031) < 0.004
                        and np.linalg.norm(self.bodies[i].cvel) < 0.04
                    )
            slots.append(slot)
            trays.append(tray)
            held.append(other == self.tips_set and self.bodies[i].xpos[2] > 0.84)
        for i, slot in enumerate(exclusive_slots(slots)):
            g.sample(i, slot, trays[i], held[i])
        if self.in_transit is not None and c[self.in_transit] != self.tips_set:
            g.tell("lost_grip", self.in_transit, contacts=sorted(c[self.in_transit]))
            raise End
        if self.record and g.ticks % 5 == 0:
            self.labels[label] = len(self.snapshots)
            self.snapshots.append(
                {
                    "t": g.ticks / 100,
                    "phase": label,
                    "qpos": self.d.qpos.tolist(),
                    "ctrl": self.d.ctrl.tolist(),
                    "contact_pairs": self.d.contact.geom.tolist(),
                    "camera": self.d.cam("d435i_camera_rgb").xpos.tolist()
                    + self.d.cam("d435i_camera_rgb").xmat.tolist(),
                    "contacts": list(map(sorted, c)),
                    "heat": g.heat.copy(),
                    "states": self.states(),
                    "score": g.score,
                    "benchmark_score": 20 * g.score,
                }
            )
        if (g.score == 5 and label == "policy") or g.ticks >= 30000:
            raise End

    def result(self, start):
        g = self.game
        done = all(s >= 40 for s in g.settled)
        timeout = g.ticks >= 30000 and g.score < 5
        if timeout:
            reason = "simulator time limit"
        elif g.score == 5:
            reason = "five servings"
        elif not done:
            reason = g.events[-1]["event"] if g.events else "unfinished"
        else:
            reason = "coal on tray" if "coal" in self.states() else "raw food on tray"
        g.tell(
            "timeout" if timeout else "end",
            reason=reason,
            heat=[x / 100 for x in g.heat],
            settled=[x >= 40 for x in g.settled],
        )
        if self.record:
            with gzip.open(Path(self.record), "wt") as f:
                json.dump(
                    {
                        "seed": self.seed,
                        "start": start,
                        "frames": self.snapshots,
                        "labels": self.labels,
                        "events": g.events,
                    },
                    f,
                )
        return {
            "completed": done and g.score == 5,
            "timed_out": timeout,
            "seconds": g.ticks / 100,
            "source_score": g.score,
            "benchmark_score": 20 * g.score,
            "notes": reason,
            "start": start,
            "events": g.events,
        }

    def travel(self, label, x, y):
        self.move(
            label,
            max(1.30, abs(x - self.hold_x) / 0.093 + 0.94),
            x=x,
            y=y,
            height=1.056,
        )

    def transfer(self, i, to, wait_for=None):
        g = self.game
        key = IDS[i] + "_" + to
        x, y, z = self.at(i)
        self.travel(key + "_ready", x, y)
        if wait_for is not None:
            j, threshold = wait_for
            remain = threshold - g.heat[j] / 100
            if remain > 0:
                self.move(key + "_wait", remain)
        self.move(key + "_lower", 1.40, height=z + 0.139)
        self.move(key + "_close", 0.65, grip=0.002)
        self.move(key + "_lift", 1.40, height=1.056)
        if os.getenv("RACK_DEBUG"):
            print(
                key,
                g.ticks / 100,
                self.at(i).round(4),
                self.contacts[i],
                g.heat,
                flush=True,
            )
        if self.contacts[i] != self.tips_set or self.at(i)[2] < 0.84:
            g.tell("miss", i, contacts=sorted(self.contacts[i]))
            raise End
        g.tell("lift", i, from_xyz=[round(float(v), 4) for v in (x, y, z)])
        self.in_transit = i
        if to == "rack":
            tx, ty, tz = [0.15, 0, 0, 0.30, 0.15][i], -0.534, 0.941
        else:
            tx, ty, tz = (
                [-0.58, -0.75, -0.92, -0.58, -0.75][i] + self.dx,
                (-0.634 if i < 3 else -0.493),
                0.888,
            )
        self.travel(key + "_carry", tx, ty)
        self.in_transit = None
        self.move(key + "_place", 1.55, height=tz)
        self.move(key + "_release", 0.65, grip=0.023)
        self.move(key + "_clear", 1.35, height=1.056)
        ok = i in g.on_rack if to == "rack" else g.settled[i] >= 40
        g.tell(
            "placed" if ok else "misplaced",
            i,
            destination=to,
            contacts=sorted(self.contacts[i]),
        )
        if not ok:
            raise End
