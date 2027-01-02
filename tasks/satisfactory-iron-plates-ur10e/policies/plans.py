"""Reference plans share an oracle for object positions and an actuator controller."""


def _line(robot, early=False, bypass=False):
    robot.slide("feed")
    robot.slide("power")
    for i in range(6):
        robot.transfer(i, return_held=bypass)
    robot.press("smelter")
    if not early:
        robot.wait(12)
    robot.press("constructor")
    robot.wait(25)


def win(robot):
    _line(robot)


def lose(robot):
    _line(robot, early=True)


def adaptive(robot):
    _line(robot, early=robot.game.capacity >= 8)


def shortcut(robot):
    _line(robot, bypass=True)


def nothing(robot):
    robot.wait(180)
