"""The running simulation: MuJoCo and the low-level controllers of the robot (taken from the kitchen task of the same author).

Physics runs at 2 ms, control at 10 ms. The skills in env/skills.py call `Sim.step()` once per control step.
Everything here is deterministic for a given seed.
"""

import math

import mujoco
import numpy as np

from env import layout as L
from env import robot as R
from env import world as W

CONTROL_S = 0.01
BASE_KP = 2.0
SUBSTEPS = 5
HOME, TCP = np.array(R.HOME), np.array(R.TCP)                                          # the carrying pose of the arm, and the point between the finger pads
GRIP_OPEN, GRIP_CLOSED = R.GRIP_OPEN, R.GRIP_CLOSED
DRIVE_V, DRIVE_A, TURN_V, TURN_A = 0.8, 0.5, 0.8, 1.0               # m/s, m/s^2, rad/s, rad/s^2 (Ridgeback: 1.1 m/s, 2 rad/s)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Sim:
    def __init__(self, layout, look=False):
        self.layout = layout
        self.model = W.model(layout, look=look)
        self.data = mujoco.MjData(self.model)
        m = self.model
        name = lambda kind, n: mujoco.mj_name2id(m, kind, n)
        self.arm_q = [m.jnt_qposadr[name(mujoco.mjtObj.mjOBJ_JOINT, n)] for n in R.ARM_JOINTS]
        self.arm_v = [m.jnt_dofadr[name(mujoco.mjtObj.mjOBJ_JOINT, n)] for n in R.ARM_JOINTS]
        self.arm_u = [name(mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in R.ARM_ACTUATORS]
        self.grip_u = name(mujoco.mjtObj.mjOBJ_ACTUATOR, R.GRIP_ACTUATOR)
        self.finger_q = [m.jnt_qposadr[name(mujoco.mjtObj.mjOBJ_JOINT, n)] for n in R.FINGER_JOINTS]
        self.base_q = [m.jnt_qposadr[name(mujoco.mjtObj.mjOBJ_JOINT, n)] for n in ("base_x", "base_y", "base_yaw")]
        self.base_v = [m.jnt_dofadr[name(mujoco.mjtObj.mjOBJ_JOINT, n)] for n in ("base_x", "base_y", "base_yaw")]
        self.base_u = [name(mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in ("drive_x", "drive_y", "drive_yaw")]
        self.hand = name(mujoco.mjtObj.mjOBJ_BODY, R.HAND)
        self.left, self.right = name(mujoco.mjtObj.mjOBJ_BODY, R.LEFT), name(mujoco.mjtObj.mjOBJ_BODY, R.RIGHT)
        self.fingers = {name(mujoco.mjtObj.mjOBJ_BODY, n) for n in R.PAD_BODIES}
        names = [f"passport{e['n']}" for e in layout["entrants"]] + [f"stamp_{k}" for k in layout["stamps"]]
        self.obj = {n: name(mujoco.mjtObj.mjOBJ_BODY, n) for n in names}
        self.obj_q = {n: m.jnt_qposadr[m.body_jntadr[b]] for n, b in self.obj.items()}
        self.obj_v = {n: m.jnt_dofadr[m.body_jntadr[b]] for n, b in self.obj.items()}
        self.geom = lambda n: mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_GEOM, n)
        # the strips of a booklet, which count as the passport, and the hinges between them
        strips = lambda n: [b for b in range(m.nbody) if m.body_rootid[b] == self.obj[n]]
        self.parts = {n: set(strips(n)) for n in names}
        self.bends = {n: [m.jnt_qposadr[j] for j in range(m.njnt) if m.jnt_bodyid[j] in self.parts[n] and m.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE] for n in names}
        self.bend_v = {n: [m.jnt_dofadr[j] for j in range(m.njnt) if m.jnt_bodyid[j] in self.parts[n] and m.jnt_type[j] == mujoco.mjtJoint.mjJNT_HINGE] for n in names}
        self.bar_q = m.jnt_qposadr[name(mujoco.mjtObj.mjOBJ_JOINT, "stamp_bar")]
        self.bar = name(mujoco.mjtObj.mjOBJ_BODY, "stamp_bar")
        # the people of the queue: two slides and two motors each
        people = [e["n"] for e in layout["entrants"]]
        self.person_q = {n: [m.jnt_qposadr[name(mujoco.mjtObj.mjOBJ_JOINT, f"person{n}_{a}")] for a in "xy"] for n in people}
        self.person_u = {n: [name(mujoco.mjtObj.mjOBJ_ACTUATOR, f"person{n}_{a}") for a in "xy"] for n in people}
        self.person_0 = {n: L.person_goal(n, 0, {}) for n in people}
        self.person_goal = dict(self.person_0)          # where each of them wants to stand now. The rules change it
        self.robot_bodies = {b for b in range(m.nbody) if m.body_rootid[b] == name(mujoco.mjtObj.mjOBJ_BODY, "chassis")}
        # finger pads: stiff, high-friction contacts, as references/physics.md of the skill says. The numbers, and the grip, are in env/robot.py
        R.tune(m, self.grip_u, self.fingers)
        self.kin = mujoco.MjData(m)         # a copy for inverse kinematics
        self.arm_torque = np.array([m.actuator_forcerange[u, 1] for u in self.arm_u])
        # the range of each joint, and a full turn either way for a joint that turns without end
        self.arm_range = np.array([m.jnt_range[j] if m.jnt_limited[j] else (-2 * math.pi, 2 * math.pi) for j in m.actuator_trnid[self.arm_u, 0]])
        self.t = 0.0
        self.base_goal = np.zeros(3)         # where the base should be now, x, y, yaw. It holds this pose when idle
        self.base_ff = np.zeros(3)           # and how fast that pose moves, as feed-forward
        self.arm_target = HOME.copy()
        self.grip = GRIP_OPEN
        self.hooks = []                      # called after every control step: the detectors and the rules

    # --- reset ---
    def reset(self, pose):
        d, m = self.data, self.model
        mujoco.mj_resetData(m, d)
        for adr, v in zip(self.base_q, pose):
            d.qpos[adr] = v
        for adr, v in zip(self.arm_q, HOME):
            d.qpos[adr] = v
        for adr, v in zip(self.finger_q, R.FINGER_START):
            d.qpos[adr] = v
        self.arm_target = HOME.copy()
        self.grip = GRIP_OPEN
        self.base_goal[:] = pose
        self.base_ff[:] = 0
        self._apply()
        mujoco.mj_forward(m, d)
        self.t = 0.0

    # --- state that the plans may read ---
    def base_pose(self):
        d = self.data
        return np.array([d.qpos[a] for a in self.base_q])

    def pos(self, n):
        return self.data.xpos[self.obj[n]].copy()

    def yaw(self, n):
        R = self.data.xmat[self.obj[n]].reshape(3, 3)
        return math.atan2(R[1, 0], R[0, 0])

    def up(self, n):
        return self.data.xmat[self.obj[n]].reshape(3, 3)[2, 2]

    def speed(self, n):
        v = self.obj_v[n]
        return float(np.linalg.norm(self.data.qvel[v:v + 3]))

    def set_pose(self, n, x, y, z, yaw):
        """Only for what a rule makes appear or vanish: an entrant slides a passport in, or takes it away."""
        d = self.data
        q, v = self.obj_q[n], self.obj_v[n]
        d.qpos[q:q + 7] = (x, y, z, math.cos(yaw / 2), 0, 0, math.sin(yaw / 2))
        d.qvel[v:v + 6] = 0
        d.qpos[self.bends[n]] = 0
        d.qvel[self.bend_v[n]] = 0
        mujoco.mj_forward(self.model, d)

    def bar_out(self):
        """How far the stamp bar is pulled out, in m."""
        return float(self.data.qpos[self.bar_q])

    def person_pos(self, n):
        """Where entrant n stands, x and y."""
        return [float(self.data.qpos[q] + p0) for q, p0 in zip(self.person_q[n], self.person_0[n])]

    def tcp(self):
        d = self.data
        R = d.xmat[self.hand].reshape(3, 3)
        return d.xpos[self.hand] + R @ TCP, R

    def gripper_width(self):
        return R.gap(self)

    def touching(self, body_a, bodies_b):
        d, m = self.data, self.model
        for i in range(d.ncon):
            c = d.contact[i]
            b1, b2 = m.geom_bodyid[c.geom1], m.geom_bodyid[c.geom2]
            if (b1 == body_a and b2 in bodies_b) or (b2 == body_a and b1 in bodies_b):
                return True
        return False

    def held(self, n):
        """The object touches both fingers. This is what a detector may know. The plans ask only through the events."""
        return all(any(self.touching(b, {finger}) for b in self.parts[n]) for finger in (self.left, self.right))

    def press_force(self, geom, n):
        """The force, in N, with which a geom (the face of a stamp) presses on the strips of passport n."""
        d, m, total, f = self.data, self.model, 0.0, np.zeros(6)
        for i in range(d.ncon):
            c = d.contact[i]
            if (c.geom1 == geom and m.geom_bodyid[c.geom2] in self.parts[n]) or (c.geom2 == geom and m.geom_bodyid[c.geom1] in self.parts[n]):
                mujoco.mj_contactForce(m, d, i, f)
                total += abs(float(f[0]))
        return total

    # --- control ---
    def _apply(self):
        d = self.data
        err = self.base_goal - self.base_pose()
        err[2] = wrap(err[2])
        for u, v in zip(self.base_u, self.base_ff + BASE_KP * err):
            d.ctrl[u] = v
        for u, q in zip(self.arm_u, self.arm_target):
            d.ctrl[u] = q
        d.ctrl[self.grip_u] = self.grip
        for n, goal in self.person_goal.items():        # people walk towards their goal, at 0.9 m/s at most
            for u, p, g in zip(self.person_u[n], self.person_pos(n), goal):
                d.ctrl[u] = min(0.9, max(-0.9, 2.0 * (g - p)))
        # The arm compensates gravity itself, as its controller does on the real robot. The servo and the
        # compensation together stay within the torque limit of each joint (as in Menagerie).
        comp = np.clip(d.qfrc_bias[self.arm_v], -self.arm_torque, self.arm_torque)
        d.qfrc_applied[self.arm_v] = comp
        self.model.actuator_forcerange[self.arm_u, 0] = -self.arm_torque - comp
        self.model.actuator_forcerange[self.arm_u, 1] = self.arm_torque - comp

    def step(self):
        self._apply()
        mujoco.mj_step(self.model, self.data, nstep=SUBSTEPS)
        self.t += CONTROL_S
        for hook in list(self.hooks):
            hook(self)

    # --- inverse kinematics for the hand, pointing down ---
    def ik(self, pos, yaw, q=None, iters=30, tol=2e-4):
        """Joint targets that put the finger point at `pos`, pointing down, with the fingers opening along `yaw`.

        Solved on a copy of the state, with the base where it stands now, so that the arm only has to follow.
        Returns the targets and the remaining error in position (m) and in angle (rad).
        """
        m, d, k = self.model, self.data, self.kin
        k.qpos[:] = d.qpos
        q = np.array([d.qpos[a] for a in self.arm_q]) if q is None else np.array(q, dtype=float)
        y_axis = np.array([math.cos(yaw), math.sin(yaw), 0.0])
        z_axis = np.array([0.0, 0.0, -1.0])
        Rd = np.column_stack([np.cross(y_axis, z_axis), y_axis, z_axis])
        jacp, jacr = np.zeros((3, m.nv)), np.zeros((3, m.nv))
        lo, hi = self.arm_range[:, 0], self.arm_range[:, 1]
        for _ in range(iters):
            k.qpos[self.arm_q] = q
            mujoco.mj_kinematics(m, k)
            mujoco.mj_comPos(m, k)
            R = k.xmat[self.hand].reshape(3, 3)
            p = k.xpos[self.hand] + R @ TCP
            err_p = pos - p
            err_r = 0.5 * sum(np.cross(R[:, j], Rd[:, j]) for j in range(3))
            if np.linalg.norm(err_p) < tol and np.linalg.norm(err_r) < 10 * tol:
                break
            mujoco.mj_jac(m, k, jacp, jacr, p, self.hand)
            J = np.vstack([jacp[:, self.arm_v], jacr[:, self.arm_v]])
            JJt = J @ J.T + 0.02 ** 2 * np.eye(6)
            dq = J.T @ np.linalg.solve(JJt, np.concatenate([err_p, err_r]))
            dq += (np.eye(len(q)) - J.T @ np.linalg.solve(JJt, J)) @ (0.1 * (HOME - q))
            q = np.clip(q + np.clip(dq, -0.2, 0.2), lo + 0.01, hi - 0.01)
        return q, float(np.linalg.norm(err_p)), float(np.linalg.norm(err_r))
