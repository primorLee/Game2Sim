"""Low-level servos shared by the scripted plans and the camera tools."""

from math import hypot

import numpy as np

from .layout import START

JOINTS = np.r_[3:10, 15:22]
MOTORS = np.r_[0:7, 8:15]


def reset(m, d, source, first):
    import mujoco as mj

    d.qpos[JOINTS] = np.r_[first[:7], first[12:19]]
    d.qpos[[1, 13]] = source[0][1] - START
    d.qpos[[10, 11, 22, 23]] = 0.038
    d.qpos[24:].reshape(-1, 7)[:, :3] = np.array(source) + [0, 0, 0.0002]
    mj.mj_forward(m, d)


def traction(d, j, cmd, vx, vy, turn):
    mag = hypot(vx, vy)
    if mag > 0.84:
        vx *= 0.84 / mag
        vy *= 0.84 / mag
    fx = 3400 * (vx - d.qvel[j])
    fy = 3400 * (vy - d.qvel[j + 1])
    f = hypot(fx, fy)
    scale = 240 / f if f > 240 else 1
    torque = 350 * (min(0.7, max(-0.7, turn)) - d.qvel[j + 2])
    d.ctrl[cmd] = scale * fx
    d.ctrl[cmd + 1] = scale * fy
    d.ctrl[cmd + 2] = min(48, max(-48, torque))


def command(d, ref, gains, velocity=False):
    for start, slot, j, b in ((0, 0, 0, 16), (12, 8, 12, 19)):
        d.ctrl[slot : slot + 8] = ref[start : start + 8]
        x, y, dx, dy = ref[start + 8 : start + 12]
        if velocity:
            traction(d, j, b, x, y, dx)
        else:
            traction(
                d,
                j,
                b,
                dx + 7 * (x - d.qpos[j]),
                dy + 7 * (y - d.qpos[j + 1]),
                -7 * d.qpos[j + 2],
            )
    d.ctrl[MOTORS] += d.qfrc_bias[JOINTS] / gains
