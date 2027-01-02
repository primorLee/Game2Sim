"""The Universal Robots UR5e with a Robotiq 2F-85 gripper: load it, find where its hand can go, and move it there.

Both models are the ones of MuJoCo Menagerie (BSD-3-Clause and BSD-2-Clause), see ASSETS.md. The gripper sits
on the tool flange of the arm, as Robotiq mounts it with its coupling. Changes, all in `load()`:
  - a site `tcp` at the point `pinch` of the Menagerie gripper, 14.5 cm in front of its base, between the pads
  - the gripper squeezes with at most GRIP_N. Robotiq lets the user set 20 to 235 N
  - the controllers carry the weight of arm and gripper, as the controller of the UR5e does, so that the
    servos only follow the joint targets and the arm does not sag under its own weight
  - the joint servos are twice as stiff as in the Menagerie model, with the same damping. There they lag
    0.2 s behind a moving target, twice as long as the servos of the Menagerie Panda; now both lag 0.1 s

Skills move the hand along straight lines with the fingers pointing down, which is all this task needs.
The plans call them. A policy of your own can send joint targets instead, see README.md.
"""

import functools
import os
from pathlib import Path

import mujoco
import numpy as np

HERE = Path(__file__).resolve().parents[1]
ARM_XML = Path(os.environ.get("UR5E_XML") or HERE / "downloads" / "universal_robots_ur5e" / "ur5e.xml")
GRIPPER_XML = Path(os.environ.get("ROBOTIQ_XML") or HERE / "downloads" / "robotiq_2f85" / "2f85.xml")
JOINTS = ["shoulder_pan_joint", "shoulder_lift_joint", "elbow_joint", "wrist_1_joint", "wrist_2_joint", "wrist_3_joint"]
ACTUATORS = ["shoulder_pan", "shoulder_lift", "elbow", "wrist_1", "wrist_2", "wrist_3"]
READY = np.array([2.848, -1.671, 1.492, -1.391, -1.5708, -1.864])  # own choice: tcp at (0.46, 0, 0.40), fingers down
GRIP_N = 70.0      # own choice within the 20 to 235 N that the 2F-85 can be set to, the same squeeze as the Panda's
MAX_OPENING = 0.085  # source: Robotiq 2F-85 data sheet, stroke 85 mm
GRIP_SPEED = 0.1  # m/s the pads close or open with. Own choice within the 20 to 150 mm/s of the data sheet
OPEN, CLOSED = 255.0, 0.0  # the commands of this task: 255 opens the pads 85 mm apart, 0 closes them
CONTROL_HZ = 50
PINCH_Z = 0.145    # source: the site `pinch` of the Menagerie model, in the frame of the gripper's base
PAD_HALF = 0.004   # source: the Menagerie model, half the thickness of a pad
HAND_BODIES = ("gripper/base_mount", "gripper/base") + tuple(
    f"gripper/{side}_{part}" for side in ("left", "right")
    for part in ("driver", "coupler", "spring_link", "follower", "pad", "silicone_pad"))
# the force on the tendon of the gripper that squeezes with GRIP_N: each pad presses with 8.8 to 9.7 N for each
# unit of tendon force, on blocks 3 to 6 cm wide (measured with env/robot_check.py)
GRIP_TENDON = GRIP_N / 9.0


def load():
    """The UR5e with the gripper as a spec, with the tcp site and the real grip. The scene adds itself to it."""
    spec = mujoco.MjSpec.from_file(str(ARM_XML))
    # set before the gripper is attached, which brings the same values: otherwise MuJoCo warns of a conflict
    spec.option.timestep = 0.002
    spec.option.cone = mujoco.mjtCone.mjCONE_ELLIPTIC
    spec.option.impratio = 10
    hand = mujoco.MjSpec.from_file(str(GRIPPER_XML))
    hand.body("base").add_site(name="tcp", pos=[0, 0, PINCH_Z], size=[0.004] * 3, rgba=[1, 0, 0, 0.5])
    mount = hand.body("base_mount")
    mount.quat = [np.cos(np.pi / 4), 0, 0, np.sin(np.pi / 4)]  # turned so that the hand pinches along y at READY
    spec.site("attachment_site").attach_body(mount, "gripper/", "")
    grip = spec.actuator("gripper/fingers_actuator")
    # the servo on the tendon of both drivers. Its force limit sets the squeeze
    grip.forcerange = [-GRIP_TENDON, GRIP_TENDON]
    grip.gainprm[0] = 0.8 * 400 / 255  # a stiffer servo than the Menagerie one, so that the pads follow the
    grip.biasprm[:3] = [0, -400, -10]  # command at GRIP_SPEED. Alone, the Menagerie gripper shuts in 0.1 s
    for name in ACTUATORS:
        servo = spec.actuator(name)
        servo.gainprm[0] *= 2
        servo.biasprm[1] *= 2
    for body in spec.bodies:
        if body.name and body.name != "world":
            body.gravcomp = 1.0
    return spec


