"""The running simulation: MuJoCo and the low-level controllers of the robot.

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
HOME, TCP = np.array(R.HOME), np.array(R.TCP)                                         # the carrying pose of the arm, and the point between the finger pads (env/robot.py)
GRIP_OPEN, GRIP_CLOSED, GRIP_WIDE, GRIP_LOOSE = R.GRIP_OPEN, R.GRIP_CLOSED, R.GRIP_WIDE, R.GRIP_LOOSE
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
        joint = lambda n: name(mujoco.mjtObj.mjOBJ_JOINT, n)
        body = lambda n: name(mujoco.mjtObj.mjOBJ_BODY, n)
        self.arm_q = [m.jnt_qposadr[joint(n)] for n in R.ARM_JOINTS]
        self.arm_v = [m.jnt_dofadr[joint(n)] for n in R.ARM_JOINTS]
        self.arm_u = [name(mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in R.ARM_ACTUATORS]
        self.grip_u = name(mujoco.mjtObj.mjOBJ_ACTUATOR, R.GRIP_ACTUATOR)
        self.finger_q = [m.jnt_qposadr[joint(n)] for n in R.FINGER_JOINTS]
        self.base_q = [m.jnt_qposadr[name(mujoco.mjtObj.mjOBJ_JOINT, n)] for n in ("base_x", "base_y", "base_yaw")]
        self.base_v = [m.jnt_dofadr[name(mujoco.mjtObj.mjOBJ_JOINT, n)] for n in ("base_x", "base_y", "base_yaw")]
        self.base_u = [name(mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in ("drive_x", "drive_y", "drive_yaw")]
        self.hand = body(R.HAND)
        self.left, self.right = body(R.LEFT), body(R.RIGHT)
        self.fingers = {body(n) for n in R.PAD_BODIES}
        self.items = {f"c{k}": name(mujoco.mjtObj.mjOBJ_BODY, f"connector{k}") for k in range(len(layout["connectors"]))}
        self.items["sigil"] = name(mujoco.mjtObj.mjOBJ_BODY, "sigil")
        self.item_q = {n: m.jnt_qposadr[m.body_jntadr[b]] for n, b in self.items.items()}
        self.item_v = {n: m.jnt_dofadr[m.body_jntadr[b]] for n, b in self.items.items()}
        self.cap_q = {f"c{k}": m.jnt_qposadr[name(mujoco.mjtObj.mjOBJ_JOINT, f"connector{k}_cap")] for k in range(len(layout["connectors"]))}
        self.gate = name(mujoco.mjtObj.mjOBJ_GEOM, "gate")
        self.gate_rgba = m.geom_rgba[self.gate].copy()
        ex, ey = L.emitter(layout)
        self.fixed_lens = {"emitter": np.array([ex, ey, L.LENS_Z])}
        for k, (x, y) in enumerate(L.receivers(layout)):
            self.fixed_lens[f"receiver{k + 1}"] = np.array([x, y, L.LENS_Z])
        self.rays = 0
        self.force_open_s = 0.0          # the purple barrier makes the hand let go for this long
        self.robot_bodies = {b for b in range(m.nbody) if m.body_rootid[b] == name(mujoco.mjtObj.mjOBJ_BODY, "chassis")}
        # finger pads and grip: see env/robot.py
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

    def item_pos(self, n):
        return self.data.xpos[self.items[n]].copy()

    def item_up(self, n):
        """The z component of the item's own up axis: 1 when it stands upright."""
        return self.data.xmat[self.items[n]].reshape(3, 3)[2, 2]

    def item_speed(self, n):
        v = self.item_v[n]
        return float(np.linalg.norm(self.data.qvel[v:v + 3]))

    def cap_depth(self, n):
        return -float(self.data.qpos[self.cap_q[n]])

    def lens(self, n):
        """Where the lens of an emitter, a receiver, or a connector is, in the world."""
        if n in self.fixed_lens:
            return self.fixed_lens[n]
        b = self.items[n]
        return self.data.xpos[b] + self.data.xmat[b].reshape(3, 3) @ np.array([0.0, 0.0, L.LENS_Z])

    def sees(self, a, b):
        """Whether the lens a sees the lens b: no geom of group 0 (stone) lies on the straight line between them."""
        p, q = self.lens(a), self.lens(b)
        if np.linalg.norm(q - p) < 1e-6:
            return True
        geomid = np.zeros(1, dtype=np.int32)
        self.rays += 1
        d = mujoco.mj_ray(self.model, self.data, p, q - p, np.array([1, 0, 0, 0, 0, 0], dtype=np.uint8), 1, -1, geomid)
        return not (0.0 <= d < 1.0)

    def distance(self, a, b):
        return float(np.linalg.norm(self.lens(a) - self.lens(b)))

    def set_gate(self, shut):
        """A shut gate is a solid field. An open one lets everything through and is not drawn."""
        m = self.model
        m.geom_contype[self.gate] = m.geom_conaffinity[self.gate] = 1 if shut else 0
        m.geom_rgba[self.gate] = self.gate_rgba if shut else (0, 0, 0, 0)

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
        """The item touches both fingers. This is what a detector may know. The plans ask only through the events."""
        b = self.items[n]
        return self.touching(b, {self.left}) and self.touching(b, {self.right})

    # --- control ---
    def _apply(self):
        d = self.data
        err = self.base_goal - self.base_pose()
        err[2] = wrap(err[2])
        for u, v in zip(self.base_u, self.base_ff + BASE_KP * err):
            d.ctrl[u] = v
        for u, q in zip(self.arm_u, self.arm_target):
            d.ctrl[u] = q
        d.ctrl[self.grip_u] = GRIP_OPEN if self.force_open_s > 0 else self.grip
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
        self.force_open_s = max(0.0, self.force_open_s - CONTROL_S)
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
