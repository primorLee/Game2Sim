"""The same two drivers and paths. Only the right driver's departure rule changes."""


def win(robot):
    return robot()


def lose(robot):
    return robot(mode="serial")


def shortcut(robot):
    return robot(held=True)


def nothing(robot):
    return robot(mode="idle")


def simultaneous(robot):
    return robot(offset=0.0)


def right_first(robot):
    return robot(mode="serial", reverse=True)


def left_only(robot):
    return robot(solo=0)


def right_only(robot):
    return robot(solo=1)


def open_left(robot):
    return robot(open_grip=0)


def open_right(robot):
    return robot(open_grip=1)


def parked(robot):
    return robot(park=True)


def short_delay(robot):
    return robot(offset=1.6)


def camera_idle(robot):
    from env.tools import stay

    return stay


def no_push(robot):
    return robot(skip_push=True)
