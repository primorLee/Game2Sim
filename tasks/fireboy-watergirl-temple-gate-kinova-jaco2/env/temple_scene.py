"""PhysX solids, guides and springs. The presentation pass only decorates these bodies."""

from math import cos, pi, sin

import numpy as np
from pxr import Gf, PhysxSchema, UsdPhysics

from env.fixtures import (
    BASIN_Z,
    BODIES,
    CRATE_H,
    GATE_H,
    GATE_HALF,
    GEM_H,
    LEVER_R,
    LEVER_START,
    LIP,
    PIVOT_Z,
    PLINTH_Z,
    RIM_H,
    ROLLER_R,
    SHELF_Z,
    TOP,
    TRAVEL,
    floor_pieces,
    handle_at,
)
from env.layout import (
    BASIN,
    CRATE,
    HALF,
    HEIGHT,
    LENGTH,
    PLATE,
    PLINTH,
    WALL,
    scale_curbs,
    service_bays,
    wall_segments,
)
from env.rules import BASINS, GATES, GEMS, PLATES, value
from env.shapes import Box, cylinder, moved, prism
from env.turns import quat_of, turn_z

PATHS = ["/World/" + name for name in BODIES]
FLOORS = ["/World/Masonry/" + name for name in BASINS]


def _box(rect, low, high):
    x, u, y, v = rect
    return Box(
        ((u - x) / 2, (v - y) / 2, (high - low) / 2),
        ((x + u) / 2, (y + v) / 2, (low + high) / 2),
    )


def fixed(layout):
    """The passable grating uses a single contact hull across each recessed bed."""
    for rect in floor_pieces(layout):
        yield _box(rect, -0.26, 0.0)
    for rect in layout["pools"].values():
        yield _box(rect, -0.045, 0.0)
        yield _box(rect, -0.46, -0.42)
    for rect in scale_curbs(layout):
        yield _box(rect, 0, 0.158)
    for rect in service_bays():
        yield _box(rect, 0, SHELF_Z)
    for rect in wall_segments(layout):
        yield _box(rect, -0.02, 2.36)
    for sign in (-1, 1):
        yield Box(
            (LENGTH / 2, 0.14, HEIGHT / 2),
            (LENGTH / 2, sign * (HALF + 0.14), HEIGHT / 2),
        )
        yield Box(
            (0.14, HALF, HEIGHT / 2),
            (LENGTH / 2 + sign * (LENGTH / 2 + 0.14), 0, HEIGHT / 2),
        )
    for name in GEMS:
        x, y = layout["stations"][name]
        yield Box((PLINTH, PLINTH, PLINTH_Z / 2), (x, y, PLINTH_Z / 2))
    x, y = layout["stations"]["temple_lever"]
    yield Box((0.067, 0.171, 0.312), (x + 0.096, y, PIVOT_Z))
    for name in GATES:
        x, y, width = layout["doors"][name]
        for side in (-1, 1):
            yield Box(
                (WALL + 0.036, 0.052, 1.77), (x, y + side * (width / 2 + 0.030), 1.77)
            )


def guide(
    stage, name, at, low, high, stiffness, damping, limit, target=0.0, rotary=False
):
    """A passive spring or an electrically commanded drive. An anchor omitted on body 0 means world."""
    cls = UsdPhysics.RevoluteJoint if rotary else UsdPhysics.PrismaticJoint
    hinge = cls.Define(stage, f"/World/Joints/{name}")
    hinge.CreateBody1Rel().SetTargets(["/World/" + name])
    hinge.CreateAxisAttr("Y" if rotary else "Z")
    hinge.CreateLocalPos0Attr(Gf.Vec3f(*at))
    hinge.CreateLocalRot0Attr(Gf.Quatf(0, 0, 0, 1) if rotary else Gf.Quatf(1, 0, 0, 0))
    hinge.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    hinge.CreateLocalRot1Attr(Gf.Quatf(1, 0, 0, 0))
    hinge.CreateLowerLimitAttr(low)
    hinge.CreateUpperLimitAttr(high)
    spring = UsdPhysics.DriveAPI.Apply(
        hinge.GetPrim(), "angular" if rotary else "linear"
    )
    spring.CreateStiffnessAttr(stiffness)
    spring.CreateDampingAttr(damping)
    spring.CreateMaxForceAttr(limit)
    return spring.CreateTargetPositionAttr(target)


def deck():
    """Square frustum with run-in slopes so even a loose crate can ride up onto the plate."""
    v, f = prism(
        [(-PLATE, -PLATE), (PLATE, -PLATE), (PLATE, PLATE), (-PLATE, PLATE)],
        -0.001,
        TRAVEL,
    )
    v[4:8, :2] *= TOP / PLATE
    return v, f


