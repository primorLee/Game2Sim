"""The MuJoCo street for one trial: loads the model, moves the officer, and feeds the detectors."""

import math
import os

import mujoco
import numpy as np

from env import world
from env.detect import Held, Slide, inside, seen
from env.robot import DT, Robot
from env.rules import Game

HERE = os.path.dirname(os.path.abspath(__file__))
SCENE = os.path.join(HERE, "scene.xml")
_MODEL = None


def scene_path():
    """A relative path when it is plain ASCII, because MuJoCo on Windows opens paths byte by byte."""
    rel = os.path.relpath(SCENE, os.getcwd())
    return rel if rel.isascii() else SCENE


def load_model():
    global _MODEL
    if _MODEL is None:
        _MODEL = mujoco.MjModel.from_xml_path(scene_path())
    return _MODEL


class Sim:
    def __init__(self, seed, rules_off=()):
        self.seed = seed
        self.layout = world.layout(seed)
        self.game = Game(rules_off)
        self.model = load_model()
        self.data = mujoco.MjData(self.model)
        self.t = 0.0
        self.officer_id = self.model.body("officer").mocapid[0]
        self.robot = Robot(self)
        self._finger_bodies = set(self.robot.finger_bodies)
        self._reset()
        self._crates = list(self.layout["crates"])
        self._delivered = {name: Held(start_s=0.5) for name in self._crates}
        self._slide = {name: Slide(0.25) for name in self._crates}
        self._seen = Held(start_s=world.NOTICED_S)
        self._was_held = {name: False for name in self._crates}
        self._release = {name: None for name in self._crates}
        self.noticed = False
        self._gate_qadr = self.model.jnt_qposadr[self.model.joint("gate_hinge").id]
        self._bell_qadr = self.model.jnt_qposadr[self.model.joint("bell_slide").id]
        self._gate_open = False
        self._bell_down = False
        self._ready = {name: False for name in self._crates}

    # ---------- reset ----------
    def _reset(self):
        m, d = self.model, self.data
        mujoco.mj_resetData(m, d)
        x, y, yaw = self.layout["robot_start"]
        d.qpos[0:3] = [x, y, 0.0]
        d.qpos[3:7] = [math.cos(yaw / 2.0), 0.0, 0.0, math.sin(yaw / 2.0)]
        for name, (cx, cy, cz) in self.layout["crates"].items():
            b = m.body(name).id
            adr = m.jnt_qposadr[m.body_jntadr[b]]
            d.qpos[adr:adr + 3] = [cx, cy, cz]
            d.qpos[adr + 3:adr + 7] = [1.0, 0.0, 0.0, 0.0]
        self.robot.reset_pose()
        self._set_officer(0.0)
        mujoco.mj_forward(m, d)

    def _set_officer(self, t):
        y, ang = world.patrol(self.layout["officer_phase"], t)
        self.data.mocap_pos[self.officer_id] = [world.PATROL_X, y, 0.0]
        self.data.mocap_quat[self.officer_id] = [math.cos(ang / 2.0), 0.0, 0.0, math.sin(ang / 2.0)]
        self._officer_y, self._officer_ang = y, ang

    def start_poses(self):
        """The start of the trial, as plain numbers rounded to 1 mm."""
        lay = self.layout
        return {
            "robot": [round(v, 3) for v in lay["robot_start"]],
            "crates": {name: [round(v, 3) for v in pos] for name, pos in lay["crates"].items()},
            "officer_phase": round(lay["officer_phase"], 3),
        }

    # ---------- one control step ----------
    def step(self):
        self.t += DT
        self._set_officer(self.t)
        mujoco.mj_step(self.model, self.data, nstep=10)  # DT = 0.02 s at a 2 ms physics step
        self._detect()
        self.game.tick(DT)

    # ---------- detectors ----------
    def _grasped(self, name):
        bid = self.model.body(name).id
        d, m = self.data, self.model
        for i in range(d.ncon):
            c = d.contact[i]
            b1, b2 = m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]
            if (b1 == bid and b2 in self._finger_bodies) or (b2 == bid and b1 in self._finger_bodies):
                return True
        return False

    def _speed(self, name):
        m, d = self.model, self.data
        b = m.body(name).id
        adr = m.jnt_dofadr[m.body_jntadr[b]]
        return float(np.linalg.norm(d.qvel[adr:adr + 3]))

    def _blocked(self, eye, target):
        vec = target - eye
        dist = float(np.linalg.norm(vec))
        if dist < 1e-6:
            return False
        gid = np.zeros(1, dtype=np.int32)
        geomgroup = np.array([1, 0, 0, 0, 0, 0], dtype=np.uint8)  # only static scene geoms (group 0) block
        hit = mujoco.mj_ray(self.model, self.data, eye, vec / dist, geomgroup, 1, -1, gid)
        return 0.0 <= hit < dist - 0.02

    def _officer_sees(self):
        eye = np.array([world.PATROL_X, self._officer_y, 1.6])
        facing = np.array([math.cos(self._officer_ang), math.sin(self._officer_ang), 0.0])
        rx, ry = self.robot.base_xy()
        for pt in ((rx, ry, 0.45), (rx, ry, 0.95), (rx, ry, 1.30)):
            target = np.array(pt)
            if seen(eye, facing, target, world.CONE_RANGE, world.CONE_HALF_DEG, blocked=self._blocked(eye, target)):
                return True
        return False

    def _detect(self):
        d, m, game = self.data, self.model, self.game
        zl, zh, yl, yh, zlo, zhi = world.DROP_ZONE
        for name in self._crates:
            b = m.body(name).id
            pos = d.xpos[b]
            held = self._grasped(name)
            # a crate that slides on the ground while nobody holds it was pushed or thrown
            if self._slide[name].step(pos, held):
                game.happen("pushed_good", crate=name)
            # a crate let go in the air (free for 0.25 s) was dropped in
            if held:
                self._release[name] = None
            else:
                if self._was_held[name]:
                    self._release[name] = [self.t, float(pos[2]) - world.CRATE_HALF[2]]
                rec = self._release[name]
                if rec is not None and self.t - rec[0] >= 0.25:
                    if rec[1] > 0.38:
                        game.happen("dropped_good", crate=name)
                    self._release[name] = None
            self._was_held[name] = held
            # resting in the drop-off bay
            resting = (
                inside(pos, (zl, yl, zlo), (zh, yh, zhi))
                and not held
                and self._speed(name) < 0.05
            )
            change = self._delivered[name].step(DT, resting)
            if resting:
                if change == "began":
                    self._ready[name] = True  # set down and settled; sold when the bell rings
            else:
                self._ready[name] = False
        # the yard gate is pushed open by the base while crossing
        ang = float(d.qpos[self._gate_qadr])
        if abs(ang) > world.GATE_OPEN_RAD and not self._gate_open:
            self._gate_open = True
            game.happen("opened", angle=round(ang, 2))
        elif abs(ang) < 0.15:
            self._gate_open = False
        # the counter bell is pressed down at the drop-off
        sunk = float(d.qpos[self._bell_qadr])
        if sunk > world.BELL_DEPTH and not self._bell_down:
            self._bell_down = True
            game.happen("pressed", depth=round(sunk, 3))
            for name in self._crates:  # the bell confirms the sale of crates resting in the bay
                if self._ready.get(name) and not game.over:
                    game.happen("delivered", crate=name)
                    self._ready[name] = False
        elif sunk < 0.0015:
            self._bell_down = False
        # the officer keeps the robot in view
        seen_now = self._officer_sees()
        if self._seen.step(DT, seen_now) == "began":
            self.noticed = True
            game.happen("noticed", officer_y=round(self._officer_y, 2))



