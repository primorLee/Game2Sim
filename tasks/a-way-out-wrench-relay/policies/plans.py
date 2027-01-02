"""The two strategies change only the destination opening for the transfer."""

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
    robot.move(0, (robot.pickup[0] - GRIP, robot.pickup[1], 0.178), 0.95, "approach wrench")
    robot.wait(0.25)


def relay(robot, gate=False, drop=False):
    clear(robot)
    open_grille(robot)
    h = 0.149
    y = robot.sign * LANE * (-1 if gate else 1)
    x0, y0 = robot.pickup
    dest_x, dest_y = robot.tray
    robot.move(0, (x0 - GRIP, y0, 0.035), 1.0, "reach wrench")
    robot.wait(0.4)
    robot.move(0, None, 0.55, "grasp", 0)
    robot.move(0, (x0 - GRIP, y0, h), 1.0, "lift")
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
        robot.move(1, (GRIP, y, 0.087), 0.9, "align")
        robot.wait(0.35)
        robot.move(1, None, 0.6, "receive", 0)
        robot.move(1, (GRIP, y, h), 0.8, "lift from sill")
    else:
        robot.move(1, (GRIP, y, 0.236), 1.25, "reach across")
        robot.move(1, (GRIP, y, h), 0.7, "align")
        robot.wait(0.33)
        robot.move(1, None, 0.6, "receive", 0)
        robot.move(0, None, 0.5, "let go", 230)
        robot.move(0, (-GRIP, y, 0.235), 0.75, "withdraw")
        robot.move(0, (-0.28, 0, 0.228), 1.2, "clear wall")
    robot.move(1, (0.387, y, h), 1.4, "pull through")
    robot.move(1, (dest_x + GRIP, dest_y, h), 1.2, "carry")
    robot.move(1, (dest_x + GRIP, dest_y, 0.044), 1.0, "place")
    robot.wait(0.40)
    robot.move(1, None, 0.5, "release", 230)
    robot.move(1, (dest_x + GRIP, dest_y, 0.195), 0.8, "retract")
    robot.wait(0.7)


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
        self.robot = robot
        self.active = active
        self.sign, self.pickup, self.tray = robot.sign, robot.pickup, robot.tray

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
