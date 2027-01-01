"""Empty-room commissioning of a native RidgebackFranka. No security actors.

All measurements are in the simulator. Only the assessor reads object state.
The driver has fixed workbench heights and follows the same ramps as the task.
"""

import argparse
import json
from math import atan2, degrees, dist, hypot, pi
from pathlib import Path

from env.fixtures import DECK_Z, GRIP_Z, PIVOT_Z, TABLE_Z
from env.robot import CARRY_Z, CONTROL_S, FINGER_SPEED, stand
from env.skills import Driver


def motions(d, layout):
    yield from d.pull(layout["pivot"])
    d.action = "approach"
    grip_z = layout["table_z"] + GRIP_Z
    carry = max(CARRY_Z, grip_z + 0.04)
    if carry != CARRY_Z:
        yield from d._tool(carry)
    yield from d.drive_to(*stand(8, 0, 0))
    d.action = "grasp"
    yield from d._pick(grip_z, carry)
    d.action = "stress"
    for x, y, yaw in [
        (6, 0, pi / 2),
        (6, 1.5, pi),
        (4, 1.5, pi / 2),
        (4, -1.5, 0),
        (3.2, -1.5, pi / 2),
        (3.2, 0, pi),
    ]:
        yield from d.drive_to(x, y, yaw, acceleration=1.85)
    yield from d.wait(6)
    yield from d.drive_to(*stand(2, 0, pi))
    yield from d.place("bag_1", layout["deck_z"])


def workspace(w, d, table_z):
    """Probe empty free space, then slowly slide a spare parcel on the workbench."""

    def apply(cmd):
        w.robot.drive(cmd.q, cmd.dq)
        w.step(lambda _: False)

    def move(commands):
        for cmd in commands:
            apply(cmd)

    move(d.drive_to(4.70, 0, 0))
    errors, measured = {}, {}
    # With joint six capped at 3 rad the low pose calls for a longer
    # standoff. First descend clear of the upper reach boundary.
    move(d._tool(0.35))
    move(d._tool(0.35, 0.90))
    for z in (0.15, 0.080, 0.030, 0.35, 0.55, 0.60, 0.65, 0.75, 0.96, CARRY_Z):
        move(d._tool(z, 0.90 if z <= 0.35 else 0.755))
        move(d.wait(0.36))
        error = dist(w.robot.grip().at, (4.70 + d.reach, 0, z))
        errors[f"{z:.3f}"] = round(error * 1000, 5)
        measured[f"{z:.3f}"] = w.robot.grip().at.round(6).tolist()

    # The palm can touch the side before the fingertips. Use all three links.
    from env.bank_scene import PATHS
    from env.isaac.robot import FINGER_PATHS
    from env.robot import ROOT

    palm = w.sim.physics_sim_view.create_rigid_contact_view(
        [PATHS[2]], filter_patterns=[[*FINGER_PATHS, ROOT + "/panda_hand"]]
    )
    move(d._tool(max(CARRY_Z, table_z + 0.25)))
    move(d.drive_to(*stand(8, -0.75, 0)))
    move(d._tool(table_z + 0.073))
    start = w.poses[2, :3].copy()
    peak = 0.0
    first = None
    for cmd in d.drive_to(*stand(8, -0.555, 0), speed=0.09, acceleration=0.26):
        apply(cmd)
        vector = palm.get_contact_force_matrix(w.dt).numpy().reshape(-1, 3).sum(axis=0)
        force = hypot(*vector[:2])
        peak = max(peak, force)
        if first is None and dist(start, w.poses[2, :3]) > 0.001:
            first = force
    return {
        "reach_error_mm": errors,
        "tcp_xyz": measured,
        "push_peak_n": peak,
        "push_at_1mm_n": first,
        "pushed_mm": 1000 * dist(start, w.poses[2, :3]),
    }


