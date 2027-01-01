"""Small stateful predicates, tested without a simulator."""

from math import atan2, degrees

from env.layout import EXIT_HALF, HALF, LENGTH, RADIUS, WALL, near_rect


class Dwell:
    def __init__(self):
        self.seconds = 0.0

    def sample(self, present, dt):
        self.seconds = round(self.seconds + dt, 9) if present else 0.0
        return self.seconds


def angle(pivot, handle):
    return degrees(atan2(pivot[2] - handle[2], pivot[0] - handle[0]))


def in_exit(x, y, beacon):
    return (
        abs(x - beacon[0]) <= EXIT_HALF[0] - RADIUS
        and abs(y - beacon[1]) <= EXIT_HALF[1] - RADIUS
    )


def beyond_door(x, y, door):
    u, v, width = door
    return x >= u + WALL + RADIUS and abs(y - v) <= width / 2 - RADIUS


def escaped(x, y, z, walls):
    if not (0 <= x <= LENGTH and -HALF <= y <= HALF and z >= -0.09):
        return True
    return z < 2.36 and any(near_rect(x, y, rect, 0.0) for rect in walls)


def over_bed(pose, centre, clearance):
    """Allow a full waist diagonal inside the four inner faces at any yaw."""
    from env.fixtures import BASIN_Z, LIP
    from env.layout import BASIN
    from env.rules import value

    limit = BASIN - LIP - value("gem_waist") / 2**0.5
    return (
        max(abs(pose[0] - centre[0]), abs(pose[1] - centre[1])) < limit
        and abs(pose[2] - BASIN_Z) <= clearance
    )


def seated(pose, velocity, centre, pads, support, numbers):
    """The bed carries the load, both hands are clear, and the whole crystal is still."""
    from math import hypot

    return (
        over_bed(pose, centre, 0.0025)
        and max(pads) < numbers["finger_contact"]
        and support >= numbers["support_N"]
        and hypot(*velocity[:3]) < numbers["settle_speed"]
        and hypot(*velocity[3:]) < numbers["settle_spin"]
        and 1 - 2 * (pose[4] ** 2 + pose[5] ** 2) > 0.995
    )
