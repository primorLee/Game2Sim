"""The Franka Panda: load it, find where its hand can go, and move it there.

The model is the one of MuJoCo Menagerie (Apache-2.0), see ASSETS.md. Two changes, both in `load()`:
  - a site `tcp` between the finger pads, 10.34 cm below the flange of the hand, as Franka gives it
  - the gripper squeezes with at most GRIP_N, as the data sheet of the Franka Hand says (70 N continuous).
    The Menagerie servo squeezes with about 1 N on a 3 cm object, too weak to carry an egg through a turn.

Skills move the hand along straight lines with the fingers pointing down, which is all this task needs.
The plans call them. A policy of your own can send joint targets instead, see README.md.
"""

import os
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parents[1]
MODEL = Path(os.environ.get("PANDA_XML") or HERE / "downloads" / "franka_emika_panda" / "panda.xml")
READY = np.array([0.0, -0.3, 0.0, -2.2, 0.0, 1.9, 0.785])  # own choice: hand above the counter, fingers down
GRIP_N = 70.0  # source: Franka Hand data sheet, continuous grasping force
OPEN, CLOSED = 255.0, 0.0  # the Menagerie gripper takes 0 (closed) to 255 (8 cm open)
CONTROL_HZ = 50


def load():
    """The Panda as a spec, with the tcp site and the real grip. The scene adds itself to this spec."""
    spec = mujoco.MjSpec.from_file(str(MODEL))
    spec.body("hand").add_site(name="tcp", pos=[0, 0, 0.1034], size=[0.004] * 3, rgba=[1, 0, 0, 0.5])
    grip = spec.actuator("actuator8")
    # a stiff servo on the tendon of both fingers. Its force is the squeeze of the fingers, twice GRIP_N on the tendon
    grip.gainprm[0] = 2000 * 0.04 / 255
    grip.biasprm[:3] = [0, -2000, -50]
    grip.forcerange = [-2 * GRIP_N, 2 * GRIP_N]
    # contacts that hold, see references/physics.md of the Skill: pads with friction 2.0, as ManiSkill and
    # robosuite give the Franka pads, stiffer pad contacts, and an elliptic cone
    spec.option.timestep = 0.002
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    for finger in ("left_finger", "right_finger"):
        for geom in spec.body(finger).geoms:
            if geom.type == mujoco.mjtGeom.mjGEOM_BOX:  # the five pads. The finger itself is a mesh
                geom.friction = [2.0, 0.01, 0.0001]
                geom.solref = [0.004, 1]
                geom.priority = 1
    return spec


def down(yaw):
    """Rotation of a hand whose fingers point down. The fingers close along (sin yaw, -cos yaw, 0)."""
    c, s = np.cos(yaw), np.sin(yaw)
    x, z = np.array([c, s, 0.0]), np.array([0.0, 0.0, -1.0])
    return np.column_stack([x, np.cross(z, x), z])


class Arm:
    def __init__(self, model, data):
        self.m, self.d = model, data
        self.joints = [model.joint(f"joint{i}").id for i in range(1, 8)]
        self.qadr = np.array([model.jnt_qposadr[j] for j in self.joints])
        self.dadr = np.array([model.jnt_dofadr[j] for j in self.joints])
        self.act = [model.actuator(f"actuator{i}").id for i in range(1, 9)]
        self.tcp = model.site("tcp").id
        self.lo, self.hi = model.jnt_range[self.joints].T
        self.scratch = mujoco.MjData(model)
        self.grip = OPEN
        self.target = READY.copy()  # the last joint targets sent, where the next straight move starts

    # where the hand is and where it can go

    def q(self):
        return self.d.qpos[self.qadr].copy()

    def pose(self, q=None):
        d = self.d if q is None else self.scratch
        if q is not None:
            d.qpos[self.qadr] = q
            mujoco.mj_kinematics(self.m, d)
            mujoco.mj_comPos(self.m, d)  # mj_jacSite needs it
        return d.site_xpos[self.tcp].copy(), d.site_xmat[self.tcp].reshape(3, 3).copy()

    def solve(self, pos, rot, q0=None, iters=200, tol=1e-4):
        """Joint angles that put the tcp at pos with rotation rot, by damped least squares from q0.
        Returns (q, error in m, error in rad). The caller decides whether the error is small enough."""
        q = (self.q() if q0 is None else np.array(q0, float)).copy()
        jp, jr = np.zeros((3, self.m.nv)), np.zeros((3, self.m.nv))
        target = np.zeros(4)
        mujoco.mju_mat2Quat(target, rot.flatten())
        for _ in range(iters):
            p, r = self.pose(q)
            ep = pos - p
            now, inv, diff, er = np.zeros(4), np.zeros(4), np.zeros(4), np.zeros(3)
            mujoco.mju_mat2Quat(now, r.flatten())
            mujoco.mju_negQuat(inv, now)
            mujoco.mju_mulQuat(diff, target, inv)
            mujoco.mju_quat2Vel(er, diff, 1.0)
            if np.linalg.norm(ep) < tol and np.linalg.norm(er) < 10 * tol:
                break
            mujoco.mj_jacSite(self.m, self.scratch, jp, jr, self.tcp)
            j = np.vstack([jp[:, self.dadr], jr[:, self.dadr]])
            e = np.concatenate([ep, er])
            lam = 0.02
            dq = j.T @ np.linalg.solve(j @ j.T + lam**2 * np.eye(6), e)
            # a weak pull toward the ready pose in the null space keeps the elbow up
            null = np.eye(7) - np.linalg.pinv(j) @ j
            dq += null @ (0.1 * (READY - q))
            step = np.linalg.norm(dq)
            q = np.clip(q + dq * min(1.0, 0.2 / max(step, 1e-9)), self.lo, self.hi)
        p, r = self.pose(q)
        now = np.zeros(4)
        mujoco.mju_mat2Quat(now, r.flatten())
        angle = 2 * np.arccos(min(1.0, abs(float(np.dot(now, target)))))
        return q, float(np.linalg.norm(pos - p)), float(angle)

    # moving

    def line(self, pos, yaw, speed=0.25, q0=None):
        """Joint targets, one per control tick, that move the tcp on a straight line to pos, fingers down.
        Raises ValueError if the hand cannot get there."""
        q0 = self.q() if q0 is None else q0
        start, rot0 = self.pose(q0)
        yaw0 = np.arctan2(rot0[1, 0], rot0[0, 0])
        turn = (yaw - yaw0 + np.pi) % (2 * np.pi) - np.pi
        length = max(np.linalg.norm(np.asarray(pos) - start) / speed, abs(turn) / 1.5, 0.1)
        ticks = max(1, int(np.ceil(length * CONTROL_HZ)))
        out, q = [], q0
        for k in range(1, ticks + 1):
            a = 0.5 - 0.5 * np.cos(np.pi * k / ticks)  # smooth start and stop
            q, ep, er = self.solve(start + a * (np.asarray(pos) - start), down(yaw0 + a * turn), q)
            if ep > 2e-3 or er > 0.02:
                raise ValueError(f"cannot reach {np.round(pos, 3).tolist()} with yaw {yaw:.2f}: off by {ep * 1000:.1f} mm, {np.degrees(er):.1f} deg")
            out.append(q)
        return out

    def command(self, q, grip=None):
        self.d.ctrl[self.act[:7]] = q
        if grip is not None:
            self.grip = grip
        self.d.ctrl[self.act[7]] = self.grip

    def finger_gap(self):
        a, b = (self.d.qpos[self.m.jnt_qposadr[self.m.joint(n).id]] for n in ("finger_joint1", "finger_joint2"))
        return float(a + b)
