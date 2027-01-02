from math import sin, cos, pi
from env.walk import clip, blend

BASE, BIAS = 0.577, 0.002


def drive(robot, tx, ty, q, z, limit=0.34):
    p = robot.read()
    vx = clip(3.55 * (tx - p["x"]) - 0.24 * p["vx"], limit)
    vy = clip(3.48 * (ty - p["y"]) - 0.24 * p["vy"], 0.376)
    h = p["heading"]
    f = vx * cos(h) + vy * sin(h)
    g = vy * cos(h) - vx * sin(h)
    w = clip(-3.2 * h - 0.22 * p["yaw_rate"], 0.46)
    robot.arm((q, 0.0, z - BASE))
    robot.grip(0.010)
    robot.command(f, g, w)


def follow(robot):
    # Follow the visible dial, quantized to degrees. Only a forward
    # tool command is needed to turn the peg around its horizontal shaft.
    t = min(pi / 2, max(0.0, round(robot.read()["degrees"]) * pi / 180))
    return max(0.756, 0.62 + 0.16 * sin(t) + 0.19 * cos(t) - BIAS)


def visit(robot, map_, station, short=False):
    idx = "NFB".index(station)
    bail = station == "B"
    gy = (0.0, map_["far"], map_["bay"])[idx]
    x = map_["x"]
    if bail:
        gy += 0.413 * (1 if gy > 0 else -1)
    for _ in range(700):
        p = robot.read()
        if abs(p["y"] - gy) < 0.012 and abs(p["x"] - 0.356) < 0.025 and p["seconds"] > 1.0:
            break
        drive(robot, 0.356, gy, 0.39, 0.821)
    for j in range(86):
        a = blend(min(1.0, (j + 1) / 76))
        drive(
            robot,
            x - (0.832 if bail else 0.796),
            gy,
            0.39 + 0.05 * a,
            0.821 - (0.011 + BIAS if bail else -0.123) * a,
            0.236,
        )
    for j in range(42 if short else 135):
        a = blend(min(1.0, (j + 1) / (114 if bail else 96)))
        tx = x - ((0.832 - 0.170 * a) if bail else (0.796 - 0.190 * a))
        z = follow(robot) if bail else 0.944
        drive(robot, tx, gy, 0.44 + (0.276 if bail else 0.109) * a, z, 0.23)
    for j in range(119):
        a = blend(min(1.0, (j + 1) / 90))
        reach = 0.39 + (0.326 if bail else 0.159) * (1 - a) if not short else 0.44
        drive(robot, 0.356, gy, reach, follow(robot) if bail else 0.944 - 0.045 * a)


def choose(map_):
    return "NBBBBF" if map_["leaks"][0] > map_["leaks"][1] else "BFBBBN"


def execute(robot, map_, order):
    for task in order:
        visit(robot, map_, task)
    # Keep the round running when the player has run out of planned work.
    while robot.read()["seconds"] < 64.0:
        robot.wait(4.0)


def win(robot, map_):
    execute(robot, map_, choose(map_))


def lose(robot, map_):
    execute(robot, map_, "BFBBBN" if choose(map_)[0] == "N" else "NBBBBF")


def shortcut(robot, map_):
    # Skip the smaller patch. Give the whole reserve to the remaining job.
    execute(robot, map_, choose(map_)[:-1])


def backtrack(robot, map_):
    execute(robot, map_, "BNBBBF")


def save_trip(robot, map_):
    execute(robot, map_, "NBBBF" if choose(map_)[0] == "N" else "BFBBN")


def first_far(robot, map_):
    execute(robot, map_, "FBBBBN")


def idle(robot, map_):
    robot.wait(15.0)


def board(robot, map_):
    visit(robot, map_, "N")


def bail(robot, map_):
    visit(robot, map_, "B")


def short_board(robot, map_):
    visit(robot, map_, "N", True)


def short_bail(robot, map_):
    visit(robot, map_, "B", True)


def detour(robot, map_):
    # The fastest tempting patch from either side of the bucket.
    execute(robot, map_, "BFNBBB")


def dry(robot, map_):
    # One stationary minute, with the leak clock disabled by the caller.
    for _ in range(4):
        robot.wait(15.0)


def long_cut(robot, map_):
    shortcut(robot, map_)
    robot.wait(20.0)
    robot.wait(10.0)


def sketch(chart):
    """Paint the public deck chart on a five-centimetre grid."""
    return {name: round(chart[name] * 20) / 20 for name in ("x", "bay", "far")}


def chart_only(robot, map_):
    # Reuse the control loop with the same survey an RGB client receives.
    win(robot, dict(sketch(map_), leaks=robot.read()["leaks"]))


# The repository calls this policy by name. It uses the same zero speed
# command and the same simulated seconds as the idle commissioning trial.
nothing = idle
