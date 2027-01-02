"""The running simulation: MuJoCo and the low-level controllers of the robot.

Physics runs at 2 ms, control at 10 ms. The skills in env/skills.py call `Sim.step()` once per control step.
Everything here is deterministic for a given seed.
"""

import math

import mujoco
import numpy as np

from env import layout as L
from env import world as W

CONTROL_S = 0.01
BASE_KP = 2.0
SUBSTEPS = 5
HOME = np.array([0.0, -0.6, 0.0, -2.3, 0.0, 1.75, 0.785])         # the carrying pose of the arm (own choice)
TCP = np.array([0.0, 0.0, 0.1034])                                  # the point between the finger pads, in the hand frame
GRIP_OPEN, GRIP_CLOSED = 255.0, 0.0
DRIVE_V, DRIVE_A, TURN_V, TURN_A = 0.8, 0.5, 0.8, 1.0               # m/s, m/s^2, rad/s, rad/s^2 (Ridgeback: 1.1 m/s, 2 rad/s)


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


class Sim:
    def __init__(self, layout, look=False):
        self.layout = layout
        self.model = mujoco.MjModel.from_xml_string(W.build(layout, look=look))
        self.data = mujoco.MjData(self.model)
        m = self.model
        name = lambda kind, n: mujoco.mj_name2id(m, kind, n)
        self.arm_q = [m.jnt_qposadr[name(mujoco.mjtObj.mjOBJ_JOINT, f"arm/joint{i}")] for i in range(1, 8)]
        self.arm_v = [m.jnt_dofadr[name(mujoco.mjtObj.mjOBJ_JOINT, f"arm/joint{i}")] for i in range(1, 8)]
        self.arm_u = [name(mujoco.mjtObj.mjOBJ_ACTUATOR, f"arm/actuator{i}") for i in range(1, 8)]
        self.grip_u = name(mujoco.mjtObj.mjOBJ_ACTUATOR, "arm/actuator8")
        self.finger_q = [m.jnt_qposadr[name(mujoco.mjtObj.mjOBJ_JOINT, f"arm/finger_joint{i}")] for i in (1, 2)]
        self.base_q = [m.jnt_qposadr[name(mujoco.mjtObj.mjOBJ_JOINT, n)] for n in ("base_x", "base_y", "base_yaw")]
        self.base_v = [m.jnt_dofadr[name(mujoco.mjtObj.mjOBJ_JOINT, n)] for n in ("base_x", "base_y", "base_yaw")]
        self.base_u = [name(mujoco.mjtObj.mjOBJ_ACTUATOR, n) for n in ("drive_x", "drive_y", "drive_yaw")]
        self.hand = name(mujoco.mjtObj.mjOBJ_BODY, "arm/hand")
        self.fingers = {name(mujoco.mjtObj.mjOBJ_BODY, "arm/left_finger"), name(mujoco.mjtObj.mjOBJ_BODY, "arm/right_finger")}
        self.left, self.right = name(mujoco.mjtObj.mjOBJ_BODY, "arm/left_finger"), name(mujoco.mjtObj.mjOBJ_BODY, "arm/right_finger")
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
        # finger pads: stiff, high-friction contacts, as references/physics.md of the skill says
        for g in range(m.ngeom):
            if m.geom_bodyid[g] in self.fingers and m.geom_contype[g]:
                m.geom_friction[g] = (2.0, 0.02, 0.001)
                m.geom_solref[g] = (0.004, 1.0)
                m.geom_priority[g] = 2
                m.geom_condim[g] = 4
        # The gripper of Menagerie is a soft position servo, which squeezes with about 3 N. The real
        # hand holds with 70 N (Franka data sheet, continuous force), so the servo gets a stiffer gain and that limit.
        kp = 2200.0
        m.actuator_gainprm[self.grip_u, 0] = kp * 0.04 / 255
        m.actuator_biasprm[self.grip_u, 1] = -kp
        m.actuator_biasprm[self.grip_u, 2] = -40.0
        m.actuator_forcerange[self.grip_u] = (-70.0, 70.0)
        self.kin = mujoco.MjData(m)         # a copy for inverse kinematics
        self.arm_torque = np.array([m.actuator_forcerange[u, 1] for u in self.arm_u])
        self.arm_range = np.array([m.jnt_range[m.actuator_trnid[u, 0]] for u in self.arm_u])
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
        for adr in self.finger_q:
            d.qpos[adr] = 0.04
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
        return sum(self.data.qpos[a] for a in self.finger_q)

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
        # The Panda compensates gravity itself, as its controller does on the real robot. The servo and the
        # compensation together stay within the torque limit of each joint (87 Nm and 12 Nm, as in Menagerie).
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
            dq += (np.eye(7) - J.T @ np.linalg.solve(JJt, J)) @ (0.1 * (HOME - q))
            q = np.clip(q + np.clip(dq, -0.2, 0.2), lo + 0.01, hi - 0.01)
        return q, float(np.linalg.norm(err_p)), float(np.linalg.norm(err_r))
