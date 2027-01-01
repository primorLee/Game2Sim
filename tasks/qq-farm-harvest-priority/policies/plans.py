"""Reference scripts share exactly the same docking and manipulation tools."""


def collect(robot, order, hold_last=False):
    for j, i in enumerate(order):
        robot.dock(i)
        robot.pick()
        robot.deposit(release=not (hold_last and j == 4))


def win(robot):
    collect(robot, sorted(range(5), key=lambda i: -robot.prices[i]))


def lose(robot):
    collect(robot, range(5))


def shortcut(robot):
    collect(robot, sorted(range(5), key=lambda i: -robot.prices[i]), True)


def nothing(robot):
    robot.wait(60)
