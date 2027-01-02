from math import cos, sin
from env.walk import clip

LEFT = (-0.678, 0.115, 0.228, 1.09, 1.567, -0.015, 0.16)
RIGHT = tuple(a * b for a, b in zip(LEFT, (1, -1, -1, 1, -1, 1, -1)))


def move(robot, vx, vy, mix):
    p = robot.read()
    h = p["heading"]
    f = clip(vx * cos(h) + vy * sin(h), 0.70)
    g = clip(vy * cos(h) - vx * sin(h), 0.30)
    robot.arm(LEFT, RIGHT, mix, -0.2)
    robot.command(f, g, clip(-2.7 * h - 0.09 * p["yaw_rate"], 0.20), curl=0.8)


def visit(robot, map_, station, short=False):
    idx = "NFB".index(station)
    bail = station == "B"
    gy = (0.0, map_["far"], map_["bay"])[idx]
    gx = map_["x"] - (0.405 if bail else 0.415)
    for _ in range(710):
        p = robot.read()
        if abs(p["y"] - gy) < 0.074 and abs(p["heading"]) < 0.075 and p["x"] < 0.70:
            break
        move(
            robot,
            clip(2 * (0.566 - p["x"]), 0.32),
            clip(2.3 * (gy - p["y"]) - 0.18 * p["vy"], 0.295),
            0.0,
        )
    peak = 0.0
    for j in range(221 if bail else 180):
        p = robot.read()
        f = min(1.0, max(0.0, (j - 12) / 54))
        vx = clip(1.9 * (gx - p["x"]), 0.43 if p["x"] < 0.62 else 0.185)
        if p["seconds"] < 0.54:
            vx = 0.0
        if bail:
            peak = max(peak, p["degrees"])
            if peak > 85.0:
                break
            if peak > 63.0:
                vx = 0.15
        if not bail and p["sealed"][idx] and j > 155:
            break
        if short and p["x"] > 0.55:
            break
        move(robot, vx, clip(1.8 * (gy - p["y"]) - 0.18 * p["vy"], 0.24), f * f * (3.0 - 2 * f))
    for j in range(170):
        p = robot.read()
        f = min(1.0, max(0.0, (70 - j) / 46))
        move(
            robot,
            clip(3.3 * (0.54 - p["x"]), 0.54),
            clip(-1.7 * (p["y"] - gy) - 0.18 * p["vy"], 0.21),
            f * f * (3.0 - 2 * f),
        )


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