@functools.lru_cache(maxsize=1)
def _openings():
    """The gap between the pads for each command of the Menagerie servo, measured on the gripper alone.
    Returns (commands, gaps), gaps falling."""
    m = mujoco.MjSpec.from_file(str(GRIPPER_XML)).compile()
    m.opt.gravity[:] = 0
    d = mujoco.MjData(m)
    pads = [m.geom(n).id for n in ("left_pad1", "right_pad1")]
    commands = np.linspace(0, 255, 52)
    gaps = []
    for c in commands:
        mujoco.mj_resetData(m, d)
        d.ctrl[0] = c
        for _ in range(1500):
            mujoco.mj_step(m, d)
        a, b = (d.geom_xpos[g] for g in pads)
        gaps.append(float(np.linalg.norm(a - b)) - 2 * PAD_HALF)
    return commands, np.array(gaps)


def servo_command(grip):
    """The command of the Menagerie servo for a command of this task: 255 fully open, 0 closed hard."""
    if grip <= 0:
        return 255.0
    commands, gaps = _openings()
    gap = MAX_OPENING * min(grip, OPEN) / OPEN
    return float(np.interp(gap, gaps[::-1], commands[::-1]))


def down(yaw):
    """Rotation of a hand whose fingers point down. The fingers close along (sin yaw, -cos yaw, 0)."""
    c, s = np.cos(yaw), np.sin(yaw)
    x, z = np.array([c, s, 0.0]), np.array([0.0, 0.0, -1.0])
    return np.column_stack([x, np.cross(z, x), z])


GRIP_Z = 0.065
WRIST_BODY = 'gripper/base'


class Arm:
    def __init__(self, model, data):
        self.m, self.d = model, data
        self.joints = [model.joint(n).id for n in JOINTS]
        self.qadr = np.array([model.jnt_qposadr[j] for j in self.joints])
        self.dadr = np.array([model.jnt_dofadr[j] for j in self.joints])
        self.act = [model.actuator(n).id for n in ACTUATORS] + [model.actuator("gripper/fingers_actuator").id]
        self.hand_joints = [model.joint(f"gripper/{s}_{p}_joint").id for s in ("left", "right")
                            for p in ("driver", "coupler", "spring_link", "follower")]
        self.hand_qadr = np.array([model.jnt_qposadr[j] for j in self.hand_joints])
        self.pads = [model.geom(f"gripper/{s}_pad1").id for s in ("left", "right")]
        self.tcp = model.site("gripper/tcp").id
        self.lo, self.hi = model.jnt_range[self.joints].T
        self.scratch = mujoco.MjData(model)
        self.grip = OPEN
        self.requested_opening = MAX_OPENING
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
            dq = j.T @ np.linalg.solve(j @ j.T + lam**2 * np.eye(6), e)  # six joints for six numbers: no null space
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
        self.d.ctrl[self.act[:6]] = q
        if grip is not None:
            self.grip = grip
            self.requested_opening = min(float(grip), MAX_OPENING) if float(grip) <= MAX_OPENING else MAX_OPENING
        # Station skills use metres for aperture, while the Menagerie servo uses 0..255.
        command = self.grip * OPEN / MAX_OPENING if self.grip <= MAX_OPENING else self.grip
        self.d.ctrl[self.act[6]] = servo_command(command)

    def drive(self, q, width):
        self.command(q, width)

    @property
    def opening(self):
        return self.requested_opening

    def segment(self, dst, width, duration):
        # The published-arm controller returns one joint target per control tick.
        import numpy as _np
        targets = self.line(_np.asarray(dst, float), 0.0, q0=self.target)
        substeps = max(1, round(0.03 / self.m.opt.timestep))
        for q in targets:
            self.command(q, width)
            self.target = q
            for _ in range(substeps):
                yield

    def finger_gap(self):
        a, b = (self.d.geom_xpos[g] for g in self.pads)
        return float(np.linalg.norm(a - b)) - 2 * PAD_HALF
