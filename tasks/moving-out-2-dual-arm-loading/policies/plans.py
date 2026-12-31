"""All policies select the same transfer primitives and share the servo loop."""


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


def high_parallel(robot):
    return robot(overhead=True, offset=0.0)


def high_serial(robot):
    return robot(overhead=True, mode="serial")


def park(robot):
    """Example closed-loop policy. Feed back measured joint positions at 50 Hz."""

    def hold(obs):
        q = obs["qpos"]
        return [*q[:7], 0.038, *q[9:16], 0.038]

    return robot(feedback=hold)
