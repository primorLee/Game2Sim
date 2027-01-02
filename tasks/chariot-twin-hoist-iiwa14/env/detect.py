"""Quantise independent measurements. Game rules receive only the twelve fields below."""

from math import sqrt
from .layout import ROWS, GEMS, EYE, PAD
from .rules import mm

FIELDS = (
    "x_mm",
    "y_mm",
    "z0_mm",
    "z1_mm",
    "free",
    "gate",
    "contained",
    "touch",
    "lost",
    "seated",
    "clear",
    "illegal",
)


def axes(p):
    a, b, c, d = map(float, p[3:])
    return (
        (1 - 2 * (b * b + c * c), 2 * (a * b + c * d), 2 * (a * c - b * d)),
        (2 * (a * b - c * d), 1 - 2 * (a * a + c * c), 2 * (b * c + a * d)),
        (2 * (a * c + b * d), 2 * (b * c - a * d), 1 - 2 * (a * a + b * b)),
    )


def gap(cart, grip, y):
    _, yaxis, zaxis = axes(cart)
    axis = axes(grip)[2]
    return sqrt(
        sum(
            (
                float(grip[k])
                - PAD * axis[k]
                - float(cart[k])
                - y * yaxis[k]
                - EYE * zaxis[k]
            )
            ** 2
            for k in range(3)
        )
    )


def measure(objects, slide, hits):
    v = objects[0]
    x, y, z = map(float, v[:3])
    P, Q, R = axes(v)
    z0, z1 = [mm(z + u * Q[2]) for u in ROWS]
    contained = lost = touch = seat = door = illegal = 0
    for i, g in enumerate(objects[3:]):
        a, b, c = map(float, g[:3])
        if c < 0.135:
            lost |= 1 << i
        dx, dy, dz = a - x, b - y, c - z
        if abs(dz) > 0.21:
            continue
        p, q, r = [dx * f + dy * h + dz * j for f, h, j in (P, Q, R)]
        if abs(p) <= 0.055 and abs(q) <= 0.386 and 0.030 <= r <= 0.058:
            contained |= 1 << i
    for i, u in enumerate(slide):
        if float(u) > 0.062:
            door |= 1 << i
    free = True
    clear = True
    for (a, b), load in hits.items():
        if load < 0.01:
            continue
        if a == "cart":
            if b in GEMS:
                touch |= 1 << GEMS.index(b)
            else:
                free = False
                if b == "exit0shoe" and load > 0.15:
                    seat |= 1
                if b == "exit1shoe" and load > 0.15:
                    seat |= 2
        elif b == "cart":
            free = False
        if a.startswith("Rig") and (b.startswith("grip") or b == "cart"):
            clear = False
        if a.startswith("Rig") and b in GEMS:
            illegal = 1
        if a.startswith("Gate") and b.startswith("Rig"):
            illegal = 2
    return (
        mm(x),
        mm(y),
        z0,
        z1,
        int(free),
        door,
        contained,
        touch,
        lost,
        seat,
        int(clear),
        illegal,
    )
