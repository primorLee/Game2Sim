# Append to policies/plans.py in a disposable copy. Use --try NAME --seeds 0.
# As a standalone module, import the same helpers from that task's own baseline.
if __name__ != "policies.plans":
    from policies.plans import FLOOR, LEFT, POT, RIGHT, TAP, pull, refill, turn


def no_mode(robot):
    turn(robot)
    refill(robot)


def tap_only(robot):
    pull(robot)
    robot.press(TAP)
    robot.press(TAP)
    robot.wait(2)


def _tip(robot, steps=5):
    x, y = 0.65, -0.207
    robot.move((x, y, 0.19), 1.28, "reach fixture", 230)
    robot.move((x, y, 0.049), 0.98, "align")
    robot.wait(0.28)
    robot.move(None, 0.50, "grasp", 0)
    for j in range(1, steps + 1):
        robot.move((x - 0.027 * j, y, 0.049), 0.33, "slide")
    robot.wait(1)


def empty_pour(robot):
    pull(robot)
    _tip(robot)


def short_pour(robot):
    pull(robot)
    robot.press(TAP)
    _tip(robot, 4)


def double_fill(robot):
    pull(robot)
    turn(robot)
    refill(robot)
    refill(robot)


def _food_pair(robot):
    for start, target in zip(robot.loose[:2], (LEFT, RIGHT)):
        robot.pick(start)
        robot.place(target, 0.047 + FLOOR)
    robot.wait(1.65)


def cold(robot):
    pull(robot)
    refill(robot)
    _food_pair(robot)


def repeated_food(robot):
    robot.pick(robot.loose[0])
    robot.place(LEFT, 0.047 + FLOOR)
    robot.pick(LEFT, 0.045 + FLOOR)
    robot.place(RIGHT, 0.047 + FLOOR)
    robot.pick(robot.loose[1])
    robot.place(LEFT, 0.047 + FLOOR, release=False)
    robot.wait(2)


def _first_batch(robot):
    pull(robot)
    turn(robot)
    refill(robot)
    _food_pair(robot)


def unmoved_can(robot):
    _first_batch(robot)
    refill(robot)
    robot.wait(3)


def glance_plate(robot):
    _first_batch(robot)
    robot.pick(POT, 0.045 + FLOOR)
    x, y = robot.plate
    robot.move((x, y, 0.178), 1.35, "over plate")
    robot.move((x + 0.062, y, 0.092), 1, "over edge")
    robot.move((x + 0.17, y, 0.092), 0.5, "throw sideways", 230)
    robot.wait(2)


def lose_food(robot):
    robot.pick(robot.loose[0])
    robot.move((0.32, 0.4, 0.178), 1.8, "near edge")
    robot.move((0.28, 0.60, 0.178), 0.3, "swing")
    robot.move((0.22, 0.68, 0.16), 0.3, "throw", 230)
    robot.wait(2)


def _edge(robot, offset):
    _first_batch(robot)
    robot.pick(POT, 0.045 + FLOOR)
    x, y = robot.plate
    robot.move((x, y, 0.178), 1.35, "over plate")
    robot.move((x - 0.01, y, 0.11), 1, "aim")
    robot.move((x + offset, y, 0.11), 0.28, "swing")
    robot.move((x + 0.17, y, 0.11), 0.40, "throw", 230)
    robot.wait(2)


def edge60(robot):
    _edge(robot, 60 / 1000)


def edge70(robot):
    _edge(robot, 70 / 1000)


def edge76(robot):
    _edge(robot, 76 / 1000)


def edge80(robot):
    _edge(robot, 80 / 1000)


def edge84(robot):
    _edge(robot, 84 / 1000)


def edge88(robot):
    _edge(robot, 88 / 1000)


def edge92(robot):
    _edge(robot, 92 / 1000)


def edge96(robot):
    _edge(robot, 96 / 1000)


def fall(robot):
    robot.pick(robot.loose[0])
    robot.move((0.16, -0.775, 0.14), 2, "past counter")
    robot.move(None, 0.50, "drop", 230)
    robot.wait(1)


def blocked_food(robot):
    robot.pick(robot.loose[0])
    robot.place(LEFT, 0.047 + FLOOR)
    robot.pick(robot.loose[1])
    robot.place(LEFT, 0.047 + FLOOR)


def no_can(robot):
    _first_batch(robot)
    robot.pick(POT, 0.045 + FLOOR)
    robot.place(robot.plate, 0.051, 1.35)
    robot.move((0.39, 0.16, 0.19), 0.9, "leave plate")
    robot.move((0.39, -0.16, 0.19), 1.3, "clear spout")
    refill(robot)
    robot.pick(robot.loose[2])
    robot.place(LEFT, 0.047 + FLOOR)
    robot.wait(3)


def trace_plate():
    """Optional diagnostic. Run from the copied task after appending these plans."""
    from math import dist
    from unittest.mock import patch

    from env.trial import build

    for plan in (edge88, edge96):
        robot = build(0, record=False)
        sample = robot.detector.sample
        hits = []

        def observe(data, sample=sample, robot=robot, hits=hits):
            result = sample(data)
            if result[2]:
                radius = dist(data.body("soup").xpos[:2], robot.plate)
                hits.append((round(data.time, 2), round(1000 * radius, 2)))
            return result

        # Log the 100 Hz detector output unchanged. The recording is only 20 Hz.
        with patch.object(robot.detector, "sample", observe):
            plan(robot)
        can = robot.d.body("soup")
        radius = dist(can.xpos[:2], robot.plate)
        print(
            plan.__name__,
            "plate samples (s, mm)",
            hits,
            "final mm",
            round(radius * 1000, 2),
            "vertical dot",
            round(float(can.xmat[8]), 4),
        )
