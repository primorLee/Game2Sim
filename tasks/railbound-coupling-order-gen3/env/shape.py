"""The rails of a piece as short straight bars, worked out from the lines on which the cars run. Used for contact and for the pictures."""

import math

from env import layout as lay

HALF = lay.PITCH / 2
RIM = lay.GAUGE / 2  # from the middle line to the inner side of a rail
FLARE, WIDER = 0.006, 0.0009  # near the edge of a piece the rails open a little, so that a car slides in


def lines(piece):
    """The middle lines of a piece with turn 0, as functions of the distance run, each with its length."""
    straight = (lambda s: (-HALF + s, 0.0, 0.0), 2 * HALF)
    arc = lambda middle, begin, way: (lambda s: (middle[0] + HALF * math.cos(begin + way * s / HALF), middle[1] + HALF * math.sin(begin + way * s / HALF), begin + way * s / HALF + way * math.pi / 2), HALF * math.pi / 2)
    low, high = arc((-HALF, -HALF), math.pi / 2, -1), arc((HALF, HALF), math.pi, 1)  # from side 2 to side 3, and from side 1 to side 0
    return {"straight": [straight], "curve": [low], "left": [straight, high], "right": [straight, arc((HALF, -HALF), math.pi, -1)]}[piece]


def away(line, x, y):
    """How far a point is from a middle line."""
    at, far = line
    n = 60
    return min(math.hypot(x - px, y - py) for px, py, _ in (at(far * k / n) for k in range(n + 1)))


def rails(piece):
    """The bars of a piece as (x, y, angle, half length), measured at the middle of a rail. A rail is left out where another track runs."""
    out, all_lines = [], lines(piece)
    edge = lay.TILE[0]
    for line in all_lines:
        at, far = line
        for side in (-1, 1):
            n = max(2, round(far / 0.001))
            run = []
            for k in range(n + 1):
                s = far * k / n
                x, y, angle = at(s)
                near = min(s, far - s) - (HALF - edge)
                wide = side * (RIM + lay.RAIL[0] + WIDER * max(0.0, 1 - max(near, 0.0) / FLARE))
                px, py = x - wide * math.sin(angle), y + wide * math.cos(angle)
                keep = near >= 0 and max(abs(px), abs(py)) <= edge + 1e-9 and all(other is line or away(other, px, py) > RIM + lay.RAIL[0] - 0.0003 for other in all_lines)
                if keep:
                    run.append((px, py))
                if run and (not keep or k == n):
                    out += bars(run)
                    run = []
    return out


def bars(run, most=0.00022):
    """Joins points into straight bars that stay within `most` of them."""
    out, begin = [], 0
    while begin < len(run) - 1:
        end = begin + 1
        while end + 1 < len(run) and bend(run, begin, end + 1) <= most:
            end += 1
        (ax, ay), (bx, by) = run[begin], run[end]
        out.append(((ax + bx) / 2, (ay + by) / 2, math.atan2(by - ay, bx - ax), math.hypot(bx - ax, by - ay) / 2))
        begin = end
    return out


def bend(run, a, b):
    (ax, ay), (bx, by) = run[a], run[b]
    far = math.hypot(bx - ax, by - ay)
    return max(abs((x - ax) * (by - ay) - (y - ay) * (bx - ax)) / far for x, y in run[a:b + 1])
