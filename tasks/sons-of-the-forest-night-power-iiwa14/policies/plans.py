"""Scripted baselines use surveyed poses. The camera interface is in env/interface.py."""

from env.layout import DOCKS, SOCKETS, SWITCH


def pull(robot):
    from env.controls import SLIDE, STROKE

    x, y = SLIDE
    robot.move((x, y, 0.178), 1.15, "reach plug", 230)
    robot.move((x, y, 0.048), 0.95, "align plug")
    robot.wait(0.27)
    robot.move(None, 0.48, "hold plug", 0)
    robot.move((x - STROKE, y, 0.048), 1.0, "pull connector into socket")
    robot.wait(0.24)
    robot.move(None, 0.48, "release plug", 230)
    robot.move((x - STROKE, y, 0.178), 0.86, "retract")


def turn(robot):
    from math import cos, sin

    from env.controls import PIVOT, RADIUS, TURN

    x, y = PIVOT
    robot.move(
        (x + RADIUS * cos(0.95), y + RADIUS * sin(0.95), 0.178),
        1.15,
        "reach isolator",
        230,
    )
    robot.move(
        (x + RADIUS * cos(0.95), y + RADIUS * sin(0.95), 0.048), 0.95, "align isolator"
    )
    robot.wait(0.24)
    robot.move(None, 0.46, "hold isolator", 0)
    for j in range(1, 7):
        angle = 0.95 + TURN * j / 6
        robot.move(
            (x + RADIUS * cos(angle), y + RADIUS * sin(angle), 0.048),
            0.22,
            "shed auxiliary load",
        )
    robot.wait(0.27)
    robot.move(None, 0.45, "release isolator", 230)
    robot.move(
        (x + RADIUS * cos(0.95 + TURN), y + RADIUS * sin(0.95 + TURN), 0.178),
        0.9,
        "retract",
    )


def service(robot, target, repair=False):
    pull(robot)
    robot.pick(robot.loose[0])
    robot.place(target, seconds=1.9)
    for initial, socket in zip(robot.loose[1:], SOCKETS):
        robot.pick(initial)
        robot.place(socket)
    robot.press(SWITCH)
    turn(robot)
    robot.move((0.302, -0.25, 0.239), 1.55, "clear the lamp rail", 230)
    if repair:
        while not robot.game.over and not robot.game.dark:
            robot.wait(0.1)
        if not robot.game.over and robot.game.outage is not None:
            robot.pick(target)
            robot.place(DOCKS[robot.bus], seconds=1.9)
    robot.wait(34.0)


def repair(robot):
    """Actually re-seat the wrong pack in the dark. Same physical controls."""
    service(robot, DOCKS[1 - robot.bus], repair=True)


def win(robot):
    service(robot, DOCKS[robot.bus])


def lose(robot):
    service(robot, DOCKS[1 - robot.bus])


def shortcut(robot):
    x, y = DOCKS[robot.bus]
    service(robot, (x + (0.09 if robot.bus == 0 else -0.09), y))


def overload(robot):
    """Leave the work lights on to test the trip curve."""
    pull(robot)
    robot.pick(robot.loose[0])
    robot.place(DOCKS[robot.bus], seconds=1.9)
    for initial, socket in zip(robot.loose[1:], SOCKETS):
        robot.pick(initial)
        robot.place(socket)
    robot.press(SWITCH)
    robot.wait(18.0)


def nothing(robot):
    robot.wait(180.0)


def dock_from_rgb(rgb):
    """Is the red lamp lead visible in the corridor between the two dock outlets?"""
    if rgb.shape != (540, 960, 3):
        raise ValueError("Use the calibrated 960 by 540 overview")
    corridor = rgb[248:311, 623:653].astype(float)
    red, green = corridor[:, :, 0], corridor[:, :, 1]
    return 0 if ((red > 120) & (red > 1.9 * green)).sum() > 100 else 1


def camera_choice(robot):
    """Use real RGB for the circuit decision. Manipulation still uses surveyed poses."""
    from env.camera import Camera

    camera = Camera(robot.seed)
    try:
        choice = dock_from_rgb(camera.frame(robot.d.qpos, robot.game.view()))
    finally:
        camera.close()
    robot.game.happen("rgb_choice", dock=choice)
    service(robot, DOCKS[choice])
