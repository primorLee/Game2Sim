"""Where everything stands, and the ways between the plots. Needs no simulator, so many layouts can be scanned in a second."""

import math
import random

STAND = 0.65  # m from the center of the base to what it works on
SPEED, ACCEL, TURN, TURN_ACCEL = 0.6, 0.6, 1.2, 2.0  # m/s, m/s2, rad/s, rad/s2
CAN_STAND = (0.05, -0.30)  # m from the pump to the stone under its spout, where the can gets filled
BIN = (0.30, 0.40, 0.46, 0.18)  # m, the shipping bin: half its depth, half its width, its height, and the height of its floor
BIN_STAND, BIN_BACK = 0.68, 1.10  # m from the middle of the bin while putting something in, and while turning in front of it
PITCH = 1.4  # m between plots
LANES = (-2.1, -0.7, 0.7, 2.1)  # m, x of the free lanes between the columns
FENCE = (-5.4, 5.4, -2.5, 4.5)  # m, left, right, front, back
BUCKET, BARREL, CRATE = (0.30, 0.75), (-4.75, 2.85), (-4.65, 3.55, 1.35)  # m, they never move: the bucket from the pump, the others on the farm, and how far the crate is turned


def layout(seed):
    """North is up, as in the game: the farmhouse north of the field, the shipping bin to the right of it, the pond in the southwest."""
    rng = random.Random(f"layout-{seed}")
    plots = [((c - 1) * PITCH, r * PITCH) for r in range(3) for c in range(3)]
    ripe = sorted(rng.sample(range(9), 3))
    crops = {i: (plots[i][0] + rng.uniform(-0.02, 0.02), plots[i][1] + rng.uniform(-0.02, 0.02),
                 rng.uniform(-math.pi, math.pi)) for i in ripe}
    return {"plots": plots, "ripe": ripe, "dry": [i for i in range(9) if i not in ripe], "crops": crops,
            "pump": (-3.2, rng.uniform(-1.2, 0.2)), "bin": (3.2, rng.uniform(1.7, 3.1)), "start": (0.0, -1.6)}


def aisle(y):
    """Whether the robot can drive from side to side at this y without touching a plot."""
    return all(abs(y - row * PITCH) > 0.5 for row in range(3))


def route(here, there):
    """Along an aisle between two rows, up or down a lane between two columns, and along the next aisle."""
    (x0, y0), (x, y) = here, there
    if abs(y - y0) <= 0.01:
        return [(x, y)]
    # a pump or a bin may stand level with a row, and then only the lane on its side is free
    lanes = [LANES] + [(math.copysign(2.1, px),) for px, py in ((x0, y0), (x, y)) if not aisle(py)]
    if len(lanes) == 3 and lanes[1] != lanes[2]:
        middle = (lanes[1][0], -0.65)
        return route(here, middle) + route(middle, there)
    lane = min(lanes[-1], key=lambda lx: abs(lx - x0) + abs(lx - x))
    return [(lane, y0), (lane, y), (x, y)]


def moving(far, speed, accel):
    """Seconds for a way with a limited speed and a limited change of speed."""
    top = min(speed, math.sqrt(far * accel))
    return 2 * top / accel + (far - top * top / accel) / top if far > 1e-6 else 0.0


# s of work at the pump per filling, and of all other work in a day, fitted to 32 days on seeds 100 to 115 with an error of 0.5 s at most
PUMP_S, REST_S = 17.1, 121.99


def stops(lay, refill_always=False):
    """What a plan visits: kind of work, where the robot stands, and what it turns to. The plans win and lose, as a list."""
    (px, py), (bx, by), can, out = lay["pump"], lay["bin"], 0, []
    for plot in lay["dry"]:
        if can == 0 or refill_always:
            out.append(("pump", (px + STAND, py), (px, py)))
            can = 3
        x, y = lay["plots"][plot]
        out.append(("plot", (x, y - STAND), (x, y)))
        can -= 1
    for slot, crop in enumerate(lay["ripe"]):
        x, y = lay["plots"][crop]
        out.append(("crop", (x, y - STAND), lay["crops"][crop][:2]))
        out.append(("bin", (bx - BIN_BACK, by), (bx, by)))
    return out


def estimate(lay, refill_always=False):
    """Meters to drive, and seconds to finish, for one of the two plans."""
    at, heading, way, seconds = lay["start"], math.pi / 2, 0.0, REST_S

    def turn(goal):
        nonlocal heading
        new = math.atan2(goal[1] - at[1], goal[0] - at[0])
        off = (new - heading + math.pi) % (2 * math.pi) - math.pi
        heading = new
        return moving(abs(off), TURN, TURN_ACCEL)

    for kind, stand, goal in stops(lay, refill_always):
        for point in route(at, stand):
            far = math.dist(at, point)
            if far < 0.01:
                continue
            seconds += turn(point) + moving(far, SPEED, ACCEL)
            way, at = way + far, point
        seconds += turn(goal) + (PUMP_S if kind == "pump" else 0.0)
    return way, seconds
