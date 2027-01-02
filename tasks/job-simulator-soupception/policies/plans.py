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
        (x + RADIUS * cos(0.95), y + RADIUS * sin(0.95), 0.178),
        1.15,
        "reach burner dial",
        230,
    )
    robot.move(
        (x + RADIUS * cos(0.95), y + RADIUS * sin(0.95), 0.048),
        0.95,
        "align burner dial",
    )
    robot.wait(0.24)
    robot.move(None, 0.46, "hold burner dial", 0)
    for j in range(1, 7):
        angle = 0.95 + TURN * j / 6
        robot.move(
            (x + RADIUS * cos(angle), y + RADIUS * sin(angle), 0.048),
            0.22,
            "turn up heat",
        )
    robot.wait(0.27)
    robot.move(None, 0.45, "release burner dial", 230)
    robot.move(
        (x + RADIUS * cos(0.95 + TURN), y + RADIUS * sin(0.95 + TURN), 0.178),
        0.9,
        "retract",
    )


def refill(robot):
    robot.press(TAP)
    x, y = 0.65, -0.207
    robot.move((x, y, 0.19), 1.28, "reach pitcher", 230)
    robot.move((x, y, 0.049), 0.98, "align with handle")
    robot.wait(0.28)
    robot.move(None, 0.50, "grasp pitcher", 0)
    for j in range(1, 6):
        robot.move((x - 0.027 * j, y, 0.049), 0.33, "tip pitcher into pot")
    robot.wait(0.47)
    for j in range(4, -1, -1):
        robot.move((x - 0.027 * j, y, 0.049), 0.33, "return pitcher to tap")
    robot.wait(0.27)
    robot.move(None, 0.48, "release pitcher", 230)
    robot.move((x, y, 0.19), 1.0, "clear pitcher")
    # Leave the faucet inboard before turning toward any of the loose foods.
    robot.move((0.39, -0.16, 0.19), 1.15, "clear the spout")


def cook(robot, early=False, hover=False, extra=True):
    pull(robot)
    turn(robot)
    refill(robot)
    if early:
        refill(robot)
    for initial, destination in zip(robot.loose[:2], (LEFT, RIGHT)):
        robot.pick(initial)
        robot.place(destination, 0.047 + FLOOR)
    robot.wait(1.65)
    robot.pick(POT, 0.045 + FLOOR)
    robot.place(robot.plate, 0.051, 1.35)
    if not early:
        robot.move((0.39, 0.16, 0.19), 0.9, "leave the plate")
        robot.move((0.39, -0.16, 0.19), 1.3, "pass inside the spout")
        refill(robot)
    if extra:
        robot.pick(robot.loose[2])
        robot.place(LEFT, 0.047 + FLOOR)
    else:
        robot.move((0.39, 0.16, 0.19), 1.30, "cross above the counter")
    robot.pick(robot.plate, 0.049)
    if hover:
        robot.place(RIGHT, 0.047 + FLOOR + 0.075, release=False)
    else:
        robot.place(RIGHT, 0.047 + FLOOR)
    robot.wait(2.0)


def can_only(robot):
    cook(robot, extra=False)


def win(robot):
    cook(robot)


def lose(robot):
    cook(robot, early=True)


def shortcut(robot):
    cook(robot, hover=True)


def nothing(robot):
    robot.wait(180.0)
