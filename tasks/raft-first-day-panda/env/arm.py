"""Moves the arm of the Panda: from posture to posture, or with a thing in the hand along a line in the room."""

import functools
import math

import numpy as np

from env.panda import ARM, FASTEST, LAG

# the seven joints in rad. Each posture comes from a search for one that touches nothing and has room on both sides
READY = {
    "folded": (0.0, -1.5, 0.0, -1.7, 0.0, 1.0, 0.785),  # high above the base, the hand 0.37 m in front of its middle
    "level": (0.0, -1.236, 0.0, -2.611, 0.0, 2.160, 0.785),  # the hand 0.54 m in front of the middle of the base, 0.58 m high, and straight down
    "high": (0.0, -1.298, 0.0, -2.091, 0.0, 1.578, 0.785),  # the same above all furniture, 0.80 m high
    "down": (0.0, -1.075, 0.0, -2.100, 0.0, 1.810, 0.785),  # 0.62 m in front and 0.72 m high
}
LIKED = (0.0, -0.4, 0.0, -2.0, 0.0, 2.4, 0.785)  # the arm keeps close to this one while it works: bent in one plane, with the elbow up
AHEAD = {"level": 0.66, "high": 0.68, "down": 0.62, "cup": 0.66}  # m, how far in front of the middle of the base it works in each of these postures, and takes the cup from under the spout
TILT = math.radians(90)  # the hand points straight down when it holds a level tool or cup, because its wrist hardly bends up
AXLE, POUR = 0.0, 0.08  # how far down the line points about which it turns the cup over, and how high over the rim it pours, in m. The whole hand swings to the side, and it is 0.2 m wide
HOLDS = {"hammer": (0.07, 0, -0.007)}  # m, where it takes a thing, seen from its grip. The hammer gets lighter for the wrist closer to its head, and it creeps down a little with each blow
LIFT, BLOW, FALL = 0.5, 1.1, (-1.5, 0, -1)  # the share of its full speed at which the arm lifts the hammer, the m/s at which it comes down if it can, and the way it takes. Straight down, the hammer slides out of the hand
SOONER = -0.03  # the share of the way by which the arm stops before the nail. Its own weight takes it the rest, and the hammer does not turn in the hand


@functools.lru_cache(1)
def _body():
    """One robot alone, to work out where its hand is."""
    import mujoco

    from env.panda import robot

    model = robot().compile()
    ids = [model.joint(name).id for name in ARM]
    low, high = model.jnt_range[ids].T
    return model, mujoco.MjData(model), model.jnt_qposadr[ids], model.jnt_dofadr[ids], low, high


class Arm:
    def __init__(self, send, step_s):
        self.send, self.step_s = send, step_s
        self.fastest, self.lag = np.array(FASTEST), np.array(LAG)
        self.at, self.rest = np.array(READY["folded"]), np.array(LIKED)  # where it should be now, and the posture that it likes
        self.pace = 1.0  # the share of its full speed for the next blow
        self.send(dict(zip(ARM, self.at)))

    def go(self, joints):
        """One step. The motors stay behind a moving goal, so they are told one that is a little ahead."""
        self.send(dict(zip(ARM, map(float, joints + self.lag * (joints - self.at) / self.step_s))))
        self.at = joints

    def to(self, joints, pace=0.8):
        """From joint to joint, as fast as the slowest one allows, with a soft start and end."""
        start, way = self.at, joints - self.at
        steps = max(1, math.ceil(max(abs(way) / self.fastest) * 1.5 / pace / self.step_s))
        for step in range(1, steps + 1):
            share = step / steps
            self.go(start + way * share * share * (3 - 2 * share))
            yield
        self.go(self.at)

    def wind_up(self, joints, tool, way, far):
        """Where a blow begins that ends in this posture and goes along `way`, in the eyes of the base, `far` seconds long. `tool` is the place that hits, as the hand sees it."""
        import mujoco

        model, data, q, v, low, high = _body()
        data.qpos[q] = joints
        mujoco.mj_kinematics(model, data)
        mujoco.mj_comPos(model, data)
        site, move = model.site("tip").id, np.zeros((3, model.nv))
        mujoco.mj_jac(model, data, move, None, data.site_xpos[site] + data.site_xmat[site].reshape(3, 3) @ tool, model.site_bodyid[site])
        J, strong = move[:, v], np.diag(self.fastest ** 2)
        turn = strong @ J.T @ np.linalg.solve(J @ strong @ J.T + 1e-4 * np.eye(3), np.asarray(way))
        turn = turn / max(abs(turn) / self.fastest)
        self.pace = min(1.0, BLOW / -(J @ turn)[2])
        return np.clip(joints - far * self.pace * turn, low, high)

    def swing(self, joints, met, over, start_s=0.2):
        """Like to(), but at the speed of a blow at the end. It stops when something is met, or when it has gone this much further than the whole way."""
        start, way = self.at, joints - self.at
        top, share, speed = self.pace * min(self.fastest / np.maximum(1e-9, abs(way))), 0.0, 0.0
        while share < 1 + over and not met():
            speed = min(top, speed + top * self.step_s / start_s)
            share = min(1 + over, share + 0.97 * speed * self.step_s)
            self.go(start + way * share)
            yield

    def ready(self, name, pace=0.8):
        """Goes to one of the postures above."""
        yield from self.to(np.array(READY[name]), pace)

    def solve(self, point, axes, base, rounds=60):
        """The joints that bring the hand to a point of the room. The columns of `axes` are where it points, where its left finger is, and where its camera is."""
        import mujoco

        model, data, q, v, low, high = _body()
        c, s = math.cos(base[2]), math.sin(base[2])
        home = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])  # as the robot sees it
        goal, want = home @ (np.asarray(point) - (base[0], base[1], 0)), home @ axes
        joints, site = self.at, model.site("tip").id
        move, spin = np.zeros((3, model.nv)), np.zeros((3, model.nv))
        for _ in range(rounds):
            data.qpos[q] = joints
            mujoco.mj_kinematics(model, data)
            mujoco.mj_comPos(model, data)
            now = data.site_xmat[site].reshape(3, 3)
            off, turn = goal - data.site_xpos[site], 0.5 * np.cross(now.T, want.T).sum(0)
            far = max(1.0, np.linalg.norm(off) / 0.1, np.linalg.norm(turn) / 0.3)
            mujoco.mj_jacSite(model, data, move, spin, site)
            A = np.vstack([move[:, v], 0.3 * spin[:, v]])
            back = A.T @ np.linalg.inv(A @ A.T + 1e-3 * np.eye(6))
            joints = joints + back @ np.r_[off, 0.3 * turn] / far
            joints = np.clip(joints + 0.1 * (np.eye(len(q)) - back @ A) @ (self.rest - joints), low, high)
        return joints

    def bring(self, point, axes, base):
        """One step toward a point of the room, no faster than the joints can. Says how much of the way it could go."""
        way = self.solve(point, axes, base, rounds=3) - self.at
        share = min(1.0, 0.9 / max(1e-9, max(abs(way) / self.fastest) / self.step_s))
        self.go(self.at + way * share)
        return share

    def hand(self, base):
        """Where the hand is in the room, and its axes, if the motors have followed."""
        import mujoco

        model, data, q, *_ = _body()
        data.qpos[q] = self.at
        mujoco.mj_kinematics(model, data)
        c, s = math.cos(base[2]), math.sin(base[2])
        out = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
        return out @ data.site("tip").xpos + (base[0], base[1], 0), out @ data.site("tip").xmat.reshape(3, 3)
