"""Append in a disposable checkout. Only servo references can be changed."""


def duplicate(robot):
    job = ("carry", "slide", "fold")
    return robot(left=job + ("L1", "L1"), right=job + (4.0, "R1"))


def lip_only(robot):
    return robot(left=("carry",), right=("carry",))


def wait_then_move(robot):
    return robot(left=(105, "carry"), right=(105, "carry"))


def _change_targets(robot, case):
    import numpy as np
    from env import motion
    from env.layout import DT

    # Only the unexecuted servo references are modified here.
    # Use one plan per process so that no wrapper survives into a later trial.
    base = motion.routes

    def change(seed):
        tracks = []
        for i, (raw, parts) in enumerate(base(6102 if case == "blind" else seed)):
            ref = raw.copy()
            a, b = parts[0][2]["drive"]
            if case == "empty":
                ref[:, 7] = 0.038
            elif case == "beside":
                ref[:, 8] += (2 * i - 1) * 0.125
            elif case == "drop":
                ref[a + int(2.0 / DT) :, 7] = 0.038
            elif case == "fling":
                ref[b - int(0.87 / DT) :, 7] = 0.038
            elif case == "remote":
                ref[:, 8:12] = np.r_[ref[0, 8:10], 0.0, 0.0]
            tracks.append((ref, parts))
        return tracks

    motion.routes = change
    return robot()


def empty_both(robot):
    return _change_targets(robot, "empty")


def beside(robot):
    return _change_targets(robot, "beside")


def drop(robot):
    return _change_targets(robot, "drop")


def fling(robot):
    return _change_targets(robot, "fling")


def blind_start(robot):
    return _change_targets(robot, "blind")


def remote(robot):
    return _change_targets(robot, "remote")
