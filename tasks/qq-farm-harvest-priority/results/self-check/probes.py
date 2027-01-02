"""Append to a disposable copy of policies/plans.py and run with --try."""


def beside(robot):
    robot.pick()
    robot.deposit()


def empty_tray(robot):
    robot.dock(1)
    robot.deposit()


def lift_only(robot):
    robot.dock(1)
    robot.pick()
    robot.wait(3)


def held(robot):
    robot.dock(1)
    robot.pick()
    robot.deposit(release=False)


def repeat_plot(robot):
    robot.dock(1)
    robot.pick()
    robot.deposit()
    robot.pick()
    robot.deposit()


def drive_past(robot):
    for i in range(5):
        robot.dock(i)
