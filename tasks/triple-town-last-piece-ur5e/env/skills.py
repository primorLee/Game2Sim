"""The skills that every plan shares: drive, reach, grip, lift, place, press, let go, wait.

Each skill runs the simulation until it is done, and raises RoundOver as soon as the round has ended, so
that a plan never has to check. A skill reports what a person would notice, such as "the fingers closed on
something", and never whether the grip holds.
"""

import math

import numpy as np

from env import layout as L
from env.sim import CONTROL_S, DRIVE_A, DRIVE_V, GRIP_CLOSED, GRIP_LOOSE, GRIP_OPEN, GRIP_WIDE, HOME, TURN_A, TURN_V, wrap
from env.robot import WRIST_FROM

ABOVE = 0.12          # m above the place where the hand works, before it goes down
PLACE_ABOVE = 0.09    # m above the place where a piece is laid, before it goes down. ABOVE lies out of reach over the far row, where the arm stopped hard and the peg slipped in the fingers
SETTLE_ABOVE = 0.05   # m above the place where a piece is laid, where the hand waits before the last part: its foot is above every model
GRASP_Z = L.TALL - 0.014      # m above the foot of a piece: where the finger pads close on the peg, above every model
LIFT = 0.16           # m above the counter, for carrying
PRESS_DEPTH = 0.012   # m below the top of a button cap where the closed fingers push it to
TURN_HAND = 1.2       # rad/s: how fast the hand turns about the vertical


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
        T = L.move_time(dist, turn, v, DRIVE_A, TURN_V, TURN_A)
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
    def hand_yaw(self):
        _, R = self.sim.tcp()
        return math.atan2(R[1, 1], R[0, 1])

    def straight(self):
        """The direction in which the fingers open when the hand is not turned against the base."""
        return self.sim.base_pose()[2] - math.pi / 2

    def _off_straight(self, yaw):
        """How far the hand is turned from straight, from WRIST_FROM to 2 pi more (env/robot.py), which is what the last joint can do from there."""
        a = wrap(yaw - self.straight())
        return a + 2 * math.pi if a < WRIST_FROM else a

    def move_hand(self, pos, yaw, speed=0.25, settle=0.3, action="reaching"):
        """Moves the finger point along a straight line to `pos`, pointing down, and turns the fingers to `yaw` on the way."""
        self.action = action
        sim = self.sim
        start, _ = sim.tcp()
        yaw0 = self.hand_yaw()
        turn = self._off_straight(yaw) - self._off_straight(yaw0)
        pos = np.asarray(pos, dtype=float)
        dist = float(np.linalg.norm(pos - start))
        n = max(1, int(math.ceil(max(dist / speed, abs(turn) / TURN_HAND) / CONTROL_S)))
        for k in range(1, n + 1):
            u = k / n
            s = 10 * u ** 3 - 15 * u ** 4 + 6 * u ** 5
            sim.arm_target, _, _ = sim.ik(start + (pos - start) * s, yaw0 + turn * s, q=sim.arm_target, iters=5)
            self.tick()
        for _ in range(int(settle / CONTROL_S)):
            sim.arm_target, _, _ = sim.ik(pos, yaw0 + turn, q=sim.arm_target, iters=5)
            self.tick()
        p, _ = sim.tcp()
        return float(np.linalg.norm(p - pos))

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

    def open(self, seconds=0.6, wide=True):
        """Opens the hand. Not wide: just enough to let go of a peg, so that the fingers stay clear of the pieces beside it."""
        self.sim.grip = GRIP_WIDE if wide else GRIP_LOOSE
        self.wait(seconds, "letting go")

    # --- what the plans build from these ---
    def go(self, pose):
        """Drives from where the base stands now to `pose`, by layout.route."""
        here = tuple(self.sim.base_goal)
        self.drive(L.route(here, tuple(pose)))

    def pick(self, name):
        """Grips the peg of a piece from above and lifts it. Returns whether the fingers closed on something."""
        sim = self.sim
        c = sim.piece_pos(name)
        side = wrap(sim.piece_yaw(name) - self.straight())                 # the peg is square: take its nearest pair of sides
        side -= round(side / (math.pi / 2)) * (math.pi / 2)
        return self.grasp_at(c[0], c[1], c[2], self.straight() + side)

    def grasp_at(self, x, y, foot_z, yaw):
        """Goes down over (x, y), closes the hand where the peg of a piece with its foot at foot_z would be, and lifts."""
        z = foot_z + GRASP_Z
        self.open(0.3)
        self.move_hand([x, y, z + ABOVE], yaw, speed=0.35, settle=0.3)
        self.move_hand([x, y, z], yaw, speed=0.10)
        closed = self.close()
        self.move_hand([x, y, L.COUNTER_Z + LIFT], yaw, speed=0.15, settle=0.1, action="lifting")
        self.action = "carrying"
        return closed

    def place(self, x, y):
        """Lowers what the hand holds over (x, y) until its foot is 2 mm over the board, lets go, and backs off straight up."""
        yaw = self.straight()
        z = L.BOARD_Z + 0.002 + GRASP_Z
        self.move_hand([x, y, z + PLACE_ABOVE], yaw, speed=0.25, settle=0.3, action="carrying")
        # the hand stops once more where the foot is just above the highest model beside it, until it stands over the middle of the cell
        self.move_hand([x, y, z + SETTLE_ABOVE], yaw, speed=0.08, settle=0.6, action="placing")
        self.move_hand([x, y, z], yaw, speed=0.05, action="placing")
        self.open(0.5, wide=False)
        self.move_hand([x, y, z + 0.10], yaw, speed=0.2, settle=0.1, action="backing off")
        self.tuck()

    def press(self, x, y):
        """Closes the hand and pushes a button on a counter down with the finger tips, then lifts."""
        top = L.BUTTON_TOP
        yaw = self.straight()
        self.sim.grip = GRIP_CLOSED
        self.move_hand([x, y, top + 0.10], yaw, speed=0.3, settle=0.3)
        self.move_hand([x, y, top + 0.01], yaw, speed=0.1, settle=0.1)
        self.move_hand([x, y, top - PRESS_DEPTH], yaw, speed=0.03, settle=0.3, action="pressing")
        self.move_hand([x, y, top + 0.10], yaw, speed=0.1, settle=0.1)
        self.sim.grip = GRIP_OPEN
        self.tuck()
