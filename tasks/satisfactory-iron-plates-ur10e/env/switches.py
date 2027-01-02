"""Visible push buttons. All turning profiles below use (radius, height) in mm."""

from math import cos, sin, tau

from pxr import UsdGeom

from env.panel import PANEL, _Parts

_CIRCLE = [(cos(tau * i / 96), sin(tau * i / 96)) for i in range(96)]


def _turn(parts, material, profile, *, close_top=False, close_bottom=False):
    """Revolve an ordered profile, leaving the axial cavity open for the guide."""
    previous = None
    for radius, height in profile:
        ring = [
            (radius * u * 0.001, radius * v * 0.001, height * 0.001) for u, v in _CIRCLE
        ]
        if previous is not None:
            parts.strip(material, previous, ring)
        elif close_bottom:
            parts.face(material, ring[::-1])
        previous = ring
    if close_top:
        parts.face(material, previous)


def build_switch(stage, path, x, y, color):
    # The fixed stem extends inside the skirt throughout the 12 mm stroke.
    # At full compression its top is 1 mm below the ceiling of the cavity.
    guide = _Parts()
    _turn(
        guide,
        "Rubber",
        [(33.7, 24), (33.7, 24.6), (27, 24.6), (27, 27), (26.6, 27.4), (25.8, 27.4)],
    )
    _turn(guide, "Zinc", [(25.8, 27.4), (25.8, 38.7), (25.5, 39)], close_top=True)
    base = PANEL + "/" + path.rsplit("/", 1)[-1] + "Guide"
    guide.write(stage, base)
    UsdGeom.Xform.Get(stage, base).AddTranslateOp().Set((x, y, 0))

    # The cap moves with its original rigid body. Its flat central pad is
    # flush with the top of the existing 33 mm radius contact cylinder.
    cap = _Parts()
    _turn(
        cap,
        "Graphite",
        [(27.5, 6), (27.5, -9), (30.4, -9), (31, -8.4), (31, -6.8), (32.2, -6.8)],
        close_bottom=True,
    )
    _turn(
        cap, "Steel", [(32.2, -6.8), (32.8, -6.2), (33, -5.8), (33, -4.1), (32.6, -3.7)]
    )
    _turn(cap, color, [(32.6, -3.7), (32.6, 3.8)])
    _turn(
        cap,
        "Steel",
        [
            (32.6, 3.8),
            (33, 4.2),
            (33, 5.7),
            (32.8, 6.45),
            (32.25, 7),
            (31.5, 7.2),
            (29.25, 7.2),
            (28.9, 6.85),
        ],
    )
    _turn(cap, "Rubber", [(28.9, 6.85), (28.25, 6.85)])
    _turn(
        cap,
        color,
        [(28.25, 6.85), (28.25, 7.2), (28.01, 8.1), (27.35, 8.76), (26.45, 9)],
        close_top=True,
    )
    cap.write(stage, path + "/Cap")
