"""Append to a disposable copy of policies/plans.py and run with --try."""


def empty_scale(robot):
    robot.place()
    robot.wait(1)


def no_stock(robot):
    robot.press(0.95)
    robot.press()


def carry_only(robot):
    robot.take(0)
    robot.wait(2)


def no_release(robot):
    robot.take(robot.labels().index("C" if robot.display()[0] else "W"))
    robot.place(release=False)


def repeat_slot(robot):
    robot.take(robot.labels().index("C" if robot.display()[0] else "W"))
    robot.place()
    robot.take(robot.labels().index("C" if robot.display()[0] else "W"))
    robot.place()
    robot.press(0.95)
    robot.press()


def sweep(robot):
    for i in range(5):
        robot.take(i)
        robot.place()
