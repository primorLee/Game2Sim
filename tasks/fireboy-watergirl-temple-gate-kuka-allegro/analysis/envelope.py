"""Measure loaded turning space, speed and grip margin on the empty-room rig.

Use actual PhysX link transforms at the carry pose. A second, unplayed USD
stage supplies mesh points and local collider bounds. No renderer is needed.
"""

import argparse
import json
from itertools import product
from math import hypot

import numpy as np

from analysis.audit import OUT, check
from env.allegro import digits_of
from env.fixtures import GEM_H
from env.layout import REACH, build
from env.recording import revision
from env.robot import MAX_SPEED, root
from env.rules import BASINS, GEMS, ROBOTS, value
from env.turns import matrix_of

SIGNS = np.asarray(list(product((-1, 1), repeat=3)))


def extent(room, i):
    from pxr import Usd, UsdGeom, UsdPhysics

    from env.isaac.robot import draw_robot
    from env.isaac.stage import Stage

    # Compose the complete housing, cameras, sleeves and official visuals
    # in isolation. A mesh is expressed in its nearest physical link frame.
    model = Usd.Stage.CreateInMemory()
    draw_robot(Stage(model), i, pictures=True)
    asset = room.robots[i].arm
    pose = dict(
        zip(asset.body_names, asset.data.body_link_pose_w[0].numpy().astype(float))
    )
    prim = model.GetPrimAtPath(root(ROBOTS[i]))
    xforms = UsdGeom.XformCache(Usd.TimeCode.Default())
    vertices = []
    bodies = set()
    for shape in Usd.PrimRange(prim, Usd.TraverseInstanceProxies()):
        if shape.IsA(UsdGeom.Mesh):
            points = np.asarray(UsdGeom.Mesh(shape).GetPointsAttr().Get())
        elif shape.HasAPI(UsdPhysics.CollisionAPI):
            # Conservative boxes around implicit primitives.
            if shape.IsA(UsdGeom.Cube):
                half = UsdGeom.Cube(shape).GetSizeAttr().Get() / 2
            elif shape.IsA(UsdGeom.Sphere):
                half = UsdGeom.Sphere(shape).GetRadiusAttr().Get()
            else:
                check(shape.IsA(UsdGeom.Capsule), str(shape.GetPath()))
                capsule = UsdGeom.Capsule(shape)
                half = np.full(3, capsule.GetRadiusAttr().Get())
                axis = "XYZ".index(capsule.GetAxisAttr().Get())
                half[axis] += capsule.GetHeightAttr().Get() / 2
            points = SIGNS * half
        else:
            continue
        link = shape.GetParent()
        while link and not link.HasAPI(UsdPhysics.RigidBodyAPI):
            link = link.GetParent()
        check(link and link.GetName() in pose, f"no body for {shape.GetPath()}")
        local, _ = xforms.ComputeRelativeTransform(shape, link)
        m = np.array(local).T
        points = points @ m[:3, :3].T + m[:3, 3]
        body = pose[link.GetName()]
        bodies.add(link.GetName())
        vertices.append(points @ matrix_of(body[3:]).T + body[:3])
    check(
        {"palm_link", "column", "base", "iiwa7_link_7"} <= bodies,
        "missing robot geometry",
    )
    waist = value("gem_waist")
    crystal = SIGNS * [waist / 2, waist / 2, GEM_H / 2] + [0, 0, GEM_H / 2]
    vertices.append(crystal @ matrix_of(room.poses[i, 3:]).T + room.poses[i, :3])
    points = np.vstack(vertices) - pose["base"][:3]
    minimum, maximum = points.min(axis=0), points.max(axis=0)
    return {
        "robot": ROBOTS[i],
        "body_count": len(bodies),
        "samples": len(points),
        "min_xyz_m": minimum.round(6).tolist(),
        "max_xyz_m": maximum.round(6).tolist(),
        "width_m": round(maximum[1] - minimum[1], 6),
        "yaw_radius_m": round(float(np.linalg.norm(points[:, :2], axis=1).max()), 6),
    }


def measure(dt):
    from env.isaac.app import launch

    launch()
    from env.isaac.bench import LANES, STATIONS, Bench
    from env.isaac.stage import FRICTION

    room = Bench(dt)

    def speed():
        return max(
            hypot(
                *robot.arm.root_physx_view.get_dof_velocities()[
                    0, robot.order[:2]
                ].tolist()
            )
            for robot in room.robots
        )

    free, loaded, forces = [], [], []
    room.observe = lambda: free.append(speed())
    free_s = room.both(
        lambda a: a.drive_to(STATIONS[GEMS[a.index]][0] - REACH, LANES[a.index])
    )
    room.observe = None
    grasp_s = room.both(lambda a: a.grasp(GEMS[a.index]))
    bounds = [extent(room, i) for i in range(2)]

    def observe():
        loaded.append(speed())
        forces.extend(room.forces[i, digits_of(i)].copy() for i in range(2))

    room.observe = observe
    carry_s = room.both(lambda a: a.carry_to(a.q[0], LANES[a.index] * 0.55))
    carry_s += room.both(
        lambda a: a.carry_to(
            STATIONS[BASINS[a.index]][0] - REACH, LANES[a.index] * 0.55
        )
    )
    carry_s += room.both(lambda a: a.carry_to(a.q[0], LANES[a.index]))
    room.observe = None
    place_s = room.both(lambda a: a.deposit(BASINS[a.index]))
    support = [float(room.net[i, 2]) for i in range(2)]
    forces = np.asarray(forces, dtype=float)
    mu, combine = FRICTION["rubber"]
    check(
        combine == "max" and forces.min() > value("finger_contact"),
        "interrupted loaded traverse",
    )
    weakest = float(forces.sum(axis=1).min())
    margin = mu * weakest / (value("gem_mass") * 9.81)
    check(margin > 2 and min(support) > value("support_N"), "load margin or support")
    check(
        0.60 < max(free) <= MAX_SPEED + 0.001
        and 0.45 < max(loaded) <= MAX_SPEED + 0.001,
        "speed",
    )
    layouts = [build(s) for s in range(160)]
    # Both iron rails reduce the clear span at each gate.
    passages = {
        door: min(m["doors"][door][2] for m in layouts)
        - (0.044 if door.startswith("gate_") else 0)
        for door in layouts[0]["doors"]
    }
    passages["wing"] = min(opening[2] for m in layouts for opening in m["wings"])
    clearance = min(passages.values()) - 2 * max(b["yaw_radius_m"] for b in bounds)
    check(clearance > 0, "turn envelope wider than the narrowest passage")
    return {
        "revision": revision(),
        "dt": dt,
        "bounds": bounds,
        "min_passage_m": {k: round(v, 5) for k, v in passages.items()},
        "turn_diameter_spare_m": round(clearance, 6),
        "min_total_normal_N": round(weakest, 5),
        "friction_limit_over_weight": round(margin, 5),
        "support_N": support,
        "free_m_s": round(max(free), 6),
        "loaded_m_s": round(max(loaded), 6),
        "free_s": free_s,
        "grasp_s": grasp_s,
        "carry_s": round(carry_s, 4),
        "place_s": place_s,
        "loaded_steps": len(loaded),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dt", type=float, choices=(0.005, 0.0025), default=0.005)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    result = measure(args.dt)
    path = OUT / f"envelope-{round(1 / args.dt)}hz.json"
    if args.write:
        path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    check(
        json.loads(path.read_text(encoding="utf-8")) == result,
        "envelope survey differs",
    )
    print(result)
