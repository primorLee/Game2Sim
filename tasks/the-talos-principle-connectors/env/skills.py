"""The skills that every plan shares: drive, reach, grip, lift, place, press, let go, wait.

Each skill runs the simulation until it is done, and raises RoundOver as soon as the round has ended, so
that a plan never has to check. A skill reports what a person would notice, such as "the fingers closed on
something", and never whether the grip holds.
"""

import math

import numpy as np

from env import layout as L
from env.sim import CONTROL_S, DRIVE_A, DRIVE_V, GRIP_CLOSED, GRIP_OPEN, HOME, TURN_A, TURN_V, wrap

ABOVE = 0.10          # m above the top of the handle, before the hand goes down
GRASP_DOWN = 0.012    # m below the top of the handle, where the finger pads close. The palm then clears the link button
LIFT = 0.10           # m the hand lifts what it holds, for carrying
PRESS_DEPTH = 0.010   # m below the top of the link button where the closed fingers push it to (travel 8 mm)
CARRY_V = 0.5         # m/s while carrying a connector, own choice


class RoundOver(Exception):
    """The round has ended. The plan stops here."""


class Skills:
    def __init__(self, sim, game):
        self.sim, self.game = sim, game
        self.action = "standing"       # what the robot is doing now, for the recording and the video

    # --- time ---
    def tick(self):
        if self.game.over:
            raise RoundOver()
        self.sim.step()
        if self.game.over:
            raise RoundOver()

    def wait(self, seconds, action="waiting"):
        self.action = action
        for _ in range(int(round(seconds / CONTROL_S))):
            self.tick()

    def wait_until(self, condition, longest):
        """Waits until condition() holds, at most `longest` seconds. Returns whether it held."""
        self.action = "waiting"
        for _ in range(int(round(longest / CONTROL_S))):
            if condition():
                return True
            self.tick()
        return condition()

    # --- base ---
    def drive(self, route, v=DRIVE_V):
        """Drives through a list of (x, y, yaw) poses. The speed never jumps, also not between two parts of a route."""
        self.action = "driving"
        for goal in route:
            self._drive_to(np.array(goal, dtype=float), v)
        for _ in range(30):            # let it settle
            self.tick()

    def _drive_to(self, goal, v):
        sim = self.sim
        start = sim.base_goal.copy()
        d = goal[:2] - start[:2]
        dist = float(np.hypot(*d))
        turn = wrap(goal[2] - start[2])
        slow = v < DRIVE_V            # carrying: gentler, so that the tripod does not swing (own choice)
        T = L.move_time(dist, turn, v, DRIVE_A * (0.5 if slow else 1), TURN_V * (0.5 if slow else 1), TURN_A * (0.5 if slow else 1))
        n = int(math.ceil(T / CONTROL_S))
        # s(u) = 10u^3 - 15u^4 + 6u^5 has zero speed and acceleration at both ends
        for k in range(1, n + 1):
            u = k / n
            s = 10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5
            s_dot = (30 * u ** 2 - 60 * u ** 3 + 30 * u ** 4) / T
            sim.base_goal[:] = (start[0] + d[0] * s, start[1] + d[1] * s, start[2] + turn * s)
            sim.base_ff[:] = (d[0] * s_dot, d[1] * s_dot, turn * s_dot)
            self.tick()
        sim.base_ff[:] = 0
        sim.base_goal[:] = (goal[0], goal[1], start[2] + turn)

    # --- arm ---
    def move_hand(self, pos, yaw, speed=0.25, settle=0.3, action="reaching"):
        """Moves the finger point along a straight line to `pos`, pointing down, fingers across `yaw`."""
        self.action = action
        sim = self.sim
        start, _ = sim.tcp()
        pos = np.asarray(pos, dtype=float)
        dist = float(np.linalg.norm(pos - start))
        n = max(1, int(math.ceil(dist / speed / CONTROL_S)))
        yaw = self.nearest_grip(yaw)
        for k in range(1, n + 1):
            u = k / n
            s = 10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5
            sim.arm_target, _, _ = sim.ik(start + (pos - start) * s, yaw, q=sim.arm_target, iters=5)
            self.tick()
        sim.arm_target, _, _ = sim.ik(pos, yaw, q=sim.arm_target)
        for _ in range(int(settle / CONTROL_S)):
            self.tick()
        p, _ = sim.tcp()
        return float(np.linalg.norm(p - pos))

    def nearest_grip(self, yaw):
        """A two-finger grip is the same when turned by half a turn. Take the one closer to the hand now."""
        _, R = self.sim.tcp()
        now = math.atan2(R[1, 1], R[0, 1])
        return now + wrap(yaw - now) if abs(wrap(yaw - now)) <= math.pi / 2 else now + wrap(yaw + math.pi - now)

    def tuck(self, seconds=1.5):
        """Back to the carrying pose, in joint space."""
        self.action = "tucking"
        sim = self.sim
        q0 = np.array([sim.data.qpos[a] for a in sim.arm_q])
        n = int(seconds / CONTROL_S)
        for k in range(1, n + 1):
            u = k / n
            s = 10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5
            sim.arm_target = q0 + (HOME - q0) * s
            self.tick()

    def close(self, seconds=0.8):
        self.sim.grip = GRIP_CLOSED
        self.wait(seconds, "gripping")
        return self.sim.gripper_width() > 0.01       # the fingers stopped on something

    def open(self, seconds=0.6):
        self.sim.grip = GRIP_OPEN
        self.wait(seconds, "letting go")

    # --- what the plans build from these ---
    def go(self, pose, carrying=False, through_door=False, avoid=()):
        """Drives from where the base stands now to `pose`, by layout.route. Carrying, it keeps room for the connector.
        `avoid`: names of items on the floor to drive around."""
        here = tuple(self.sim.base_goal)
        points = [tuple(self.sim.item_pos(n)[:2]) for n in avoid]
        way = L.route(self.sim.layout, here, tuple(pose), carrying=carrying, through_door=through_door, avoid=points)
        if way is None:
            raise RuntimeError(f"no route from {here} to {pose}")
        self.drive(way, v=CARRY_V if carrying else DRIVE_V)

    def grip_point(self, name):
        """Where the hand closes on an item: the handle of a connector, the long bar of the sigil. And the top of it."""
        sim = self.sim
        p = sim.item_pos(name)
        R = sim.data.xmat[sim.items[name]].reshape(3, 3)
        if name == "sigil":
            top = p[2] + L.SIGIL["half"][2]
            return p, top
        knob = p + R @ np.array([0.0, 0.0, L.CONNECTOR["knob_z"][1]])
        return knob, knob[2]

    def pick(self, name, lift=LIFT):
        """Grips the item from above and lifts it by `lift`. Returns whether the fingers closed on something."""
        c, top = self.grip_point(name)
        yaw = self.sim.base_pose()[2] + math.pi / 2
        self.open(0.3)
        self.move_hand([c[0], c[1], top + ABOVE], yaw, speed=0.35, settle=0.5)
        self.move_hand([c[0], c[1], top - GRASP_DOWN], yaw, speed=0.10)
        closed = self.close()
        self.move_hand([c[0], c[1], top - GRASP_DOWN + lift], yaw, speed=0.08, settle=0.5, action="lifting")
        self.action = "carrying"
        return closed

    def hold_in_front(self):
        """Keeps what the hand holds REACH in front of the base, where it was lifted. The arm keeps this pose while driving."""
        self.action = "carrying"

    def place(self, x, y):
        """Lowers a held connector until its foot is 4 mm over the floor at (x, y), lets go, and lifts the hand away."""
        yaw = self.nearest_grip(self.sim.base_pose()[2] + math.pi / 2)
        tcp_z = 0.004 + L.KNOB_TOP - GRASP_DOWN
        self.move_hand([x, y, tcp_z + LIFT], yaw, speed=0.15, settle=0.8)
        self.move_hand([x, y, tcp_z], yaw, speed=0.05, settle=0.5, action="placing")
        self.open(0.8)
        p, _ = self.sim.tcp()
        self.move_hand([p[0], p[1], L.CAP_TOP + 0.08], yaw, speed=0.15, settle=0.2)

    def press_link(self, name):
        """Closes the hand and pushes the link button on the head of a standing connector, then lifts and tucks."""
        c, _ = self.grip_point(name)
        top = c[2] + L.CAP_TOP - L.KNOB_TOP
        yaw = self.sim.base_pose()[2] + math.pi / 2
        self.sim.grip = GRIP_CLOSED
        self.move_hand([c[0], c[1], top + 0.08], yaw, speed=0.2, settle=0.4)
        self.move_hand([c[0], c[1], top + 0.01], yaw, speed=0.05, settle=0.2)
        self.move_hand([c[0], c[1], top - PRESS_DEPTH], yaw, speed=0.02, settle=0.4, action="pressing")
        self.move_hand([c[0], c[1], top + 0.08], yaw, speed=0.08, settle=0.1)
        self.sim.grip = GRIP_OPEN
        self.tuck()
