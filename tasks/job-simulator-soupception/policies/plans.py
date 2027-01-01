"""Only the timing of the second tap press differs between the two scripted plans."""

from env.layout import FLOOR, LEFT, POT, RIGHT, TAP


def cook(robot, early=False, hover=False):
    robot.press(TAP)
    if early:
        robot.press(TAP)
    for initial, destination in zip(robot.loose[:2], (LEFT, RIGHT)):
        robot.pick(initial)
        robot.place(destination, 0.047 + FLOOR)
    robot.wait(1.65)
    robot.pick(POT, 0.045 + FLOOR)
    robot.place(robot.plate, 0.051, 1.35)
    if not early:
        robot.press(TAP)
    robot.pick(robot.loose[2])
    robot.place(LEFT, 0.047 + FLOOR)
    robot.pick(robot.plate, 0.049)
    if hover:
        robot.place(RIGHT, 0.047 + FLOOR + 0.075, release=False)
    else:
        robot.place(RIGHT, 0.047 + FLOOR)
    robot.wait(2.0)


def win(robot):
    cook(robot)


def lose(robot):
    cook(robot, early=True)


def shortcut(robot):
    cook(robot, hover=True)


def nothing(robot):
    robot.wait(180.0)
