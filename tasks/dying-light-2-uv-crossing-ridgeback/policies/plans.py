"""One route choice, identical arm and base feedback in both plans."""

from math import cos, sin
from env.walk import clip, blend


def drive(robot, vx, y):
    r = robot.read()
    yaw = r["heading"]
    vy = clip(2.9 * (y - r["y"]) - 0.22 * r["vy"], 0.70)
    return robot.command(
        vx * cos(yaw) + vy * sin(yaw),
        vy * cos(yaw) - vx * sin(yaw),
        clip(-3 * yaw - 0.25 * r["yaw_rate"], 0.48),
    )


def run_to(robot, x, y, speed):
    while robot.read()["x"] < x:
        drive(robot, speed, y)


def guide(robot, x, hand=True, fast=False):
    run_to(robot, x - 1.19, 0.0, 1.0 if fast else 0.84)
    first = None
    for k in range(175):
        r = robot.read()
        distance = x - r["x"]
        if distance < -0.22:
            break
        mix = blend(min(1.0, max(0.0, (1.09 - distance) / 0.36)))
        if hand:
            robot.arm((0.385 + 0.235 * mix, 0.10, 0.436))
        if first is None and r["hand_N"] > 0.3:
            first = k
        v = 0.435 if distance > 0.69 else 0.64
        if fast:
            v += 0.045
        if first is not None and k - first < 5:
            v = 0.12
        drive(robot, v, 0.0)
    if hand:
        for k in range(32):
            robot.arm((0.62 - 0.235 * blend((k + 1) / 32), 0.10, 0.436))
            drive(robot, 1.0 if fast else 0.75, 0.0)


def route(robot, points, *, detour=True, skip=False, hand=True):
    # Retract first, move the fingers into the strike plane and keep the
    # same tool orientation through both contacts.
    robot.grip(0.018)
    if hand:
        robot.arm((0.385, 0.10, 0.436))
    else:
        robot.arm((0.33, 0.0, 0.12))
    robot.wait(1.0)
    guide(robot, points["gate1"], hand)
    x, y = points["uv"]
    target = y if detour else 0.0
    run_to(robot, x - 0.15, target, 0.80)
    for _ in range(82):
        drive(robot, 0.0, target)
    if skip:
        run_to(robot, 9.28, y, 0.84)
        for _ in range(103):
            drive(robot, 0.0, 0.0)
    else:
        run_to(robot, 8.95, 0.0, 0.84)
    guide(robot, points["gate2"], hand)
    run_to(robot, points["end"] + 0.025, 0.0, 0.84)
    robot.wait(3.0)


def win(robot, points):
    route(robot, points)


def lose(robot, points):
    route(robot, points, detour=False)


def shortcut(robot, points):
    route(robot, points, skip=True)


def bump(robot, points):
    route(robot, points, hand=False)


def nothing(robot, points):
    robot.wait(45.0)


def sprint(robot, points):
    # Counter-test with no UV pause or initial dwell and quicker transits.
    robot.grip(0.018)
    robot.arm((0.385, 0.10, 0.436))
    guide(robot, points["gate1"], fast=True)
    guide(robot, points["gate2"], fast=True)
    run_to(robot, points["end"] + 0.025, 0.0, 1.0)
    robot.wait(2.0)