def run(dt=0.005, verbose=False, table_z=TABLE_Z, deck_z=DECK_Z):
    from env.isaac.app import launch

    launch()
    from env.isaac.sim import World
    from env.turns import Pose

    layout = {
        "spawn": (6, -2.2, 0),
        "pivot": (7.12, -2.2, PIVOT_Z),
        "bags": [(8, y) for y in (0, -1, -0.5, 0.5, 1)],
        "table_z": table_z,
        "deck_z": deck_z,
    }
    w = World(layout, calibration=True, dt=dt)
    d = Driver(layout["spawn"])
    m = {
        "dt": dt,
        "table_z": table_z,
        "deck_z": deck_z,
        "slip_mm": 0,
        "bottom_mm": 0,
        "min_force_n": 1e6,
        "peak_force_n": 0,
        "max_speed": 0,
        "free_speed": 0,
        "braking": 0,
        "max_yaw_speed": 0,
        "peak_finger_m_s": 0,
        "lever_peak_force_n": 0,
        "open_clearance_mm": 1000 * (sum(w.robot.state()[-2:]) - 0.006),
        "start_angle": degrees(2 * atan2(w.poses[5, 4], w.poses[5, 3])),
    }
    start, prev, last = None, 0, ""
    begin = {}
    stops = 0
    moving = False
    for i, command in enumerate(motions(d, layout)):
        begin.setdefault(command.action, round(i * CONTROL_S, 3))
        w.robot.drive(command.q, command.dq)
        w.step(lambda _: False)
        tip = w.robot.grip()
        q = w.robot.state()
        load = w.poses[0, :3]
        speed = w.robot.speeds()
        v = hypot(*speed[:2])
        m["peak_finger_m_s"] = max(m["peak_finger_m_s"], float(max(abs(speed[-2:]))))
        a = degrees(2 * atan2(w.poses[5, 4], w.poses[5, 3]))
        if verbose and (i % 25 == 0 or last != command.action):
            print(
                "%.2f" % (i * CONTROL_S),
                command.action,
                "base",
                q[:3].round(4),
                "tip",
                tip.at.round(5),
                "gap",
                q[-2:].round(4),
                "bag",
                load.round(5),
                "lever",
                round(a, 2),
                "N",
                w.forces[0].round(3),
                w.forces[5].round(3),
                flush=True,
            )
        last = command.action
        m["lever_peak_force_n"] = max(m["lever_peak_force_n"], float(max(w.forces[5])))
        if command.action == "approach":
            m["free_speed"] = max(m["free_speed"], v)
        if command.action == "stress":
            rel = tip.points_into(Pose.of(w.poses[0]).points_out((0, 0, GRIP_Z)))
            if start is None:
                start = rel
                bottom = tip.points_into(load)
                m["at_lift_z"] = float(load[2])
            m["bottom_mm"] = max(m["bottom_mm"], dist(tip.points_into(load), bottom) * 1000)
            m["slip_mm"] = max(m["slip_mm"], dist(rel, start) * 1000)
            m["min_force_n"] = min(m["min_force_n"], float(min(w.forces[0])))
            m["peak_force_n"] = max(m["peak_force_n"], float(max(w.forces[0])))
            m["max_speed"] = max(m["max_speed"], v)
            m["max_yaw_speed"] = max(m["max_yaw_speed"], float(abs(speed[2])))
            m["braking"] = max(m["braking"], (prev - v) / CONTROL_S)
            if v > 0.25:
                moving = True
            elif moving and v < 0.02:
                stops += 1
                moving = False
        prev = v
    m["stops"] = stops
    m["end_angle"] = a
    m["deck_error_mm"] = dist(load, (2, 0, deck_z)) * 1000
    m["seconds"] = (i + 1) * CONTROL_S
    m["durations_s"] = {
        k: round(b - a, 3) for (k, a), b in zip(begin.items(), [*list(begin.values())[1:], m["seconds"]])
    }
    m.update(workspace(w, d, table_z))
    return m


def accepted(m):
    return (
        m["peak_finger_m_s"] <= FINGER_SPEED + 1e-5
        and m["min_force_n"] > 0
        and m["slip_mm"] < 3
        and m["deck_error_mm"] < 5
        and m["at_lift_z"] > m["table_z"] + 0.025
        and m["end_angle"] >= 45
        and m["lever_peak_force_n"] > 0.5
        and m["stops"] >= 2
        and m["braking"] > 1.0
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dt", type=float, default=0.005)
    parser.add_argument("--table-z", type=float, default=TABLE_Z)
    parser.add_argument("--deck-z", type=float, default=DECK_Z)
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    m = run(args.dt, args.verbose, args.table_z, args.deck_z)
    data = json.dumps(m, indent=2)
    print(data, flush=True)
    if args.out:
        args.out.parent.mkdir(exist_ok=True, parents=True)
        args.out.write_text(data + "\n", encoding="utf-8")
    if not accepted(m):
        raise RuntimeError("friction carry or lever calibration failed")
