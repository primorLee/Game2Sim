"""Measured states, not renders. Pack metre poses with <0.1 mm rounding for replay."""

import json
from pathlib import Path
import os
import numpy as np
from .layout import ROWS, LOOSE
from .detect import FIELDS, gap
from .robot import FINGERS


def delta(a):
    return np.diff(a, axis=0, prepend=np.zeros_like(a[:1]))


def pack(poses):
    xyz = np.asarray(poses, dtype=np.float64).copy()
    xyz[..., :3] *= 5000
    xyz[..., 3:] *= 32000
    if abs(xyz).max() > 32767:
        raise ValueError("outside recorded workspace")
    return delta(np.rint(xyz).astype("int16"))


class Record:
    def __init__(self, path, w, off):
        self.path = Path(path) if path else None
        self.off = list(off)
        self.frames = []
        self.inputs = []
        self.signals = []
        self.w = w
        self.touch = np.zeros((len(w.ids), len(FINGERS)))
        self.load = np.zeros((len(w.ids), 4))
        self.samples = 0
        self.actions = []
        self.last = -1
        self.grip_n = 0
        self.both_n = 0
        self.peak = [0.0] * len(w.ids)
        self.lift = None
        self.seated = None
        self.clear = None
        self.line_error = [0.0, 0.0]
        self.fork_force = 0.0
        self.slope = 0.0
        self.axle_error = [None, None]
        self.swing = [0.0, 0.0]
        self.sum_swing = [0.0, 0.0]
        self.num = [0, 0]
        self.snapshot(0)

    def action(self, name, **args):
        self.actions.append(dict(tick=self.w.n, action=name, **args))

    def append(self, row, game):
        w = self.w
        if self.path:
            self.signals.append(row)
        self.samples += 1
        support = 0
        for r, i in enumerate(w.ids):
            loads = [w.contact(f"Rig{i}/" + f, "grip" + str(i)) for f in FINGERS]
            support += int(min(loads[0], sum(loads[1:])) > 0.10)
            self.peak[r] = max(self.peak[r], max(loads))
            if self.path:
                self.touch[r] += loads
                self.load[r] += [
                    w.contact(f"Rig{i}/wheel{j}", "road") for j in range(4)
                ]
        x, y, l, r, free, gate, in_cart, touch, lost, seat, clear, illegal = row
        self.fork_force = max(
            self.fork_force,
            sum(
                f
                for (a, b), f in w.hits.items()
                if a == "cart" and ("fork" in b or "neck" in b)
            ),
        )
        if seat == 3 and self.seated is None:
            self.seated = w.n
        if seat == 3 and clear and self.clear is None:
            self.clear = w.n
        if min(l, r) > 270 and free:
            if self.lift is None:
                self.lift = w.n
            self.grip_n += 1
            self.slope = max(self.slope, abs(l - r))
            if support == 2:
                self.both_n += 1
            for j, target in enumerate(game.s["targets"][:2]):
                center = 0.5 * float(w.objects[1, 1] + w.objects[2, 1])
                if abs(center - target * 0.001) < 0.006:
                    swing = abs(float(w.objects[0, 1]) - center)
                    e = max(
                        abs(l - game.s["heights"][j]), abs(r - game.s["heights"][j])
                    )
                    self.axle_error[j] = min(
                        e, 1000 if self.axle_error[j] is None else self.axle_error[j]
                    )
                    self.num[j] += 1
                    self.swing[j] = max(self.swing[j], swing)
                    self.sum_swing[j] += swing * swing
            if w.n % 10 == 0:
                for i, side in enumerate(ROWS):
                    dist = gap(w.objects[0], w.objects[i + 1], side)
                    self.line_error[i] = max(
                        self.line_error[i], 1000 * dist - game.s["lines"][i]
                    )
        if w.n % round(0.05 / w.dt) == 0:
            self.snapshot(game.points)

    def snapshot(self, points):
        w = self.w
        if not self.path or self.last == w.n:
            return
        n = max(self.samples, 1)
        self.frames.append(
            (
                w.n,
                points,
                w.bodies,
                w.objects,
                w.slide,
                w.q,
                w.arm.get_dof_velocities().copy(),
                w.goal.copy(),
                w.vel.copy(),
                self.touch / n,
                self.load / n,
                w.effort.copy(),
            )
        )
        self.last = w.n
        self.samples = 0
        self.touch.fill(0)
        self.load.fill(0)

    def stats(self):
        return dict(
            lift_tick=self.lift,
            dock_tick=self.seated,
            release_tick=self.clear,
            cart_fork_peak_N=round(self.fork_force, 4),
            best_error_mm=self.axle_error,
            max_axle_delta_mm=self.slope,
            carry_ticks=self.grip_n,
            both_ticks=self.both_n,
            peak_N=[round(v, 3) for v in self.peak],
            max_excess_mm=[round(v, 3) for v in self.line_error],
            near_ticks=self.num,
            sway_mm=[round(v * 1000, 2) for v in self.swing],
            rms_mm=[
                round(1000 * (v / max(n, 1)) ** 0.5, 2)
                for v, n in zip(self.sum_swing, self.num)
            ],
        )

    def save(self, result):
        if not self.path:
            return
        self.snapshot(result["goals"])
        step, score, bodies, items, slide, q, v, pos, vel, touch, load, effort = zip(
            *self.frames
        )
        data = dict(
            step=np.array(step, "i4"),
            points=np.array(score, "u1"),
            links=pack(bodies),
            items=pack(items),
            slide=np.array(slide, "f4"),
            q=delta(np.array(q, "f4")),
            dq=np.array(v, "f2"),
            targets=delta(np.array(pos, "f4")),
            speeds=np.array(vel, "f2"),
            finger_N=np.array(touch, "f2"),
            wheel_N=np.array(load, "f2"),
            effort=np.array(effort, "f2"),
            ledger=delta(np.asarray(self.signals, "i2")),
            fields=FIELDS,
            ids=self.w.ids,
            dt=self.w.dt,
            names=self.w.links,
            dofs=self.w.dofs,
            objects=LOOSE,
            fingers=FINGERS,
            actions=json.dumps(self.actions, allow_nan=False),
            off=json.dumps(self.off),
            report=json.dumps(result, allow_nan=False),
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        partial = self.path.with_suffix(".part.npz")
        np.savez_compressed(partial, **data)
        os.replace(partial, self.path)
