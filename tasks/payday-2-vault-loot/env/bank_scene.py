"""Collision geometry for the bank. Pose changes after reset come from PhysX."""

from math import cos, pi, sin

from env.fixtures import (
    BAGS,
    DECK_Z,
    GRIP_WIDTH,
    GRIP_Z,
    HEIGHT,
    LENGTH,
    LEVER_R,
    LEVER_START,
    LEVER_STOP,
    TABLE_Z,
    WIDTH,
)
from env.rules import NUMBERS
from env.shapes import Box, cylinder, moved

PATHS = ["/World/" + name for name in (*BAGS, "vault_lever")]


def bag_shapes():
    return [
        Box((LENGTH / 2, WIDTH / 2, HEIGHT / 2), (0, 0, HEIGHT / 2)),
        Box((0.066, GRIP_WIDTH / 2, 0.019), (0, 0, GRIP_Z)),
        *(Box((0.009, 0.022, 0.030), (s * 0.059, 0, HEIGHT + 0.022)) for s in (-1, 1)),
    ]


def lever(draw, pivot):
    """Gravity over-centre latch. Upper and lower stops, no motor on the lever."""
    from pxr import Gf, UsdPhysics

    path = PATHS[-1]
    draw.body(
        path,
        0.48,
        [
            Box((0.015, 0.016, LEVER_R / 2), (0, 0, LEVER_R / 2)),
            moved(cylinder(0.021, 0.088, sides=32), (-0.075, 0, LEVER_R), lean=pi / 2),
        ],
        drag=0.6,
    )
    draw.place(path, pivot, (cos(LEVER_START / 2), sin(LEVER_START / 2), 0, 0))
    hinge = UsdPhysics.RevoluteJoint.Define(draw.stage, "/World/hinge")
    hinge.CreateAxisAttr("X")
    hinge.CreateBody1Rel().SetTargets([path])
    hinge.CreateLocalPos0Attr(Gf.Vec3f(*pivot))
    hinge.CreateLocalRot0Attr(Gf.Quatf(1, 0, 0, 0))
    hinge.CreateLocalPos1Attr(Gf.Vec3f(0))
    hinge.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
    hinge.CreateLowerLimitAttr(-45.0)
    hinge.CreateUpperLimitAttr(LEVER_STOP)


def build_physics(draw, layout, calibration):
    draw.solid("/World/floor", Box((8, 3.8, 0.10), (8, 0, -0.10)))
    table = layout.get("table_z", TABLE_Z) if calibration else TABLE_Z
    deck_height = layout.get("deck_z", DECK_Z) if calibration else DECK_Z
    if calibration:
        draw.solid("/World/table", Box((0.35, 1.45, 0.030), (8.13, 0, table - 0.030)))
        draw.solid("/World/deck", Box((0.50, 1.0, 0.030), (1.71, 0, deck_height - 0.030)))
    else:
        static_bank(draw, layout)
    for path, xy in zip(PATHS, layout["bags"]):
        draw.body(path, NUMBERS["bag_mass_kg"][1], bag_shapes(), drag=0.08)
        draw.place(path, (*xy, table + 0.0003))
    lever(draw, layout["pivot"])


def static_bank(draw, layout):
    from env.layout import BAY_X, DECK_HALF, HALF, LENGTH_BANK, deck, tables, walls

    def fix(name, b):
        a, b, c, d, e, f = b
        draw.solid(
            "/World/bank/" + name,
            Box(((d - a) / 2, (e - b) / 2, (f - c) / 2), ((a + d) / 2, (b + e) / 2, (c + f) / 2)),
        )

    draw.frame("/World/bank")
    for name, b in walls(layout):
        fix(name, b)
    for i, b in enumerate(tables(layout)):
        x0, y0, _, x1, y1, z = b
        fix(f"top{i}", (x0, y0, z - 0.045, x1, y1, z))
        for j, x in enumerate((x0 + 0.053, x1 - 0.053)):
            for k, y in enumerate((y0 + 0.053, y1 - 0.053)):
                fix(f"leg{i}{j}{k}", (x - 0.024, y - 0.024, 0, x + 0.024, y + 0.024, z - 0.045))
    fix("van", deck(layout))
    for i, s in enumerate((-1, 1)):
        y = layout["van_y"] + s * (DECK_HALF + 0.057)
        fix(f"van_side{i}", (0, y - 0.057, 0.41, BAY_X, y + 0.057, 2.48))
        y = s * (HALF + 0.08)
        fix(f"wall{i}", (0, y - 0.08, 0, LENGTH_BANK, y + 0.08, 3.8))
    fix("van_top", (0, layout["van_y"] - 1, 2.40, BAY_X, layout["van_y"] + 1, 2.51))
    fix("west", (-0.18, -HALF, 0, 0, HALF, 3.8))
    fix("east", (LENGTH_BANK, -HALF, 0, LENGTH_BANK + 0.18, HALF, 3.8))
    fix("release_plate", (11.22, layout["pivot"][1] - 0.27, 0.46, 11.30, layout["pivot"][1] + 0.27, 1.12))
