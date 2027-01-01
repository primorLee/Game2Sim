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
