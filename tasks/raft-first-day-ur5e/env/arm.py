"""Moves the arm of the UR5e: from posture to posture, or with a thing in the hand along a line in the room. And opens and closes the hand."""

import functools
import math

import numpy as np

from env.ur5e import ALONG, ARM, AROUND, BESIDE, FASTEST, FINGERS, LAG

# the six joints in rad. Each posture comes from a search for one that touches nothing and has room on both sides. The elbow is up, and the wrist comes from above
READY = {
    "folded": (-0.238, -1.685, 2.410, 0.715, 1.696, 0.114),  # hardly anything sticks out over the base
    "level": (-0.341, -1.425, 1.555, 0.685, 1.332, 2.896),  # for a bar that lies and points ahead: 0.56 m in front of the middle of the base and 0.64 m high, with the palm down
    "upright": (-0.462, -1.667, 1.860, 0.647, 1.250, -0.338),  # for what stands: 0.46 m in front and 0.62 m high, with the palm ahead
    "high": (-0.380, -1.520, 1.354, 0.988, 1.305, -0.276),  # the same above all furniture, 0.52 m in front and 0.76 m high
}
AHEAD = {"level": 0.62, "upright": 0.60, "high": 0.66}  # m, how far in front of the middle of the base it works in each of these postures
# how the hand takes each thing: the posture of the arm, how far the hand is turned down and rolled, where its middle is, seen from the grip that env/scene.py names, in the axes of the hand, and what the fingers do
HOLD = {
    "hammer": ("level", 0.0, 0.0, (0.022, 0, 0.003), ALONG),
    "hook": ("level", 0.0, 0.0, (0.035, 0, 0.003), AROUND),
    "plate": ("upright", math.pi / 2, math.pi, (0.012, 0, 0.003), AROUND),  # above the plate and the nails
    "cup": ("upright", math.pi / 2, math.pi, (-0.005, -0.005, 0.016), BESIDE),
    "potato": ("upright", math.pi / 2, math.pi, (-0.049, 0, 0.024), AROUND),  # the index finger goes around it, and the others stay above
}
BACK = np.array([0, 0, 0.15])  # the way that an open hand takes to get off a thing, in its own axes
SHUT_S, BEND = 0.5, 9.0  # s, how long the fingers need from open to closed, and rad/s, how fast the goal of a finger moves at most
LIFT, BLOW, FALL = 0.8, 1.5, (-0.4, 0, -1)  # the share of its full speed at which the arm lifts the hammer, the m/s at which it comes down, and the way it takes
DIP = 0.10  # rad, how far the hammer points down when it hits. The fingers stay off the deck then


class Hand:
    """Opens and closes. Its motors get goals that go on from where they were, so that nothing jumps."""

    def __init__(self, send, step_s):
        self.send, self.step_s, self.grasp, self.share, self.goal = send, step_s, AROUND, 0.0, 0.0
        self.at = np.array([AROUND[0][name] for name in FINGERS])
        self.step()

    def step(self):
        """One step toward open, at 0, or closed, at 1."""
        self.share += max(-self.step_s / SHUT_S, min(self.step_s / SHUT_S, self.goal - self.share))
        ready, shut, when = (np.array([part[name] for name in FINGERS]) for part in self.grasp)
        want = ready + (shut - ready) * np.clip((self.share - when[:, 0]) / (when[:, 1] - when[:, 0]), 0, 1)
        self.at = self.at + np.clip(want - self.at, -BEND * self.step_s, BEND * self.step_s)
        self.send(dict(zip(FINGERS, map(float, self.at))))


@functools.lru_cache(1)
def _body():
    """One robot alone, to work out where its hand is."""
    import mujoco

    from env.ur5e import robot

    model = robot().compile()
    ids = [model.joint(name).id for name in ARM]
    low, high = np.where(model.jnt_limited[ids, None], model.jnt_range[ids], (-9, 9)).T
    return model, mujoco.MjData(model), model.jnt_qposadr[ids], model.jnt_dofadr[ids], low, high


class Arm:
    def __init__(self, send, step_s):
        self.send, self.step_s = send, step_s
        self.fastest, self.lag = np.array(FASTEST), np.array(LAG)
        self.at = np.array(READY["folded"])  # where it should be now
        self.pace = 1.0  # the share of its full speed for the next blow
        self.send(dict(zip(ARM, self.at)))

    def go(self, joints):
        """One step. The motors stay behind a moving goal, so they are told one that is a little ahead."""
        self.send(dict(zip(ARM, map(float, joints + self.lag * (joints - self.at) / self.step_s))))
        self.at = joints

    def to(self, joints, pace=0.9):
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

    def ready(self, name, pace=0.9):
        """Goes to one of the postures above. It never takes the same one with a full turn of the wrist more, or the way back would spill the cup."""
        yield from self.to(np.array(READY[name]), pace)

    def solve(self, point, axes, base, rounds=60):
        """The joints that bring the hand to a point of the room. The columns of `axes` are where it points, the way from its fingers to its heel, and the way into its palm."""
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
            joints = np.clip(joints + A.T @ np.linalg.solve(A @ A.T + 1e-4 * np.eye(6), np.r_[off, 0.3 * turn]) / far, low, high)
        return joints

    def bring(self, point, axes, base):
        """One step toward a point of the room, no faster than the joints can. Says how much of the way it could go."""
        way = self.solve(point, axes, base, rounds=3) - self.at
        share = min(1.0, 1.0 / max(1e-9, max(abs(way) / self.fastest) / self.step_s))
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
