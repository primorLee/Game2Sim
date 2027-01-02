"""20 Hz records from live trials. Arrays contain no pickled objects."""

import json
import os
from pathlib import Path

import mujoco as mj
import numpy as np

SCALE = 1_000_000
SCHEMA = 2


def pack(x):
    """Micrometres or microradians. Keep each channel adjacent for compression."""
    a = np.asarray(x)
    if not np.isfinite(a).all() or np.abs(a).max(initial=0) >= 2147:
        raise ValueError("Frame data out of range")
    return np.rint(a * SCALE).astype(np.int32).T


def decode(s):
    return json.loads(bytes(s).decode())


def encode(s):
    return np.frombuffer(
        json.dumps(s, separators=(",", ":"), allow_nan=False).encode(), dtype=np.uint8
    )


class Recorder:
    def __init__(self, s, directory, plan, off):
        directory.mkdir(parents=True, exist_ok=True)
        suffix = "_rule_off" if off else ""
        if not plan.isidentifier():
            raise ValueError("Use a policy function name")
        self.path = directory / f"{plan}{suffix}-{s.seed}.npz"
        m = s.m
        self.meta = {
            "schema": SCHEMA,
            "scale": SCALE,
            "robot": s.key,
            "seed": s.seed,
            "plan": plan,
            "off": sorted(off),
            "model": mj.__version__,
            "objects": list(s.bodies),
            "views": s.views,
            "body": [m.body(i).name for i in range(m.nbody)],
            "joint": [m.joint(i).name for i in range(m.njnt)],
            "geom": [m.geom(i).name for i in range(m.ngeom)],
            "geom_body": m.geom_bodyid.tolist(),
            "camera": [m.camera(i).name for i in range(m.ncam)],
            "fovy": m.cam_fovy.tolist(),
            "actuator": [m.actuator(i).name for i in range(m.nu)],
            "bounds": m.actuator_ctrlrange.tolist(),
            "pads": [sorted(side) for side in s.robot.sides],
        }
        self.rows = []
        self.pairs = []
        self.points = []
        self.flex = []
        self.offsets = [0]
        self.hud = []
        self.phases = {}
        self.tick = -1

    def sample(self, s, phase):
        d = s.d
        self.tick = s.game.ticks
        c = d.contact
        self.offsets.append(self.offsets[-1] + d.ncon)
        self.pairs.append(c.geom.copy())
        self.points.append(np.column_stack((c.pos, c.dist)))
        if s.m.nflex:
            self.flex.append(np.column_stack((c.flex, c.elem, c.vert)))
        held = sum(1 << i for i, n in enumerate(s.bodies) if s.holding(n))
        self.rows.append(
            (
                self.tick,
                self.phases.setdefault(phase, len(self.phases)),
                held,
                s.game.score,
                s.game.benchmark,
                d.qpos.copy(),
                d.qvel.copy(),
                d.ctrl.copy(),
                d.xpos.copy(),
                d.xquat.copy(),
                d.cam_xpos.copy(),
                d.cam_xmat.copy(),
                d.flexvert_xpos.copy(),
            )
        )
        self.hud.append(s.hud())

    def finish(self, s):
        if self.tick != s.game.ticks:
            self.sample(s, s._phase)
        self.hud[-1] = s.hud()
        self.meta.update(s.result(), phases=list(self.phases))
        series = list(zip(*self.rows))
        data = {"header": encode(self.meta), "hud": encode(self.hud)}
        for i, key in enumerate(("tick", "action", "held", "score", "benchmark")):
            data[key] = np.asarray(series[i], dtype=np.int32)
        for i, key in enumerate(
            ("qpos", "qvel", "ctrl", "xpos", "xquat", "cam_xpos", "cam_xmat", "vertices"), 5
        ):
            data[key] = pack(series[i])
        data["offset"] = np.asarray(self.offsets, dtype=np.int32)
        data["pair"] = np.concatenate(self.pairs).astype(np.int16).T
        data["contact"] = pack(np.concatenate(self.points))
        if self.flex:
            data["flex"] = np.concatenate(self.flex).astype(np.int32).T
        tmp = self.path.with_suffix(f".{os.getpid()}.tmp")
        with tmp.open("wb") as out:
            np.savez_compressed(out, **data)
        tmp.replace(self.path)


class Tape:
    def __init__(self, file):
        with np.load(Path(file), allow_pickle=False) as f:
            self.meta = decode(f["header"])
            self.hud = decode(f["hud"])
            if self.meta["schema"] != SCHEMA:
                raise ValueError("Unknown recording format")
            self.frames = {k: f[k].T for k in f.files if k not in ("header", "hud")}
        self.ticks = self.frames["tick"]

    def data(self, key, index):
        return self.frames[key][index] / self.meta["scale"]

    def contacts(self, i):
        lo, hi = self.frames["offset"][i : i + 2]
        return self.frames["pair"][lo:hi], self.data("contact", slice(lo, hi))

    def phase(self, i):
        return self.meta["phases"][self.frames["action"][i]]

    def restore(self, s, i):
        """Rebuild visual transforms from the recorded poses, without stepping physics."""
        if s.key != self.meta["robot"] or s.seed != self.meta["seed"]:
            raise ValueError("Recording and scene disagree")
        d, m = s.d, s.m
        s.game.ticks = int(self.ticks[i])
        d.time = s.game.ticks * 0.01
        for key in ("qpos", "qvel", "ctrl"):
            getattr(d, key)[:] = self.data(key, i)
        mj.mj_kinematics(m, d)
        # The saved contacts and body poses belong to the final collision solve,
        # immediately before MuJoCo integrates the last 2 ms of each interval.
        d.xpos[:] = self.data("xpos", i)
        d.xquat[:] = self.data("xquat", i)
        d.xquat[:] /= np.linalg.norm(d.xquat, axis=1, keepdims=True)
        for q, r in zip(d.xquat, d.xmat):
            mj.mju_quat2Mat(r, q)
        d.cam_xpos[:] = self.data("cam_xpos", i)
        d.cam_xmat[:] = self.data("cam_xmat", i)
        d.flexvert_xpos[:] = self.data("vertices", i)
        for j, body in enumerate(m.geom_bodyid):
            mj.mj_local2Global(
                d, d.geom_xpos[j], d.geom_xmat[j], m.geom_pos[j], m.geom_quat[j], int(body), 0
            )
        s._phase = self.phase(i)
        s._plan = self.meta["plan"]
        return self.hud[i]
