"""Route planning uses only a published map and the robot's own sensors."""

from math import sin

from env.walk import clip

# Left shoulder, elbow and wrist poses in radians. These are two arm setpoints.
# Base travel, compliance, contact, angle and the end of a trial are simulated.
READY = (0.161, 0.086, -0.093, -0.181, 1.498, 0.063, 1.554)
EXTEND = (-0.878, 0.115, 0.228, 1.198, 1.567, -0.015, 1.603)


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)


def drive(body, v):
    obs = body.read()
    yaw = obs["heading"]
    lateral = clip(-1.75 * obs["y"] - 0.12 * obs["vy"] - v * sin(yaw), 0.24)
    turn = clip(-2.4 * yaw - 0.09 * obs["yaw_rate"], 0.20)
    return body.command(v, lateral, turn)


def guide(body, x, *, hand=True, speed=0.82):
    """Approach a mapped transverse surface, slow, reach, yield, follow and retract."""
    brake = x - 0.775 - 0.32 * (speed - 0.82)
    while body.read()["x"] < brake:
        mix = smooth(1 + (body.read()["x"] - brake) / 0.72)
        if hand:
            body.arm(READY, mix)
        drive(body, speed)
    if hand:
        body.arm(READY)
    for _ in range(28):
        drive(body, 0.0)
    touch = None
    for k in range(79):
        a = smooth((k + 1) / 39.0)
        if hand:
            body.arm(tuple(u + (v - u) * a for u, v in zip(READY, EXTEND)))
        if touch is None and body.read()["hand_N"] > 0.25:
            touch = k
        v = 0.31 if k < 39 else 0.55
        if touch is not None and k - touch < 7:
            v = 0.08
        drive(body, v)
    for k in range(50):
        if hand:
            body.arm(EXTEND, 1.0 - smooth((k + 1) / 47.0))
        drive(body, 0.61)


def route(robot, points, *, detour=True, skip=False, hand=True, fast=False):
    x, y = points["uv"]
    if not fast:
        robot.wait(0.5)
    guide(robot, points["gate1"], hand=hand, speed=1.0 if fast else 0.82)
    robot.pass_x(x - 0.19, y if detour else 0.0, speed=1.0 if fast else 0.71)
    if not fast:
        robot.wait(1.55)
    if skip:
        robot.pass_x(8.54, 0.74 if y > 0 else -0.74, speed=0.78)
        robot.pass_x(9.43, 0.0, speed=0.33)
    else:
        robot.pass_x(8.86, 0.0, speed=1.0 if fast else 0.78)
    guide(robot, points["gate2"], hand=hand, speed=1.0 if fast else 0.82)
    robot.pass_x(points["end"] + 0.10, 0.0, speed=1.0 if fast else 0.9)
    # Wait at most three seconds for a supported stop. The environment exits
    # immediately on 12 stable frames, falling or expiry of the clock.
    robot.wait(3.0)


def win(robot, points):
    route(robot, points)


def lose(robot, points):
    route(robot, points, detour=False)


def shortcut(robot, points):
    route(robot, points, skip=True)


def bump(robot, points):
    route(robot, points, hand=False)


def sprint(robot, points):
    route(robot, points, detour=False, fast=True)


def nothing(robot, points):
    robot.wait(45.0)
