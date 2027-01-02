"""Contact manipulation with position and wheel velocity targets, in metres and seconds."""

import math

import mujoco as mj
import numpy as np

from .hardware import TRAVEL, pads, solve

START = (-0.21, -0.49, TRAVEL)
GRIP = {
    "stretch": (0.019, 0.002, 0.003),
    "panda": (248.0, 8.0, 53.0),
    "xarm": (22.0, 174.0, 169.0),
}


class Robot:
    def __init__(self, key, m, d, base=0.0):
        self.key, self.m, self.d = key, m, d
        self.sides = pads(m, key)
        self.tip_ids = list(sorted(self.sides[0] | self.sides[1]))
        self.limits = m.actuator_ctrlrange.T
        self.gains = m.actuator_gainprm[:7, 0]
        self.damping = -m.actuator_biasprm[:7, 2]
        self.grip_open, self.grip_hold, self.grip_hook = GRIP[key]
        self.grip = self.grip_open
        self.xyz = np.array(START)
        if key == "stretch":
            self.xyz[0] = base
            d.joint("joint_lift").qpos[0] = 0.52
            d.joint("joint_wrist_pitch").qpos[0] = -1.55
            d.joint("joint_head_pan").qpos[0] = -1.62
            d.joint("joint_head_tilt").qpos[0] = -0.862
            for i in range(4):
                d.joint(f"joint_arm_l{i}").qpos[0] = 0.01675
            for side in ("left", "right"):
                d.joint(f"joint_gripper_finger_{side}_open").qpos[0] = 0.20
            d.joint("joint_gripper_slide").qpos[0] = self.grip
            d.ctrl[:] = [0, 0, 0.52, 0.067, 0, -1.57, 0, self.grip, -1.62, -0.862]
        else:
            q = solve(key, *self.xyz)
            d.qpos[:7] = q
            d.ctrl[:7] = q
            d.ctrl[7] = self.grip
            if key == "panda":
                d.qpos[7:9] = 0.039
            else:
                d.qpos[7:13] = 0.073
        mj.mj_forward(m, d)
        if key != "stretch":
            d.ctrl[:7] += d.qfrc_bias[:7] / self.gains

    def center(self):
        return self.d.geom_xpos[self.tip_ids].mean(axis=0)

    def has_both(self, contacts):
        return all(not side.isdisjoint(contacts) for side in self.sides)

    def ready(self, step):
        if self.key == "stretch":
            self.move(step, "Lift clear", (self.xyz[0], -0.188, TRAVEL), seconds=3.1)
            self.move(step, "Approach", (self.xyz[0], -0.49, TRAVEL), seconds=2.7)
        else:
            self.move(step, "Approach", self.xyz, seconds=0.55)

    def move(self, step, label, xyz=None, grip=None, seconds=None):
        if xyz is None:
            xyz = self.xyz
        if grip is None:
            grip = self.grip
        delta = np.asarray(xyz) - self.xyz
        if self.key == "stretch":
            self._wheels(step, label, delta, grip, seconds)
        else:
            self._arm(step, label, delta, grip, seconds)
        self.xyz = self.xyz + delta
        self.grip = grip

    def _wheels(self, step, label, delta, grip, seconds):
        d = self.d
        if seconds is None:
            seconds = max(
                abs(delta[0]) / 0.092 + 0.84,
                abs(delta[1]) / 0.16 + 0.56,
                abs(delta[2]) / 0.145 + 0.52,
                1.12,
            )
        steps = round(seconds * 100)
        start = d.ctrl.copy()
        x, y, z = self.xyz + delta
        target = start.copy()
        target[2] = z + 0.139
        target[3] = -y - 0.121 + d.body("base_link").xpos[1]
        target[7] = grip
        for i in range(steps):
            a = min(1.0, (i + 1) * 1.55 / steps)
            fraction = 0.5 - 0.5 * math.cos(math.pi * a)
            cmd = start + fraction * (target - start)
            base = d.body("base_link")
            yaw = base.xmat[3]
            reach = base.xpos[1] - self.center()[1]
            err = x - self.center()[0] + yaw * reach
            velocity = max(-5.83, min(130 * err, 5.83))
            steer = max(-0.84, min(0.84, 27 * yaw))
            last = (d.ctrl[0] + d.ctrl[1]) * 0.5
            velocity = max(last - 0.25, min(last + 0.25, velocity))
            cmd[0] = velocity + steer
            cmd[1] = velocity - steer
            step(np.clip(cmd, *self.limits), label)

    def _arm(self, step, label, delta, grip, seconds):
        d = self.d
        if seconds is None:
            seconds = max(0.72, np.linalg.norm(delta) / 0.248 + 0.38)
        steps = round(seconds * 100)
        moving = max(1, steps - min(28, steps // 3))
        for i in range(steps):
            a = min(1.0, (i + 1) / moving)
            fraction = a * a * a * (10 + a * (-15 + 6 * a))
            point = self.xyz + fraction * delta
            q = solve(self.key, *point)
            ctrl = np.empty(8)
            ctrl[:7] = q + d.qfrc_bias[:7] / self.gains
            ctrl[7] = self.grip + (grip - self.grip) * fraction
            step(np.clip(ctrl, *self.limits), label)
