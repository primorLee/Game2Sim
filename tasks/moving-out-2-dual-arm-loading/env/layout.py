"""Repeatable layout and a coarse geometric check with no simulator dependency."""

from math import dist
from random import Random

DT = 0.002
BAY = (-0.39, 0.39, 0.060, 0.340)
GATE = 0.076
WALL_H = 0.105
ITEMS = ("bar", "L1", "R1", "L2", "R2")


def layout(seed):
    u = Random(seed).uniform
    src = [[u(-0.011, 0.011), u(-0.142, -0.130), 0.014]]
    dst = [[u(-0.009, 0.009), u(0.280, 0.291), 0.014]]
    for j in range(2):
        for sign in (-1, 1):
            src.append(
                [
                    sign * ((0.225, 0.401)[j] + u(-0.035, 0.035)),
                    u(-0.327, -0.258),
                    0.031,
                ]
            )
            dst.append(
                [sign * ((0.305, 0.135)[j] + u(-0.012, 0.012)), u(0.135, 0.151), 0.031]
            )
    return src, dst


def describe(seed):
    src, dst = layout(seed)
    problems = []
    reach = 0.0
    for poses in (src, dst):
        for i, (x, y, z) in enumerate(poses):
            hx, hy = (0.243, 0.033) if not i else (0.041, 0.023)
            if poses is dst and not (
                BAY[0] <= x - hx
                and x + hx <= BAY[1]
                and BAY[2] <= y - hy
                and y + hy <= BAY[3]
            ):
                problems.append(f"{ITEMS[i]} outside bay")
            if abs(y) - hy <= 0.012 or abs(x) + hx >= 0.875 or abs(y) + hy >= 0.42:
                problems.append("divider or table edge")
            reach = max(reach, dist((abs(x) if i else 0.19 - abs(x), y), (0.69, 0)))
            for j, (a, b, _) in enumerate(poses[:i]):
                if abs(x - a) < hx + (0.041 if j else 0.243) and abs(y - b) < hy + (
                    0.023 if j else 0.033
                ):
                    problems.append(f"{ITEMS[i]} overlaps {ITEMS[j]}")
    if reach > 0.73 or GATE < 0.06 or WALL_H >= 0.13:
        problems.append("clearance")
    return {
        "objects": 5,
        "reach_m": round(reach, 4),
        "way_m": round(sum(dist(a, b) for a, b in zip(src, dst)), 4),
        "problems": problems,
        "layout": [src, dst],
    }
