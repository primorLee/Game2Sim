"""Scripted baselines use surveyed poses. The camera interface is in env/interface.py."""

from env.layout import DOCKS, SOCKETS, SWITCH


def service(robot, target):
    robot.pick(robot.loose[0])
    robot.place(target, seconds=1.9)
    for initial, socket in zip(robot.loose[1:], SOCKETS):
        robot.pick(initial)
        robot.place(socket)
    robot.press(SWITCH)
    robot.wait(9.0)


def win(robot):
    service(robot, DOCKS[robot.bus])


def lose(robot):
    service(robot, DOCKS[1 - robot.bus])


def shortcut(robot):
    x, y = DOCKS[robot.bus]
    service(robot, (x + (0.09 if robot.bus == 0 else -0.09), y))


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
