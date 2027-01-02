"""Only the timing of the second tap press differs between the two scripted plans."""

from env.layout import FLOOR, LEFT, POT, RIGHT, TAP


def pull(robot):
    from env.controls import SLIDE, STROKE

    x, y = SLIDE
    robot.move((x, y, 0.178), 1.15, "reach pot selector", 230)
    robot.move((x, y, 0.048), 0.95, "align pot selector")
    robot.wait(0.27)
    robot.move(None, 0.48, "hold pot selector", 0)
    robot.move((x - STROKE, y, 0.048), 1.0, "slide selector to pot")
    robot.wait(0.24)
    robot.move(None, 0.48, "release pot selector", 230)
    robot.move((x - STROKE, y, 0.178), 0.86, "retract")


def turn(robot):
    from math import cos, sin

    from env.controls import PIVOT, RADIUS, TURN

    x, y = PIVOT
    robot.move(
        (x + RADIUS * cos(0.95), y + RADIUS * sin(0.95), 0.178), 1.15, "reach burner dial", 230
    )
    robot.move((x + RADIUS * cos(0.95), y + RADIUS * sin(0.95), 0.048), 0.95, "align burner dial")
    robot.wait(0.24)
    robot.move(None, 0.46, "hold burner dial", 0)
    for j in range(1, 7):
        angle = 0.95 + TURN * j / 6
        robot.move((x + RADIUS * cos(angle), y + RADIUS * sin(angle), 0.048), 0.22, "turn up heat")
    robot.wait(0.27)
    robot.move(None, 0.45, "release burner dial", 230)
    robot.move(
        (x + RADIUS * cos(0.95 + TURN), y + RADIUS * sin(0.95 + TURN), 0.178), 0.9, "retract"
    )


def cook(robot, early=False, hover=False):
    pull(robot)
    turn(robot)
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
