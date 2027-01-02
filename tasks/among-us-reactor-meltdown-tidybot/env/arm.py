"""Moves the arm of TidyBot: from posture to posture, or with the gripper along a line in the room."""

import functools
import math

from env.tidybot import ARM

CARRIED = (0.0, -0.35, 3.14, -2.55, 0.0, -0.87, 1.57)  # the seven joints in rad, folded as in the model, so that nothing sticks out over the base
# where each kind of work begins. Each posture comes from a search for one that touches nothing on the way in and during the work
READY = {
    "scanner": (0.027, -0.126, 3.125, -1.815, 0.098, 0.119, 1.472),
    "buttons": (-0.093, 0.184, 3.255, -2.133, 0.026, 0.744, 1.532),
    "lever": (-0.72, -0.401, 3.452, -1.52, 0.891, -0.565, 0.895),
    "card": (-1.33, -0.424, 4.475, -1.706, -0.42, 0.042, 2.404),
}
FASTEST = (*[1.39] * 4, *[1.22] * 3)  # rad/s, the limits of the Kinova Gen3


@functools.lru_cache(1)
def _body():
    """One robot alone, to work out where its hand is."""
    import mujoco

    from env.tidybot import robot

    model = robot(1).compile()
    ids = [model.joint(name).id for name in ARM]
    limits = [(low, high) if limited else (-7, 7) for (low, high), limited in zip(model.jnt_range[ids], model.jnt_limited[ids])]  # four joints turn without an end
    return model, mujoco.MjData(model), model.jnt_qposadr[ids], model.jnt_dofadr[ids], tuple(zip(*limits))


class Arm:
    def __init__(self, send):
        self.send, self.at = send, CARRIED  # what the motors were told last
        self.send(dict(zip(ARM, self.at)))

    def _go(self, joints):
        self.at = joints
        self.send(dict(zip(ARM, map(float, joints))))

    def to(self, posture, step_s):
        """From joint to joint, as fast as the slowest one allows."""
        start, way = self.at, [b - a for a, b in zip(self.at, posture)]
        steps = max(1, math.ceil(max(max(abs(w) / f for w, f in zip(way, FASTEST)) * math.pi / 2, 0.6) / step_s))
        for step in range(1, steps + 1):
            share = (1 - math.cos(math.pi * step / steps)) / 2
            self._go([a + w * share for a, w in zip(start, way)])
            yield

    def bring(self, site, point, along, left, base, step_s):
        """One step that brings a place on the gripper to a point of the room. The gripper points `along`, and its left finger is on the side `left`."""
        import mujoco
        import numpy as np

        model, data, q, v, (low, high) = _body()
        x, y, heading = base
        c, s = math.cos(heading), math.sin(heading)
        home = lambda a: np.array([c * a[0] + s * a[1], -s * a[0] + c * a[1], a[2]])  # as the robot sees it
        goal = home((point[0] - x, point[1] - y, point[2]))
        axes = [home(along), home(left)]
        axes.append(np.cross(*axes))
        last, most = np.array(self.at), np.array(FASTEST) * step_s
        joints = last
        for _ in range(4):
            data.qpos[q] = joints
            mujoco.mj_kinematics(model, data)
            mujoco.mj_comPos(model, data)
            at, now = data.site(site).xpos, data.site(site).xmat.reshape(3, 3)
            off, turn = goal - at, 0.5 * sum(np.cross(now[:, k], axes[k]) for k in range(3))
            move, spin = np.zeros((3, model.nv)), np.zeros((3, model.nv))
            mujoco.mj_jacSite(model, data, move, spin, model.site(site).id)
            A = np.vstack([move[:, v], 0.3 * spin[:, v]])
            joints = np.clip(joints + A.T @ np.linalg.solve(A @ A.T + 1e-4 * np.eye(6), np.r_[off, 0.3 * turn]), low, high)
        self._go(np.clip(joints, last - most, last + most))

    def hand(self, site, base):
        """Where a place on the hand is, in the room, if the motors have followed."""
        import mujoco
        import numpy as np

        model, data, q, _, _ = _body()
        data.qpos[q] = self.at
        mujoco.mj_kinematics(model, data)
        x, y, heading = base
        px, py, pz = data.site(site).xpos
        return np.array([x + math.cos(heading) * px - math.sin(heading) * py, y + math.sin(heading) * px + math.cos(heading) * py, pz])