def lever(draw, pivot):
    x, y = pivot
    at = (x, y, PIVOT_Z)
    c, s = cos(LEVER_START), sin(LEVER_START)
    pose = quat_of(turn_z(pi) @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]))
    path = "/World/temple_lever"
    fork = [
        Box((0.045, 0.014, 0.012), (0.045, 0, 0)),
        Box((0.009, 0.073, 0.012), (0.084, 0, 0)),
    ]
    fork.extend(
        Box((0.034, 0.006, 0.012), (0.114, side * 0.067, 0)) for side in (-1, 1)
    )
    draw.body(path, 0.24, fork)
    draw.place(path, at, pose)
    latch = guide(
        draw.stage, "temple_lever", at, -45.0, 49.0, 0.023, 0.003, 3.5, -64.0, True
    )
    roller = "/World/handle"
    draw.body(
        roller,
        0.079,
        [moved(cylinder(ROLLER_R, 0.059, sides=40), roll=pi / 2)],
        surface="roller",
    )
    draw.place(roller, handle_at(pivot), pose)
    inertia = UsdPhysics.MassAPI(draw.prim(roller))
    inertia.CreateCenterOfMassAttr(Gf.Vec3f(0, 0, 0))
    inertia.CreateDiagonalInertiaAttr(Gf.Vec3f(0.000105, 0.000027, 0.000105))
    inertia.CreatePrincipalAxesAttr(Gf.Quatf(1, 0, 0, 0))
    axle = UsdPhysics.RevoluteJoint.Define(draw.stage, "/World/Joints/bearing")
    axle.CreateAxisAttr("Y")
    axle.CreateBody0Rel().SetTargets([path])
    axle.CreateBody1Rel().SetTargets([roller])
    axle.CreateLocalPos0Attr(Gf.Vec3f(LEVER_R, 0, 0))
    axle.CreateLocalPos1Attr(Gf.Vec3f(0, 0, 0))
    return latch


def build_physics(draw, layout):
    stations = layout["stations"]
    draw.frame("/World/Masonry")
    draw.frame("/World/Joints")
    for i, shape in enumerate(fixed(layout)):
        draw.solid(f"/World/Masonry/block{i}", shape)
    for name, path in zip(BASINS, FLOORS):
        # The solid bed and all four lips carry physical contacts. The six bed
        # paths are separate contact filters, so a rim strike cannot earn credit.
        x, y = stations[name]
        draw.solid(path, Box((BASIN, BASIN, BASIN_Z / 2), (x, y, BASIN_Z / 2)))
        z, edge = BASIN_Z + RIM_H / 2, BASIN - LIP / 2
        for j, sign in enumerate((-1, 1)):
            draw.solid(
                f"{path}_side{j}",
                Box((LIP / 2, BASIN, RIM_H / 2), (x + sign * edge, y, z)),
            )
            draw.solid(
                f"{path}_end{j}",
                Box((BASIN - LIP, LIP / 2, RIM_H / 2), (x, y + sign * edge, z)),
            )
    for gem in GEMS:
        path = "/World/" + gem
        r = value("gem_waist") / 2
        draw.body(path, value("gem_mass"), [Box((r, r, GEM_H / 2), (0, 0, GEM_H / 2))])
        draw.place(path, (*stations[gem], PLINTH_Z + 0.0001))
    draw.body(
        "/World/stone_crate",
        value("crate_mass"),
        [Box((CRATE, CRATE, CRATE_H / 2), (0, 0, CRATE_H / 2))],
        surface="runner",
    )
    draw.place("/World/stone_crate", (*stations["stone_crate"], 0.0002))
    for name in PLATES:
        path = "/World/" + name
        at = (*stations[name], 0.0)
        draw.body(path, 1.50, [deck()], gravity=False, surface="runner")
        draw.place(path, at)
        guide(
            draw.stage,
            name,
            at,
            -TRAVEL,
            0,
            value("scale_k" if name == PLATES[2] else "plate_k"),
            65,
            250,
        )
    latch = lever(draw, stations["temple_lever"])
    drives = {}
    for name in GATES:
        path = "/World/" + name
        x, y, width = layout["doors"][name]
        at = (x, y, 0.003)
        draw.body(
            path,
            32.0,
            [Box((GATE_HALF, width / 2 - 0.035, GATE_H / 2), (0, 0, GATE_H / 2))],
            gravity=False,
        )
        draw.place(path, at)
        # Counterweighted portcullis. The finite drive stalls on a real obstruction.
        PhysxSchema.PhysxRigidBodyAPI(draw.prim(path)).CreateMaxLinearVelocityAttr(2.55)
        drives[name] = guide(
            draw.stage, name, at, 0, value("gate_travel"), 46000, 2200, 2500
        )
    return drives, latch
