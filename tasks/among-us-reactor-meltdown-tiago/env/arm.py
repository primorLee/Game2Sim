"""Moves the arm of TIAGo: from posture to posture, or with the hand along a line in the room."""

import functools
import math

from env.tiago import ARM

CARRIED = (0.154, 0.150, -1.421, -0.069, 1.699, -1.977, 1.354, 0.230)  # the torso in m and the seven joints in rad. The hand is in front of the chest, and nothing sticks out over the base
# where each kind of work begins. Each posture comes from a search for one that touches nothing on the way in and during
# the work, and that does not hide the hand from the camera in the head
READY = {
    "scanner": (0.151, 1.531, -0.798, -3.182, 1.801, 1.410, -0.293, 0.213),
    "buttons": (0.061, 0.385, 0.153, -1.633, 1.783, -1.690, 0.099, -1.288),
    "lever": (0.188, 0.296, 0.559, -1.913, 1.436, -1.275, 0.985, -1.132),
    "card": (0.295, 0.348, 0.001, -1.566, 1.599, -1.765, -0.027, 0.195),
}
JOINTS = ("torso_lift_joint", *(f"arm_{n}_joint" for n in range(1, 8)))
FASTEST = (0.07, *[1.9] * 7)  # m/s and rad/s


@functools.lru_cache(1)
def _body():
    """One robot alone, to work out where its hand is."""
    import mujoco

    from env.tiago import robot

    model = robot(1).compile()
    ids = [model.joint(name).id for name in JOINTS]
    return model, mujoco.MjData(model), model.jnt_qposadr[ids], model.jnt_dofadr[ids], model.jnt_range[ids].T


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
        steps = max(1, math.ceil(max(abs(way[0]) / FASTEST[0], max(abs(w) / f for w, f in zip(way[1:], FASTEST[1:])) * math.pi / 2, 0.6) / step_s))
        for step in range(1, steps + 1):
            share = (1 - math.cos(math.pi * step / steps)) / 2
            self._go([a + w * (share if k else step / steps) for k, (a, w) in enumerate(zip(start, way))])
            yield

    def bring(self, site, point, along, palm, base, step_s):
        """One step that brings a place on the hand to a point of the room. The fingers point `along`, and the inner side of the hand looks to `palm`."""
        import mujoco
        import numpy as np

        model, data, q, v, (low, high) = _body()
        x, y, heading = base
        c, s = math.cos(heading), math.sin(heading)
        home = lambda a: np.array([c * a[0] + s * a[1], -s * a[0] + c * a[1], a[2]])  # as the robot sees it
        goal = home((point[0] - x, point[1] - y, point[2]))
        axes = [home(along), home(palm)]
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
