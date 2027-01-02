"""Carry a single free wrench across the divider three times."""

from env.layout import BIN_X, GRIP, LANE


def clear(robot):
    sign = robot.sign
    robot.move(1, (BIN_X, sign * 0.037, 0.146), 1.0, "approach bin", 0)
    robot.move(1, (BIN_X, sign * 0.297, 0.146), 1.8, "push bin")
    robot.move(1, (BIN_X, sign * 0.22, 0.146), 0.7, "back away")
    robot.move(1, (0.265, 0, 0.261), 1.2, "clear lane", 230)


def open_grille(robot):
    y = robot.sign * LANE
    robot.move(0, (-0.216, y, 0.243), 1.65, "reach grille", 230)
    robot.move(0, (-0.216, y, 0.156), 0.85, "align handle")
    robot.wait(0.3)
    robot.move(0, None, 0.50, "grip handle", 0)
    for j in range(1, 6):
        y = robot.sign * (LANE + 0.051 * j)
        robot.move(0, (-0.216, y, 0.156), 0.44, "open vent")
    robot.wait(0.70)
    robot.move(0, None, 0.5, "release handle", 230)
    robot.move(0, (-0.216, y, 0.239), 0.72, "clear grille")
    robot.move(0, (-0.32, 0, 0.238), 1.55, "return to bench")
    robot.move(
        0, (robot.pickup[0] - GRIP, robot.pickup[1], 0.178), 0.95, "approach wrench"
    )
    robot.wait(0.25)


def relay(robot, gate=False, drop=False, wrong_cell=False, skip_check=False):
    clear(robot)
    open_grille(robot)
    robot.move(1, (0.335, -robot.sign * 0.26, 0.19), 1.45, "distract lookout", 230)
    robot.wait(0.35)
    h = 0.149
    y = robot.sign * LANE * (-1 if gate else 1)
    x0, y0 = robot.pickup
    dest_x, dest_y = robot.tray
    robot.move(0, (x0 - GRIP, y0, 0.035), 1.0, "reach wrench")
    robot.wait(0.4)
    robot.move(0, None, 0.55, "grasp", 0)
    robot.move(0, (x0 - GRIP, y0, h), 1.0, "lift")
    robot.move(1, (0.265, 0, 0.261), 1.35, "return from lookout")
    robot.move(0, (-0.387, y, h), 1.15, "choose opening")
    robot.wait(0.25)
    robot.move(0, (-GRIP, y, h), 1.4, "offer")
    robot.wait(0.4)
    if drop:
        robot.move(0, (-GRIP, y, 0.093), 0.7, "rest on sill")
        robot.wait(0.35)
        robot.move(0, None, 0.5, "let go", 230)
        robot.move(0, (-GRIP, y, 0.235), 0.85, "withdraw")
        robot.move(0, (-0.28, 0, 0.228), 1.2, "clear wall")
        robot.move(1, (GRIP, y, 0.236), 1.25, "reach across")
        robot.move(1, (GRIP, y, 0.0825), 0.9, "align")
        robot.wait(0.35)
        robot.move(1, None, 0.6, "receive", 0)
        robot.move(1, (GRIP, y, h), 0.8, "lift from sill")
    else:
        robot.move(1, (GRIP, y, 0.236), 1.25, "reach across")
        robot.move(1, (GRIP, y, h - 0.006), 0.7, "align")
        robot.wait(0.33)
        robot.move(1, None, 0.6, "receive", 0)
        robot.move(0, None, 0.5, "let go", 230)
        robot.move(0, (-GRIP, y, 0.235), 0.75, "withdraw")
        robot.move(0, (-0.28, 0, 0.228), 1.2, "clear wall")
    robot.move(1, (0.387, y, h), 1.4, "pull through")
    robot.move(1, (0.365, y, 0.266), 1.1, "raise above bin")
    robot.travel(1)
    robot.move(1, (0.387, y, h), 1.0, "approach bars")
    # A must clear inspection empty-handed before B can offer the tool back.
    if not skip_check:
        inspect_empty(robot, 0, -robot.sign)
    bars = -robot.sign * LANE
    transfer(robot, 1, bars, h)
    inspect_empty(robot, 1, -robot.sign)
    robot.travel(2)
    # A's hand now carries the wrench. The occupied cell varies independently.
    free = robot.free * LANE * (-1 if wrong_cell else 1)
    transfer(robot, 0, free, h)
    robot.move(1, (dest_x + GRIP, dest_y, h), 1.2, "carry")
    # As elsewhere this is a privileged baseline. Compensate for drift
    # accumulated across the three real grasps before descending.
    dx, dy = robot.delivery_offset()
    dest_x += dx
    dest_y += dy
    robot.move(1, (dest_x + GRIP, dest_y, 0.044), 1.0, "place")
    robot.wait(0.40)
    robot.move(1, None, 0.5, "release", 230)
    robot.move(1, (dest_x + GRIP, dest_y, 0.195), 0.8, "retract")
    robot.wait(0.7)


def inspect_empty(robot, side, sign):
    x = 0.335 if side else -0.335
    robot.move(side, (x, sign * 0.26, 0.19), 1.3, "empty hand check", 230)
    robot.wait(0.4)
    robot.move(side, (x, 0, 0.245), 1.1, "leave checkpoint")


def transfer(robot, source, y, h):
    dest = 1 - source
    s = 1 if source else -1
    robot.move(source, (s * 0.402, y, h), 1.65, "line up with bars")
    robot.wait(0.28)
    # Keep the fork clear of both jambs by following a straight approach.
    for j in range(1, 5):
        x = 0.402 + (GRIP - 0.402) * j / 4
        robot.move(source, (s * x, y, h), 0.55, "offer through bars")
    robot.wait(0.4)
    robot.move(dest, (-s * GRIP, y, 0.236), 1.4, "reach across")
    robot.move(dest, (-s * GRIP, y, h - 0.010), 0.78, "align with grip")
    robot.wait(0.35)
    robot.move(dest, None, 0.65, "take load", 0)
    robot.move(source, None, 0.55, "release after overlap", 230)
    robot.move(source, (s * GRIP, y, 0.235), 0.8, "withdraw")
    robot.move(source, (s * 0.3, 0, 0.24), 1.25, "clear wall")
    robot.move(dest, (-s * 0.395, y, h), 1.55, "extract from bars")


def occupied_cell(robot):
    relay(robot, wrong_cell=True)


def unchecked(robot):
    relay(robot, skip_check=True)


def win(robot):
    relay(robot)


def lose(robot):
    relay(robot, gate=True)


def shortcut(robot):
    relay(robot, drop=True)


def nothing(robot):
    robot.wait(120.0)


class OneSide:
    """Hold one robot at its reset command while the other runs its own moves."""

    def __init__(self, robot, active):
        self.free = robot.free
        self.robot = robot
        self.active = active
        self.sign, self.pickup, self.tray = robot.sign, robot.pickup, robot.tray

    def travel(self, bay):
        # A solo controller cannot issue commands to the partner's rail.
        self.robot.wait(4.95)

    def delivery_offset(self):
        return self.robot.delivery_offset()

    def move(self, side, position, seconds, action, grip=None):
        if side == self.active:
            self.robot.move(side, position, seconds, action, grip)
        else:
            self.robot.wait(seconds)

    def wait(self, seconds):
        self.robot.wait(seconds)


def sender_only(robot):
    relay(OneSide(robot, 0))


def receiver_only(robot):
    relay(OneSide(robot, 1))
