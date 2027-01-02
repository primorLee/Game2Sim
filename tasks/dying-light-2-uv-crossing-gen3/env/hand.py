"""Pinch geometry for an optional right Dex3-1 on the Gen3.

The standard entry point always starts with the original Franka Hand.
Select this assembly once, in an isolated interpreter before importing
the simulation or plans. SI units. The calibrated posture at full width
moves the pad centres upward as a consequence of the short links.
"""

from math import asin, atan2, cos, hypot, pi, sin

DEX3 = False
ROLL = atan2(0.0547, 0.0209)
SPAN = hypot(0.0547, 0.0209)
PAD = 0.016
PROXIMAL = 0.0458
CENTRE = 0.039
STANDOFF = 0.030
TCP = STANDOFF + 0.023 * cos(ROLL) + 0.0193 * sin(ROLL) + PROXIMAL + CENTRE
MID = (0.023 + 0.0777) * 0.5 * sin(ROLL) - (0.0193 - 0.0016) * 0.5 * cos(ROLL)
PARTS = ("thumb_0", "thumb_1", "thumb_2", "middle_0", "middle_1", "index_0", "index_1")
TIPS = ("right_hand_thumb_2_link", "right_hand_middle_1_link", "right_hand_index_1_link")
FLEX = (30.0, 25.0, 15.0, 12.5, 7.5, 12.5, 7.5)
DAMP = (0.22, 0.21, 0.14, 0.14, 0.10, 0.14, 0.10)


def select_dex3():
    import sys

    if any(
        "env." + m in sys.modules
        for m in ("platform", "body", "walk", "physics", "skills", "trial")
    ):
        raise RuntimeError("select the hand before constructing an environment")
    global DEX3
    DEX3 = True


def targets(gap):
    """Nominal separation at the centres of the three gripping pads."""
    if not 0.0 <= gap <= 0.080:
        raise ValueError("opening outside 0..80 mm")
    change = gap - SPAN + 2 * PAD
    base = asin(max(change, 0.0) / (2 * PROXIMAL))
    curl = asin(-min(change, 0.0) / (2 * CENTRE))
    return (
        0.0,
        ROLL - pi / 2 + base,
        -base - curl,
        ROLL - base,
        base + curl,
        ROLL - base,
        base + curl,
    )


def aperture(q):
    """Separation from encoder angles. Account for thumb rotation about Y."""
    a, t, u, m, n, i, j = map(float, q)
    ta = pi / 2 + t
    x = -0.0025 + PROXIMAL * cos(ta) + CENTRE * cos(ta + u) + PAD * sin(ta + u)
    y = 0.0193 + PROXIMAL * sin(ta) + CENTRE * sin(ta + u) - PAD * cos(ta + u)
    thumb = sin(ROLL) * (0.0255 + x * cos(a)) - cos(ROLL) * y

    def opposite(b, e):
        return (
            0.0777 * sin(ROLL)
            + 0.0016 * cos(ROLL)
            + PROXIMAL * sin(ROLL - b)
            + CENTRE * sin(ROLL - b - e)
            - PAD * cos(ROLL - b - e)
        )

    return 0.5 * (opposite(m, n) + opposite(i, j)) - thumb


def caps(newtons):
    """Joint torque ceilings from nominal moment arms, not measured pad force."""
    f = float(newtons)
    # Index and middle share the load opposite the thumb.
    return (0.75, 0.084 * f, 0.039 * f, 0.042 * f, 0.0195 * f, 0.042 * f, 0.0195 * f)


def fit(model, assets):
    import gzip, json

    data = json.loads(gzip.decompress((assets / "dex3.json.gz").read_bytes()))
    body = model["links"]
    flange = body["hand"]
    for name in ("left_finger", "right_finger"):
        del body[name]
    for key, part in data["links"].items():
        if key == "hand":
            flange.update(part)
        else:
            part["xyz"] = [x + y for x, y in zip(flange["xyz"], part["xyz"])]
            body[key] = part
    model["home"][7:] = targets(0.080)
    model["hand_sha256"] = data["urdf_sha256"]
    return tuple(body["right_hand_" + k + "_link"]["joint"] for k in PARTS)


def check(q):
    """Return a finite angle tuple in URDF order. No clipping or pose writes."""
    if not DEX3:
        raise RuntimeError("requires the optional Dex3-1")
    values = tuple(map(float, q))
    bounds = _limits()
    if len(values) != 7 or not all(lo <= x <= hi for x, (lo, hi) in zip(values, bounds)):
        raise ValueError("finger target outside the URDF limits")
    return values


from functools import lru_cache


@lru_cache(maxsize=1)
def _limits():
    import json, gzip
    from pathlib import Path

    cfg = Path(__file__).resolve().parents[1] / "assets" / "dex3.json.gz"
    bodies = json.loads(gzip.decompress(cfg.read_bytes()))["links"]
    return tuple(bodies["right_hand_" + name + "_link"]["limits"] for name in PARTS)
